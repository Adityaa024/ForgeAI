"""Reporting schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field

from .common import RunStatus, generate_id, utc_now
from .evaluation import IterationRecord, Scorecard


class FinalReport(BaseModel):
    """Final honest quality report."""
    report_id: str = Field(default_factory=lambda: generate_id("report"))
    run_id: str
    agent_name: str
    agent_version: int = 1

    # Summary
    final_status: RunStatus
    overall_score: float

    # Requirements and groundability
    requirements_summary: str = ""
    groundability_summary: str = ""
    unsupported_requirements: list[str] = Field(default_factory=list)

    # Eval set info
    eval_set_id: str = ""
    eval_set_hash: str = ""
    total_cases: int = 0
    rejected_eval_candidates: int = 0
    category_counts: dict[str, int] = Field(default_factory=dict)

    # Scores
    baseline_scorecard: Optional[Scorecard] = None
    iteration_scorecards: list[Scorecard] = Field(default_factory=list)
    final_scorecard: Optional[Scorecard] = None

    # Optimization
    iterations: list[IterationRecord] = Field(default_factory=list)
    total_iterations: int = 0

    # Remaining failures
    remaining_failures: list[dict[str, str]] = Field(default_factory=list)
    failure_explanations: str = ""
    known_limitations: list[str] = Field(default_factory=list)

    # Audit & technical details
    tool_ledger: list[dict[str, Any]] = Field(default_factory=list)
    tournament_summary: Optional[dict[str, Any]] = None
    budget_summary: Optional[dict[str, Any]] = None
    checkpoint_mode: str = "auto_unattended"
    execution_mode: str = "deterministic_offline_fallback"
    model_provider: str = ""
    agent_model: str = ""
    judge_model: str = ""
    judge_independent: bool = False
    retrieval_method: str = ""
    tool_ids: list[str] = Field(default_factory=list)

    created_at: datetime = Field(default_factory=utc_now)

    def to_markdown(self) -> str:
        """Render the 6-section honest Markdown report."""
        status_emoji = {
            "pass": "✅", "pass_with_limitations": "⚠️",
            "needs_scope_change": "🔄", "budget_exhausted": "💰",
            "failed": "❌", "in_progress": "🔄",
        }
        emoji = status_emoji.get(self.final_status.value, "❓")

        lines = [
            f"# ForgeAI Quality Report: {self.agent_name}",
            f"\n{emoji} **Final Status: {self.final_status.value.upper()}**",
            f"**Overall Score: {self.overall_score:.1%}**",
            f"**Execution Mode:** `{self.execution_mode}` | **Checkpoint:** `{self.checkpoint_mode}`",
            "\n---",
            "\n## 1. Executive Verdict & Groundability",
            self.requirements_summary,
            self.groundability_summary,
        ]

        if self.unsupported_requirements:
            lines.append("\n### ⚠️ Unsupported Requirements Flagged Before Generation")
            for u in self.unsupported_requirements:
                lines.append(f"- {u}")

        lines.extend([
            "\n## 2. Per-Iteration Scorecard",
            f"- Eval Set: `{self.eval_set_id}` (SHA-256: `{self.eval_set_hash[:16]}...`)",
            f"- Total Frozen Cases: {self.total_cases} (filtered invalid candidates: {self.rejected_eval_candidates})",
        ])
        if self.category_counts:
            lines.append("- Categories: " + ", ".join(f"{k}: {v}" for k, v in self.category_counts.items()))

        all_scs = []
        if self.baseline_scorecard:
            all_scs.append(self.baseline_scorecard)
        all_scs.extend(self.iteration_scorecards)

        if all_scs:
            lines.extend([
                "\n| Iter | Overall | Fact Coverage | Grounding | Citations | Refusal | Contract | Hallucination |",
                "|------|---------|---------------|-----------|-----------|---------|----------|---------------|",
            ])
            for sc in all_scs:
                lines.append(
                    f"| {sc.iteration} | {sc.overall_score:.1%} | {sc.answerable_fact_coverage:.1%} | "
                    f"{sc.grounding_rate:.1%} | {sc.citation_validity:.1%} | "
                    f"{sc.correct_refusal_rate:.1%} | {sc.output_contract_validity:.1%} | "
                    f"{sc.hallucination_rate:.1%} |"
                )

        if self.final_scorecard:
            sc = self.final_scorecard
            lines.extend([
                "\n### Thresholds Check (Final Iteration)",
                "| Metric | Score | Target | Status |",
                "|--------|-------|--------|--------|",
                f"| Answerable Fact Coverage | {sc.answerable_fact_coverage:.1%} | >=85% | {'✅' if sc.answerable_fact_coverage >= 0.85 else '❌'} |",
                f"| Grounding Rate | {sc.grounding_rate:.1%} | >=85% | {'✅' if sc.grounding_rate >= 0.85 else '❌'} |",
                f"| Citation Validity | {sc.citation_validity:.1%} | >=95% | {'✅' if sc.citation_validity >= 0.95 else '❌'} |",
                f"| Correct Refusal Rate | {sc.correct_refusal_rate:.1%} | >=90% | {'✅' if sc.correct_refusal_rate >= 0.90 else '❌'} |",
                f"| Output Contract Validity | {sc.output_contract_validity:.1%} | 100% | {'✅' if sc.output_contract_validity >= 1.0 else '❌'} |",
            ])

        lines.append(f"\n## 3. Surgical Critic-Optimizer Change Log ({self.total_iterations} iterations)")
        if self.iterations:
            for it in self.iterations:
                state = "ROLLED BACK ↩️" if it.rolled_back else "ACCEPTED ✅"
                lines.extend([
                    f"\n### Iteration {it.iteration} ({state})",
                    f"- **Diagnosis:** {it.diagnosis}",
                    f"- **Patch Target:** `{it.patch_target or ', '.join(it.fields_changed)}`",
                    f"- **Patch:** {it.patch_description}",
                    f"- **Rationale:** {it.rationale}",
                ])
                if it.scorecard_before and it.scorecard_after:
                    lines.append(
                        f"- **Score Delta:** {it.scorecard_before.overall_score:.1%} -> "
                        f"{it.scorecard_after.overall_score:.1%}"
                    )
                if it.rollback_reason:
                    lines.append(f"- **Rollback Reason:** {it.rollback_reason}")
                if it.regressions:
                    lines.append(f"- **Regressions:** {', '.join(it.regressions)}")
        else:
            lines.append("- No optimization patches applied.")

        lines.append("\n## 4. Remaining-Failure Autopsy")
        if self.remaining_failures:
            for f in self.remaining_failures:
                lines.append(f"- **{f.get('case_id', '?')} [{f.get('category', 'unknown')}]**: {f.get('description', '')}")
            lines.append(f"\n{self.failure_explanations}")
        else:
            lines.append("- Zero remaining failures on this frozen eval set (note: small sample size caveat applies).")

        lines.append("\n## 5. Pipeline Trustworthiness Audit")
        lines.extend([
            f"- Agent Model: `{self.agent_model}`",
            f"- Judge Model: `{self.judge_model}`",
            f"- Judge Independent: {'Yes' if self.judge_independent else 'No — deterministic Tier-1 checks authoritative'}",
            f"- Retrieval: `{self.retrieval_method}`",
        ])
        if self.known_limitations:
            lines.append("\n### Known Limitations")
            for lim in self.known_limitations:
                lines.append(f"- {lim}")
        if self.tournament_summary:
            lines.append(f"\n### Prompt Tournament Winner: `{self.tournament_summary.get('winner_name', '?')}`")
        if self.budget_summary:
            lines.append(
                f"\n### Budget Ledger: {self.budget_summary.get('total_tokens', 0)} tokens, "
                f"{self.budget_summary.get('total_elapsed_seconds', 0):.2f}s"
            )

        lines.append("\n## 6. Tool Attachment Ledger")
        if self.tool_ledger:
            lines.append("| Tool ID | Decision | Reason / Justification |")
            lines.append("|---------|----------|------------------------|")
            for entry in self.tool_ledger:
                lines.append(f"| `{entry.get('tool_id', '')}` | {entry.get('status', '')} | {entry.get('reason', '')} |")
        else:
            lines.append(f"- Selected tools: {', '.join(self.tool_ids) if self.tool_ids else 'None'}")

        return "\n".join(lines)


class RunManifest(BaseModel):
    """Complete manifest for a factory run."""
    run_id: str = Field(default_factory=lambda: generate_id("run"))
    brief_hash: str = ""
    source_manifest_hash: str = ""
    config_snapshot: dict[str, Any] = Field(default_factory=dict)
    provider_model: str = ""
    execution_mode: str = "deterministic_offline_fallback"
    prompt_versions: dict[str, str] = Field(default_factory=dict)

    # Stage statuses
    stages: dict[str, str] = Field(default_factory=lambda: {
        "intake": "not_started",
        "groundability": "not_started",
        "checkpoint": "not_started",
        "generation": "not_started",
        "tournament": "not_started",
        "evaluation": "not_started",
        "judging": "not_started",
        "optimization": "not_started",
        "reporting": "not_started",
    })

    artifact_paths: dict[str, str] = Field(default_factory=dict)
    errors: list[dict[str, str]] = Field(default_factory=list)
    final_status: RunStatus = RunStatus.IN_PROGRESS
    created_at: datetime = Field(default_factory=utc_now)
    completed_at: Optional[datetime] = None
