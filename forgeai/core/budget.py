"""Budget enforcement — tracks tokens, latency, and marginal ROI early stopping."""
from __future__ import annotations

import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


class StageBudgetEntry(BaseModel):
    """Token and latency usage for one stage or call."""
    stage: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_tokens: bool = False
    latency_seconds: float = 0.0
    calls: int = 0


class BudgetLedger(BaseModel):
    """Persisted token and wall-clock budget ledger."""
    max_tokens: int = 500_000
    max_minutes: float = 30.0
    min_roi_gain: float = 0.02
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_tokens: int = 0
    total_elapsed_seconds: float = 0.0
    total_calls: int = 0
    early_stopped: bool = False
    early_stop_reason: Optional[str] = None
    stages: list[StageBudgetEntry] = Field(default_factory=list)
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class BudgetTracker:
    """Enforces token and wall-clock budgets across factory stages."""

    def __init__(
        self,
        max_tokens: int = 500_000,
        max_minutes: float = 30.0,
        min_roi_gain: float = 0.02,
    ):
        self.max_tokens = max_tokens
        self.max_minutes = max_minutes
        self.min_roi_gain = min_roi_gain
        self._start_time = time.monotonic()
        self._lock = threading.RLock()
        self._stages: dict[str, StageBudgetEntry] = {}
        self.early_stopped = False
        self.early_stop_reason: Optional[str] = None

    @staticmethod
    def estimate_tokens(text: str) -> int:
        """Deterministic ~4 chars/token fallback when provider omits usage."""
        return max(1, len(text) // 4) if text else 0

    def record(
        self,
        stage: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        latency_seconds: float = 0.0,
        estimated: bool = False,
    ) -> None:
        """Record usage for a single LLM or stage invocation."""
        with self._lock:
            entry = self._stages.get(stage)
            if not entry:
                entry = StageBudgetEntry(stage=stage)
                self._stages[stage] = entry
            entry.prompt_tokens += prompt_tokens
            entry.completion_tokens += completion_tokens
            entry.total_tokens += prompt_tokens + completion_tokens
            entry.estimated_tokens = entry.estimated_tokens or estimated
            entry.latency_seconds += latency_seconds
            entry.calls += 1

    @property
    def total_tokens(self) -> int:
        with self._lock:
            return sum(s.total_tokens for s in self._stages.values())

    @property
    def elapsed_seconds(self) -> float:
        return time.monotonic() - self._start_time

    def is_exhausted(self) -> tuple[bool, Optional[str]]:
        """Check if token or time budget has been exceeded."""
        if self.total_tokens >= self.max_tokens:
            reason = f"Token budget exhausted ({self.total_tokens} >= {self.max_tokens})"
            self.early_stopped = True
            self.early_stop_reason = reason
            return True, reason
        elapsed_min = self.elapsed_seconds / 60.0
        if elapsed_min >= self.max_minutes:
            reason = f"Time budget exhausted ({elapsed_min:.2f}m >= {self.max_minutes:.2f}m)"
            self.early_stopped = True
            self.early_stop_reason = reason
            return True, reason
        return False, None

    def check_roi(self, score_before: float, score_after: float) -> tuple[bool, Optional[str]]:
        """Check whether an optimization iteration achieved minimum ROI gain."""
        gain = score_after - score_before
        if gain < self.min_roi_gain:
            reason = (
                f"Marginal pass-rate gain ({gain:+.1%}) below min_roi_gain ({self.min_roi_gain:.1%})"
            )
            return False, reason
        return True, None

    def to_ledger(self) -> BudgetLedger:
        """Export current state to BudgetLedger."""
        with self._lock:
            return BudgetLedger(
                max_tokens=self.max_tokens,
                max_minutes=self.max_minutes,
                min_roi_gain=self.min_roi_gain,
                total_prompt_tokens=sum(s.prompt_tokens for s in self._stages.values()),
                total_completion_tokens=sum(s.completion_tokens for s in self._stages.values()),
                total_tokens=self.total_tokens,
                total_elapsed_seconds=round(self.elapsed_seconds, 3),
                total_calls=sum(s.calls for s in self._stages.values()),
                early_stopped=self.early_stopped,
                early_stop_reason=self.early_stop_reason,
                stages=list(self._stages.values()),
            )

    def save(self, run_dir: Path) -> Path:
        """Persist budget_ledger.json inside run_dir."""
        path = Path(run_dir) / "budget_ledger.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_ledger().model_dump_json(indent=2), encoding="utf-8")
        return path

