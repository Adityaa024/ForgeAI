"""Regression Mode (Stretch Goal S5) — SHA-256 corpus diffing & eval re-execution."""
from __future__ import annotations

import gc
import json
from pathlib import Path
from typing import Any

from forgeai.evaluation.judge import Judge
from forgeai.generator.agent_generator import AgentGenerator
from forgeai.grounding.guard import GroundabilityGuard
from forgeai.intake.interviewer import IntakeInterviewer
from forgeai.llm.providers import LLMProvider
from forgeai.orchestrator import _load_or_build_corpus
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.documents import SourceManifest
from forgeai.schemas.evaluation import EvalSet, JudgeResult
from forgeai.tools.registry import build_default_registry


class RegressionRunner:
    """Detects document changes via SHA-256 and classifies eval transitions against updated docs."""

    def __init__(self, llm: LLMProvider | None = None):
        self.llm = llm or LLMProvider.from_env()

    def run_regression(
        self,
        prev_run_dir: Path,
        new_docs_dir: Path,
        out_dir: Path | None = None,
    ) -> dict[str, Any]:
        """Compare previous run's corpus against new_docs_dir, regenerate agent, and rerun prior eval set."""
        prev_run_dir = Path(prev_run_dir)
        new_docs_dir = Path(new_docs_dir)
        out_dir = Path(out_dir) if out_dir else prev_run_dir / "regression"
        out_dir.mkdir(parents=True, exist_ok=True)

        # Load previous manifest, eval set, and baseline results
        prev_manifest = SourceManifest.model_validate_json(
            (prev_run_dir / "input" / "source_manifest.json").read_text(encoding="utf-8")
        )
        brief_text = (prev_run_dir / "input" / "brief.txt").read_text(encoding="utf-8")

        eval_set = EvalSet.model_validate_json(
            (prev_run_dir / "evaluation" / "eval_dataset.json").read_text(encoding="utf-8")
        )
        prev_results_by_id: dict[str, JudgeResult] = {}
        # Load last iteration judge results
        eval_dir = prev_run_dir / "evaluation"
        iter_files = sorted(eval_dir.glob("judge_results_iter*.jsonl"))
        if iter_files:
            for line in iter_files[-1].read_text(encoding="utf-8").splitlines():
                if line.strip():
                    jr = JudgeResult.model_validate_json(line)
                    prev_results_by_id[jr.case_id] = jr

        # Reuse cached manifest, chunks, & index on unchanged document folder; close cleanly in finally
        new_manifest, chunks, index = _load_or_build_corpus(new_docs_dir, 512, 64)
        try:
            old_by_path = {d.file_path: d.content_hash for d in prev_manifest.documents}
            new_by_path = {d.file_path: d.content_hash for d in new_manifest.documents}

            added = sorted(set(new_by_path) - set(old_by_path))
            deleted = sorted(set(old_by_path) - set(new_by_path))
            modified = sorted(p for p in (set(old_by_path) & set(new_by_path)) if old_by_path[p] != new_by_path[p])
            unchanged = sorted(p for p in (set(old_by_path) & set(new_by_path)) if old_by_path[p] == new_by_path[p])

            old_doc_id_by_path = {d.file_path: d.document_id for d in prev_manifest.documents}
            stale_old_doc_ids = {old_doc_id_by_path[p] for p in (deleted + modified) if p in old_doc_id_by_path}

            # Regenerate requirements, groundability, and agent against new corpus
            interviewer = IntakeInterviewer(self.llm)
            reqs = interviewer.run_intake(brief_text, new_manifest, chunks=chunks, interactive=False)
            guard = GroundabilityGuard(self.llm, index, chunks, manifest=new_manifest)
            reqs, _ev = guard.check_groundability(reqs)

            registry = build_default_registry()
            generator = AgentGenerator(self.llm, registry)
            new_def = generator.generate(reqs, new_manifest)
            (out_dir / "regenerated_agent.json").write_text(new_def.model_dump_json(indent=2), encoding="utf-8")

            runner = AgentRunner(new_def, self.llm, index, chunks, registry, docs_dir=new_docs_dir)
            judge = Judge(self.llm, new_manifest, judge_model=self.llm.model)

            transitions: list[dict[str, Any]] = []
            counts = {"STILL_PASSING": 0, "REGRESSED_BROKEN": 0, "FIXED": 0, "STALE_EVAL_CASE": 0, "STILL_FAILING": 0}

            for case in eval_set.cases:
                resp = runner.answer(case.question)
                new_res = judge.judge_case(case, resp)
                old_res = prev_results_by_id.get(case.case_id)
                old_passed = old_res.overall_pass if old_res else True
                new_passed = new_res.overall_pass

                cites_stale_doc = any(ref.document_id in stale_old_doc_ids for ref in case.expected_sources)

                if cites_stale_doc and not new_passed:
                    label = "STALE_EVAL_CASE"
                elif old_passed and new_passed:
                    label = "STILL_PASSING"
                elif old_passed and not new_passed:
                    label = "REGRESSED_BROKEN"
                elif not old_passed and new_passed:
                    label = "FIXED"
                else:
                    label = "STILL_FAILING"

                counts[label] += 1
                transitions.append({
                    "case_id": case.case_id,
                    "question": case.question,
                    "transition": label,
                    "old_pass": old_passed,
                    "new_pass": new_passed,
                    "failure_reason": new_res.failure_reason,
                })
        finally:
            index.close()
            gc.collect()

        report = {
            "prev_run_dir": str(prev_run_dir),
            "new_docs_dir": str(new_docs_dir),
            "corpus_diff": {
                "added": added,
                "deleted": deleted,
                "modified": modified,
                "unchanged": unchanged,
            },
            "summary_counts": counts,
            "transitions": transitions,
        }

        (out_dir / "regression_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        md_lines = [
            "# Corpus Regression Report",
            f"- **Added:** {added or 'None'}",
            f"- **Modified:** {modified or 'None'}",
            f"- **Deleted:** {deleted or 'None'}",
            "\n## Transition Summary",
            *(f"- **{k}:** {v}" for k, v in counts.items()),
            "\n## Case Transitions",
            *(f"- `{t['case_id']}` **{t['transition']}**: {t['question'][:90]}" for t in transitions if t["transition"] != "STILL_PASSING"),
        ]
        (out_dir / "regression_report.md").write_text("\n".join(md_lines), encoding="utf-8")
        return report

