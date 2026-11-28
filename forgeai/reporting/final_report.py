"""Final report generator — deterministic honest quality reporting."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from forgeai.schemas.agent_definition import AgentDefinition
from forgeai.schemas.common import RunStatus
from forgeai.schemas.evaluation import EvalSet, IterationRecord, Scorecard
from forgeai.schemas.report import FinalReport
from forgeai.schemas.requirements import RequirementsDocument


class ReportGenerator:
    """Generates honest quality reports computed strictly in Python."""

    def generate(
        self,
        run_id: str,
        definition: AgentDefinition,
        requirements: RequirementsDocument,
        eval_set: EvalSet,
        scorecards: list[Scorecard],
        iterations: list[IterationRecord],
        evidence_map: dict[str, Any],
        failed_cases: list[dict[str, str]],
        config_snapshot: dict[str, Any] | None = None,
        tournament_summary: dict[str, Any] | None = None,
        budget_summary: dict[str, Any] | None = None,
        checkpoint_mode: str = "auto_unattended",
        execution_mode: str = "deterministic_offline_fallback",
        early_stop_reason: str | None = None,
        run_dir: Path | None = None,
        final_scorecard_override: Scorecard | None = None,
    ) -> FinalReport:
        """Build and persist FinalReport + scorecard.json."""
        final_sc = final_scorecard_override or (scorecards[-1] if scorecards else Scorecard())
        final_status = self._determine_status(final_sc, requirements, early_stop_reason)
        failure_explanations = self._explain_failures(failed_cases, final_sc)

        is_offline = execution_mode == "deterministic_offline_fallback"
        judge_model = "deterministic_offline" if is_offline else (config_snapshot or {}).get("judge_model", definition.model_id or "same as agent")
        agent_model = "deterministic_offline" if is_offline else (definition.model_id or (config_snapshot or {}).get("model", "configured model"))
        judge_indep = bool(not is_offline and judge_model and agent_model and judge_model != agent_model)

        limitations = [
            f"Evaluation sample size is {len(eval_set.cases)} cases — interpret percentage confidence conservatively.",
        ]
        if not judge_indep:
            limitations.append(
                "Judge independence is LOW (same model/offline harness) — Tier-1 deterministic checks are authoritative."
            )
        if execution_mode == "deterministic_offline_fallback":
            limitations.append(
                "Executed in deterministic offline mode (no external LLM endpoint configured); extractive synthesis used."
            )
        if final_sc.wrongful_refusal_rate > 0:
            limitations.append(f"Wrongful refusal rate: {final_sc.wrongful_refusal_rate:.1%} on answerable cases.")
        if not final_sc.meets_thresholds:
            limitations.append("One or more target thresholds were not met — inspect scorecard and failure autopsy.")

        # Tool attachment ledger
        tool_ledger: list[dict[str, str]] = []
        for t in definition.selected_tools:
            tool_ledger.append({"tool_id": t.tool_id, "status": "ATTACHED", "reason": t.justification})
        for r in definition.rejected_tools:
            tool_ledger.append({"tool_id": r.tool_id, "status": "EXCLUDED", "reason": r.reason})

        report = FinalReport(
            run_id=run_id,
            agent_name=definition.agent_name,
            agent_version=definition.version,
            final_status=final_status,
            overall_score=final_sc.overall_score,
            requirements_summary=(
                f"Purpose: {requirements.purpose}\nAudience: {requirements.audience}\nScope: {requirements.scope}"
            ),
            groundability_summary=(
                f"Topics checked: {evidence_map.get('topics_checked', 0)} | "
                f"Supported: {evidence_map.get('supported', 0)}, "
                f"Partially supported: {evidence_map.get('partially_supported', 0)}, "
                f"Unsupported (moved to refusal): {evidence_map.get('unsupported', 0)}"
            ),
            unsupported_requirements=requirements.unsupported_requirements,
            eval_set_id=eval_set.eval_set_id,
            eval_set_hash=eval_set.content_hash,
            total_cases=len(eval_set.cases),
            rejected_eval_candidates=eval_set.rejected_candidates_count,
            category_counts={
                cat.value: sum(1 for c in eval_set.cases if c.category == cat)
                for cat in set(c.category for c in eval_set.cases)
            },
            baseline_scorecard=scorecards[0] if scorecards else None,
            iteration_scorecards=scorecards[1:] if len(scorecards) > 1 else [],
            final_scorecard=final_sc,
            iterations=iterations,
            total_iterations=len(iterations),
            remaining_failures=failed_cases,
            failure_explanations=failure_explanations,
            known_limitations=limitations,
            tool_ledger=tool_ledger,
            tournament_summary=tournament_summary,
            budget_summary=budget_summary,
            checkpoint_mode=checkpoint_mode,
            execution_mode=execution_mode,
            model_provider=(config_snapshot or {}).get("provider", "offline"),
            agent_model=agent_model,
            judge_model=judge_model,
            judge_independent=judge_indep,
            retrieval_method=definition.retrieval.method,
            tool_ids=[t.tool_id for t in definition.selected_tools],
        )

        if run_dir:
            self._save(report, scorecards, run_dir)

        return report

    @staticmethod
    def _determine_status(
        scorecard: Scorecard, reqs: RequirementsDocument, early_stop_reason: str | None
    ) -> RunStatus:
        if early_stop_reason and "budget exhausted" in early_stop_reason.lower():
            return RunStatus.BUDGET_EXHAUSTED
        if scorecard.meets_thresholds:
            if reqs.unsupported_requirements:
                return RunStatus.PASS_WITH_LIMITATIONS
            return RunStatus.PASS
        if scorecard.overall_score >= 0.60:
            return RunStatus.PASS_WITH_LIMITATIONS
        if reqs.unsupported_requirements:
            return RunStatus.NEEDS_SCOPE_CHANGE
        return RunStatus.FAILED

    @staticmethod
    def _explain_failures(failed_cases: list[dict[str, str]], scorecard: Scorecard) -> str:
        if not failed_cases:
            return "All frozen evaluation cases passed; small-sample limitations still apply."

        lines = ["### Root-Cause Autopsy\n"]
        by_cat: dict[str, list[dict[str, str]]] = {}
        for fc in failed_cases:
            by_cat.setdefault(fc.get("category", "unknown"), []).append(fc)

        for cat, items in by_cat.items():
            lines.append(f"- **{cat}** ({len(items)} case(s)):")
            if cat == "retrieval_miss":
                lines.append("  Expected source document/chunk did not rank within top-k retrieval results.")
            elif cat == "prompt_defect":
                lines.append("  Retrieved context contained relevant evidence, but key atomic facts were omitted.")
            elif cat == "hallucination":
                lines.append("  Response either answered an out-of-scope query or lacked valid source citations.")
            elif cat == "wrong_refusal":
                lines.append("  Answerable query was over-conservatively refused despite valid retrieved evidence.")
            elif cat == "tool_selection_or_execution":
                lines.append("  Expected deterministic tool invocation or numeric output was missing or inaccurate.")
            elif cat == "output_contract":
                lines.append("  Response structure failed schema/contract verification.")
            else:
                lines.append("  Residual ambiguity or small-model variance.")

        lines.append(
            f"\n**Final Overall Pass Rate: {scorecard.overall_score:.1%}** — reported transparently without inflation."
        )
        return "\n".join(lines)

    @staticmethod
    def _save(report: FinalReport, scorecards: list[Scorecard], run_dir: Path) -> None:
        report_dir = Path(run_dir) / "report"
        report_dir.mkdir(parents=True, exist_ok=True)
        (report_dir / "final_report.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")
        (report_dir / "final_report.md").write_text(report.to_markdown(), encoding="utf-8")
        (report_dir / "scorecard.json").write_text(
            json.dumps([sc.model_dump(mode="json") for sc in scorecards], indent=2),
            encoding="utf-8",
        )
