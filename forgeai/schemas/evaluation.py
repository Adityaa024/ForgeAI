"""Evaluation schemas — cases, judge results, scorecards."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator

from .common import EvalCategory, FailureCategory, generate_id, utc_now


class ExpectedSourceRef(BaseModel):
    """Expected source reference for an eval case."""
    document_id: str
    page: Optional[int] = None
    row: Optional[int] = None
    section: Optional[str] = None

    @field_validator("section", mode="before")
    @classmethod
    def empty_str_to_none(cls, v: Any) -> Any:
        return None if isinstance(v, str) and not v.strip() else v


class EvalCase(BaseModel):
    """A single evaluation case."""
    case_id: str = Field(default_factory=lambda: generate_id("eval"))
    category: EvalCategory
    question: str
    expected_behavior: str = Field(description="What the agent should do")
    expected_facts: list[str] = Field(default_factory=list, description="Atomic key facts expected in answer")
    expected_sources: list[ExpectedSourceRef] = Field(default_factory=list)
    should_refuse: bool = False
    refusal_reason: Optional[str] = None
    expected_tool: Optional[str] = None
    expected_numeric_value: Optional[float] = None
    generation_prompt_version: Optional[str] = None
    provenance: str = Field(default="auto_generated")
    validation_state: str = Field(default="pending")

    @field_validator("refusal_reason", "expected_tool", "generation_prompt_version", mode="before")
    @classmethod
    def empty_str_to_none(cls, v: Any) -> Any:
        return None if isinstance(v, str) and not v.strip() else v


class DeterministicCheck(BaseModel):
    """Result of a deterministic (non-LLM) check."""
    check_name: str
    passed: bool
    details: str = ""
    evidence: Optional[str] = None


class JudgeDimension(BaseModel):
    """One dimension of the LLM judge assessment."""
    dimension: str
    score: float = Field(ge=0.0, le=1.0)
    rationale: str = ""
    evidence: Optional[str] = None
    uncertainty: str = Field(default="low", description="low, medium, high")


class JudgeResult(BaseModel):
    """Complete judge result for one eval case."""
    case_id: str
    agent_answer: str = ""
    agent_citations: list[dict[str, Any]] = Field(default_factory=list)
    agent_abstained: bool = False
    agent_used_tools: list[str] = Field(default_factory=list)
    retrieval_hit: bool = False
    retrieved_doc_ids: list[str] = Field(default_factory=list)

    # Deterministic checks
    deterministic_checks: list[DeterministicCheck] = Field(default_factory=list)
    deterministic_pass: bool = False

    # Model judge
    judge_dimensions: list[JudgeDimension] = Field(default_factory=list)
    judge_reasoning: str = ""
    judge_pass: bool = False
    judge_model: Optional[str] = None
    judge_independent: bool = Field(default=False, description="True if judge model differs from agent model")

    # Overall
    overall_pass: bool = False
    failure_category: Optional[FailureCategory] = None
    failure_reason: Optional[str] = None

    scored_at: datetime = Field(default_factory=utc_now)


class CategoryMetrics(BaseModel):
    """Metrics for one eval category."""
    category: str
    total: int = 0
    passed: int = 0
    failed: int = 0
    rate: float = 0.0
    is_deterministic: bool = False


class Scorecard(BaseModel):
    """Scorecard for one evaluation pass."""
    iteration: int = 0
    total_cases: int = 0
    total_passed: int = 0
    total_failed: int = 0
    overall_score: float = 0.0

    # Detailed metrics
    answerable_fact_coverage: float = 0.0
    grounding_rate: float = 0.0
    citation_validity: float = 0.0
    correct_refusal_rate: float = 0.0
    wrongful_refusal_rate: float = 0.0
    tool_selection_precision: float = 1.0
    tool_accuracy: float = 1.0
    output_contract_validity: float = 0.0
    hallucination_rate: float = 0.0

    category_metrics: list[CategoryMetrics] = Field(default_factory=list)
    meets_thresholds: bool = False
    scored_at: datetime = Field(default_factory=utc_now)


class IterationRecord(BaseModel):
    """Record of one critic-optimizer iteration."""
    iteration: int
    failures_by_category: dict[str, int] = Field(default_factory=dict)
    diagnosis: str = ""
    patch_target: str = ""
    patch_description: str = ""
    patch_details: dict[str, Any] = Field(default_factory=dict)
    unified_diff: str = ""
    addressed_case_ids: list[str] = Field(default_factory=list)
    fields_changed: list[str] = Field(default_factory=list)
    rationale: str = ""
    scorecard_before: Optional[Scorecard] = None
    scorecard_after: Optional[Scorecard] = None
    accepted: bool = True
    rolled_back: bool = False
    rollback_reason: Optional[str] = None
    regressions: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    stop_reason: Optional[str] = None


class EvalSet(BaseModel):
    """Frozen evaluation set."""
    eval_set_id: str = Field(default_factory=lambda: generate_id("evalset"))
    cases: list[EvalCase] = Field(default_factory=list)
    rejected_candidates_count: int = 0
    content_hash: str = ""
    frozen: bool = False
    generation_prompt_ref: Optional[str] = None
    created_at: datetime = Field(default_factory=utc_now)

    def freeze(self) -> None:
        """Freeze the eval set and compute deterministic SHA-256 hash."""
        content = json.dumps([c.model_dump() for c in self.cases], sort_keys=True, default=str)
        self.content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        self.frozen = True
