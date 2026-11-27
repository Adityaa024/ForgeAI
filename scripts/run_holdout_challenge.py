"""Run Phase 3 independent unseen-brief holdout evaluation (live multi-provider LLM vs offline)."""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from forgeai.config import ForgeAIConfig
from forgeai.orchestrator import run_factory

HOLDOUTS = ["it_helpdesk", "finops_policy", "maritime_safety"]


def run_suite(mode: str, max_iterations: int = 1, scenarios: list[str] | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name in (scenarios or HOLDOUTS):
        holdout_dir = BASE_DIR / "data" / "holdouts" / name
        run_dir = BASE_DIR / ".tmp" / f"holdout_{mode}_{name}"
        if run_dir.exists():
            shutil.rmtree(run_dir, ignore_errors=True)
        cfg = ForgeAIConfig.from_env()
        if mode == "offline":
            cfg.llm.provider = "offline"
        t0 = time.monotonic()
        try:
            manifest = run_factory(
                brief_file=holdout_dir / "brief.txt",
                docs_dir=holdout_dir / "source",
                run_dir=run_dir,
                interactive=False,
                max_iterations=max_iterations,
                config=cfg,
                use_tournament=False,
            )
            elapsed = round(time.monotonic() - t0, 2)
            report = json.loads((run_dir / "report" / "final_report.json").read_text(encoding="utf-8"))
            reqs = json.loads((run_dir / "requirements" / "requirements.json").read_text(encoding="utf-8"))
            agent = json.loads((run_dir / "agent" / "agent_definition.json").read_text(encoding="utf-8"))
            scorecards = json.loads((run_dir / "report" / "scorecard.json").read_text(encoding="utf-8"))
            final_sc = report["final_scorecard"]
            budget = json.loads((run_dir / "budget_ledger.json").read_text(encoding="utf-8")) if (run_dir / "budget_ledger.json").exists() else {}
            out[name] = {
                "status": manifest.final_status.value,
                "execution_mode": manifest.execution_mode,
                "elapsed_s": elapsed,
                "overall_score": report["overall_score"],
                "total_cases": report["total_cases"],
                "passed_cases": final_sc.get("total_passed", 0),
                "total_tokens": budget.get("total_tokens", 0),
                "metrics": {
                    "fact_coverage": final_sc.get("answerable_fact_coverage"),
                    "grounding": final_sc.get("grounding_rate"),
                    "citations": final_sc.get("citation_validity"),
                    "refusal": final_sc.get("correct_refusal_rate"),
                    "contract": final_sc.get("output_contract_validity"),
                    "retrieval_hit_rate": final_sc.get("retrieval_hit_rate"),
                },
                "failure_breakdown": final_sc.get("failure_breakdown", {}),
                "unsupported_flagged": reqs.get("unsupported_requirements", []),
                "selected_tools": [t["tool_id"] for t in agent.get("selected_tools", [])],
                "rejected_tools": [t["tool_id"] for t in agent.get("rejected_tools", [])],
                "iterations": [{"iter": s["iteration"], "score": s["overall_score"]} for s in scorecards],
            }
        except Exception as exc:
            out[name] = {"status": "error", "error": str(exc), "elapsed_s": round(time.monotonic() - t0, 2)}
    return out


if __name__ == "__main__":
    mode_arg = sys.argv[1] if len(sys.argv) > 1 else "offline"
    targets = sys.argv[2:] or None
    res = run_suite(mode_arg, scenarios=targets)
    out_file = BASE_DIR / "audit-artifacts" / f"holdout_results_{mode_arg}.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    if targets and out_file.exists():
        existing = json.loads(out_file.read_text(encoding="utf-8"))
        existing.update(res)
        res = existing
    out_file.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))

