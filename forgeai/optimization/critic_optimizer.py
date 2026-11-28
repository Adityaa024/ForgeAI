"""Surgical Critic-Optimizer — targeted patches, max 3 iterations, automatic regression rollback."""
from __future__ import annotations

import difflib
import json
from pathlib import Path

from forgeai.schemas.agent_definition import AgentDefinition
from forgeai.schemas.common import FailureCategory
from forgeai.schemas.evaluation import IterationRecord, JudgeResult, Scorecard


class CriticOptimizer:
    """Applies surgical patches (max 3 iterations) with automatic regression rollback."""

    MAX_ITERATIONS = 3

    def __init__(self):
        self.iterations: list[IterationRecord] = []

    def should_continue(self, iteration: int, scorecard: Scorecard) -> bool:
        """Stop after 3 iterations, when thresholds met, or when last 2 iterations produced zero gain."""
        if iteration >= self.MAX_ITERATIONS:
            return False
        if scorecard.meets_thresholds:
            return False
        if len(self.iterations) >= 2:
            last_two = self.iterations[-2:]
            if all(r.rolled_back for r in last_two):
                return False
        return True

    @staticmethod
    def classify_failures(results: list[JudgeResult]) -> dict[str, list[JudgeResult]]:
        """Group failed JudgeResults by failure category."""
        failures: dict[str, list[JudgeResult]] = {}
        for result in results:
            if not result.overall_pass and result.failure_category:
                failures.setdefault(result.failure_category.value, []).append(result)
        return failures

    def generate_patch(
        self,
        definition: AgentDefinition,
        failures: dict[str, list[JudgeResult]],
        scorecard: Scorecard,
        iteration: int,
    ) -> tuple[AgentDefinition, IterationRecord]:
        """Apply a targeted patch strictly to the dominant failing component (never full regen)."""
        if not failures:
            return definition, IterationRecord(
                iteration=iteration,
                diagnosis="No failures to fix",
                stop_reason="all_passed",
                scorecard_before=scorecard,
            )

        sorted_failures = sorted(failures.items(), key=lambda x: len(x[1]), reverse=True)
        primary_category, primary_failures = sorted_failures[0]
        addressed_ids = [r.case_id for r in primary_failures]

        patched = definition.model_copy(deep=True)
        fields_changed: list[str] = []
        patch_target = ""
        patch_description = ""
        diagnosis = f"Dominant failure bucket: {primary_category} ({len(primary_failures)} cases)"

        if primary_category == FailureCategory.RETRIEVAL_MISS.value:
            patch_target = "retrieval_config"
            patched.retrieval.top_k = min(patched.retrieval.top_k + 3, 15)
            patched.retrieval.min_score_threshold = max(round(patched.retrieval.min_score_threshold - 0.03, 3), 0.0)
            patched.retrieval.hybrid_alpha = 0.4  # Slightly favor exact lexical FTS5 codes/terms
            patch_description = (
                f"Raised retrieval.top_k to {patched.retrieval.top_k}, lowered min_score_threshold "
                f"to {patched.retrieval.min_score_threshold}, shifted hybrid_alpha to 0.4"
            )
            fields_changed = ["retrieval.top_k", "retrieval.min_score_threshold", "retrieval.hybrid_alpha"]

        elif primary_category == FailureCategory.WRONG_REFUSAL.value:
            patch_target = "system_prompt.refusal_escalation"
            patched.retrieval.top_k = min(patched.retrieval.top_k + 3, 12)
            patched.retrieval.min_score_threshold = max(round(patched.retrieval.min_score_threshold - 0.03, 3), 0.0)
            patched.evidence_policy = (
                "ANSWER FIRST FROM EVIDENCE: Whenever retrieved chunks or tool outputs provide direct or partial facts, "
                "return status='ANSWERED' (or 'PARTIAL') with abstained=false and citations. Only refuse excluded or completely missing topics."
            )
            patched.system_prompt += (
                "\n\n## Refusal Boundary Refinement (Targeted Patch)\n"
                "- Return status='ANSWERED' (or 'PARTIAL') with abstained=false whenever supporting facts or tool results exist.\n"
                "- Do NOT refuse in-scope questions that match documented policy sections or CSV/calculator outputs.\n"
            )
            patch_description = "Expanded retrieval top_k, calibrated evidence_policy, and refined Refusal & Escalation rules"
            fields_changed = ["system_prompt", "evidence_policy", "retrieval.top_k", "retrieval.min_score_threshold"]

        elif primary_category == FailureCategory.HALLUCINATION.value:
            patch_target = "system_prompt.grounding_constraints"
            patched.retrieval.min_score_threshold = min(round(patched.retrieval.min_score_threshold + 0.04, 3), 0.35)
            patched.evidence_policy = "STRICT: Only state facts directly verified in retrieved chunks. Refuse unsupported claims."
            patched.system_prompt += (
                "\n\n## Grounding Tightening (Targeted Patch)\n"
                "- Strictly refuse out-of-scope or unsupported claims without inventing details.\n"
                "- Every factual assertion must cite a valid document_id from the retrieved chunks.\n"
            )
            patch_description = "Tightened Grounding & Evidence Constraints and increased min_score_threshold"
            fields_changed = ["system_prompt", "evidence_policy", "retrieval.min_score_threshold"]

        elif primary_category == FailureCategory.TOOL_SELECTION_OR_EXECUTION.value:
            patch_target = "system_prompt.tool_guidance"
            patched.system_prompt += (
                "\n\n## Tool Usage Guidance (Targeted Patch)\n"
                "- Invoke attached csv_lookup, calculator, or current_date tools whenever tabular lookup, arithmetic, or current date checks are requested.\n"
            )
            patch_description = "Added explicit tool-invocation guidance in system prompt"
            fields_changed = ["system_prompt"]

        elif primary_category in (FailureCategory.PROMPT_DEFECT.value, FailureCategory.OUTPUT_CONTRACT.value):
            patch_target = "system_prompt.task_instructions"
            patched.retrieval.top_k = min(patched.retrieval.top_k + 2, 12)
            patched.system_prompt += (
                "\n\n## Task & Output Completeness (Targeted Patch)\n"
                "- Include all relevant atomic facts found in retrieved sources and obey output contract fields.\n"
            )
            patch_description = "Expanded Task Instructions for atomic fact completeness and contract compliance"
            fields_changed = ["system_prompt", "retrieval.top_k"]

        else:
            patch_target = "retrieval_config"
            patched.retrieval.top_k = min(patched.retrieval.top_k + 2, 12)
            patch_description = f"Adjusted retrieval top_k for {primary_category}"
            fields_changed = ["retrieval.top_k"]

        patched.version += 1

        before_lines = definition.to_yaml().splitlines()
        after_lines = patched.to_yaml().splitlines()
        diff_txt = "\n".join(difflib.unified_diff(before_lines, after_lines, fromfile=f"v{definition.version}", tofile=f"v{patched.version}", lineterm=""))

        record = IterationRecord(
            iteration=iteration,
            failures_by_category={k: len(v) for k, v in failures.items()},
            diagnosis=diagnosis,
            patch_target=patch_target,
            patch_description=patch_description,
            patch_details={"category_targeted": primary_category, "cases_affected": len(primary_failures)},
            unified_diff=diff_txt,
            addressed_case_ids=addressed_ids,
            fields_changed=fields_changed,
            rationale=f"Targeting {primary_category} ({len(primary_failures)} failing cases)",
            scorecard_before=scorecard,
        )
        return patched, record

    @staticmethod
    def evaluate_regression_rollback(
        record: IterationRecord,
        before: Scorecard,
        after: Scorecard,
    ) -> tuple[bool, str | None]:
        """Rollback when overall score drops or critical safety/grounding/refusal metrics regress."""
        hall_delta = after.hallucination_rate - before.hallucination_rate
        if after.overall_score < before.overall_score:
            return True, f"Overall score regressed ({before.overall_score:.1%} -> {after.overall_score:.1%})"
        if hall_delta > 0.02:
            return True, f"Hallucination rate regressed by {hall_delta:+.1%}"
        if before.correct_refusal_rate - after.correct_refusal_rate > 0.05:
            return True, (
                f"Correct refusal rate regressed ({before.correct_refusal_rate:.1%} -> {after.correct_refusal_rate:.1%})"
            )
        if before.grounding_rate - after.grounding_rate > 0.03 or before.citation_validity - after.citation_validity > 0.05:
            return True, (
                f"Grounding/citation safety regressed (grounding={after.grounding_rate:.1%}, citations={after.citation_validity:.1%})"
            )
        if after.output_contract_validity < before.output_contract_validity:
            return True, (
                f"Output contract validity regressed ({before.output_contract_validity:.1%} -> {after.output_contract_validity:.1%})"
            )
        return False, None

    def save_iteration(self, record: IterationRecord, run_dir: Path) -> None:
        """Persist iteration artifacts & cumulative iteration_log.json."""
        iter_dir = Path(run_dir) / "iterations" / f"iteration_{record.iteration}"
        iter_dir.mkdir(parents=True, exist_ok=True)
        (iter_dir / "iteration_record.json").write_text(record.model_dump_json(indent=2), encoding="utf-8")

        lines = [
            f"# Iteration {record.iteration} Change Log ({'ROLLED BACK' if record.rolled_back else 'ACCEPTED'})",
            f"\n## Diagnosis\n{record.diagnosis}",
            f"\n## Patch Target\n`{record.patch_target}`",
            f"\n## Patch\n{record.patch_description}",
            f"\n## Rationale\n{record.rationale}",
            "\n## Fields Changed\n" + "\n".join(f"- `{f}`" for f in record.fields_changed),
        ]
        if record.scorecard_before:
            lines.append(f"\n## Score Before: {record.scorecard_before.overall_score:.1%}")
        if record.scorecard_after:
            lines.append(f"## Score After: {record.scorecard_after.overall_score:.1%}")
        if record.rollback_reason:
            lines.append(f"\n## ↩️ Rollback Reason\n{record.rollback_reason}")
        if record.unified_diff:
            lines.append(f"\n## Unified Diff\n```diff\n{record.unified_diff}\n```")

        (iter_dir / "change_log.md").write_text("\n".join(lines), encoding="utf-8")
        if record.scorecard_after:
            (iter_dir / "scorecard.json").write_text(record.scorecard_after.model_dump_json(indent=2), encoding="utf-8")

        # Cumulative iteration_log.json at iterations/ root
        log_path = Path(run_dir) / "iterations" / "iteration_log.json"
        log_path.write_text(
            json.dumps([r.model_dump(mode="json") for r in self.iterations], indent=2),
            encoding="utf-8",
        )
