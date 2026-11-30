"""ForgeAI Factory Orchestrator — end-to-end deterministic state machine."""
from __future__ import annotations

import concurrent.futures
import copy
import csv
import gc
import json
import logging
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

from forgeai.config import ForgeAIConfig
from forgeai.core.budget import BudgetTracker
from forgeai.evaluation.eval_generator import EvalGenerator
from forgeai.evaluation.judge import Judge
from forgeai.generator.agent_generator import AgentGenerator
from forgeai.generator.tournament import PromptTournament
from forgeai.grounding.guard import GroundabilityGuard
from forgeai.ingestion.chunking import rechunk_documents
from forgeai.ingestion.manifest import build_manifest
from forgeai.intake.checkpoint import HumanCheckpoint
from forgeai.intake.interviewer import IntakeInterviewer
from forgeai.llm.providers import LLMProvider
from forgeai.optimization.critic_optimizer import CriticOptimizer
from forgeai.reporting.final_report import ReportGenerator
from forgeai.retrieval.search import RetrievalIndex
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.common import RunStatus, file_hash
from forgeai.schemas.report import RunManifest
from forgeai.tools.registry import build_default_registry

logger = logging.getLogger(__name__)
_CORPUS_CACHE_LOCK = threading.Lock()
_CORPUS_CACHE: dict[tuple[str, int, int, int, int], tuple[Any, list[Any]]] = {}


def _load_or_build_corpus(docs_dir: Path, chunk_size: int, chunk_overlap: int) -> tuple[Any, list[Any], RetrievalIndex]:
    """Cache parsed manifest and chunks by folder path, recursive file count, and latest mtime."""
    resolved = docs_dir.resolve()
    files = [p for p in resolved.rglob("*") if p.is_file()] if resolved.exists() else []
    max_mtime = max((p.stat().st_mtime_ns for p in files), default=0)
    cache_key = (str(resolved), len(files), max_mtime, chunk_size, chunk_overlap)
    with _CORPUS_CACHE_LOCK:
        hit = _CORPUS_CACHE.get(cache_key)
    if hit is not None:
        manifest, chunks = hit
        return manifest, chunks, RetrievalIndex(chunks)
    manifest, raw_chunks = build_manifest(docs_dir)
    chunks = rechunk_documents(raw_chunks, chunk_size, chunk_overlap)
    with _CORPUS_CACHE_LOCK:
        if len(_CORPUS_CACHE) >= 6:
            _CORPUS_CACHE.clear()
        _CORPUS_CACHE[cache_key] = (manifest, chunks)
    return manifest, chunks, RetrievalIndex(chunks)


def run_factory(
    brief_file: Path,
    docs_dir: Path,
    run_dir: Path,
    interactive: bool = True,
    max_iterations: int = 3,
    config: ForgeAIConfig | None = None,
    use_tournament: bool = True,
    checkpoint_override: Optional[dict[str, Any]] = None,
    checkpoint_callback: Optional[Callable[[Any, dict[str, Any]], dict[str, Any]]] = None,
    intake_answers: Optional[dict[str, str]] = None,
    progress_callback: Optional[Callable[[str, str, dict[str, Any]], None]] = None,
) -> RunManifest:
    """Execute the complete ForgeAI factory pipeline."""
    config = config or ForgeAIConfig.from_env()
    max_iterations = max(0, min(max_iterations, 3))

    def _notify(stage: str, status: str, detail: dict[str, Any] | None = None) -> None:
        if progress_callback:
            progress_callback(stage, status, detail or {})

    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    budget = BudgetTracker(
        max_tokens=config.budget.max_tokens,
        max_minutes=config.budget.max_minutes,
        min_roi_gain=config.budget.min_roi_gain,
    )

    llm = LLMProvider(
        provider=config.llm.provider,
        api_key=config.llm.api_key,
        base_url=config.llm.base_url,
        ollama_base_url=config.llm.ollama_base_url,
        model=config.llm.model,
        temperature=config.llm.temperature,
        max_tokens=config.llm.max_tokens,
        max_retries=config.llm.max_retries,
        timeout=config.llm.timeout,
        is_thinking_model=config.llm.is_thinking_model,
        max_wall_seconds=18.0,
        budget=budget,
        fallback_endpoints=config.llm.fallback_endpoints,
        primary_project_alias=config.llm.primary_project_alias,
    )
    batch_llm = copy.copy(llm)
    batch_llm.max_retries = 1
    batch_llm.max_wall_seconds = 10.0
    batch_llm.timeout = min(llm.timeout, 12)
    exec_mode = llm.resolve_mode()
    mode_label = "live_llm_" + exec_mode if llm.is_live else "deterministic_offline_fallback"
    eff_model = config.llm.model if llm.is_live else "deterministic_offline"
    eff_judge_model = config.llm.judge_model if llm.is_live else "deterministic_offline"

    run_manifest = RunManifest(
        config_snapshot={
            "provider": exec_mode,
            "model": eff_model,
            "judge_model": eff_judge_model,
            "max_tokens": config.budget.max_tokens,
            "max_minutes": config.budget.max_minutes,
        },
        provider_model=eff_model,
        execution_mode=mode_label,
        prompt_versions={
            "intake": "prompts/intake.md@v1",
            "groundability": "prompts/groundability.md@v1",
            "agent_generation": "prompts/agent_generation.md@v1",
            "eval_generation": "prompts/eval_generation.md@v1",
            "judge": "prompts/judge.md@v1",
            "critic": "prompts/critic.md@v1",
        },
    )

    input_dir = run_dir / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    brief_text = Path(brief_file).read_text(encoding="utf-8")
    (input_dir / "brief.txt").write_text(brief_text, encoding="utf-8")
    run_manifest.brief_hash = file_hash(Path(brief_file))

    # Stage 1: Document Ingestion (with cached manifest & chunks on unchanged folder)
    _notify("ingestion", "running", {})
    try:
        manifest, chunks, index = _load_or_build_corpus(
            Path(docs_dir), config.retrieval.chunk_size, config.retrieval.chunk_overlap
        )
        (input_dir / "source_manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
        run_manifest.source_manifest_hash = manifest.manifest_id
        _notify("ingestion", "complete", {"documents": len(manifest.documents), "chunks": len(chunks)})
    except Exception as e:
        run_manifest.errors.append({"stage": "ingestion", "error": str(e)})
        run_manifest.stages["intake"] = "failed"
        run_manifest.final_status = RunStatus.FAILED
        _save_manifest(run_manifest, run_dir)
        raise

    # Stage 2: Intake Interviewer (R1)
    _notify("intake", "running", {})
    interviewer = IntakeInterviewer(llm)
    requirements = interviewer.run_intake(
        brief_text, manifest, chunks=chunks, interactive=interactive,
        run_dir=run_dir, answers_override=intake_answers,
    )
    run_manifest.stages["intake"] = "complete"
    _notify("intake", "complete", {"questions": len(requirements.clarifying_questions)})

    # Stage 3: Groundability Guard (R2)
    _notify("groundability", "running", {})
    guard = GroundabilityGuard(llm, index, chunks, manifest=manifest)
    requirements, evidence_map = guard.check_groundability(requirements, run_dir)
    run_manifest.stages["groundability"] = "complete"
    _notify("groundability", "complete", {
        "supported": evidence_map.get("supported", 0),
        "unsupported": evidence_map.get("unsupported", 0),
    })

    # Stage 3b: Human Checkpoint (Stretch S3)
    _notify("checkpoint", "running", {})
    if checkpoint_override is None and checkpoint_callback is not None:
        _notify("checkpoint", "waiting_human", {"purpose": requirements.purpose})
        checkpoint_override = checkpoint_callback(requirements, evidence_map)
    checkpoint = HumanCheckpoint()
    requirements, checkpoint_mode = checkpoint.run(
        requirements, evidence_map, interactive=interactive,
        run_dir=run_dir, override_decision=checkpoint_override,
    )
    run_manifest.stages["checkpoint"] = checkpoint_mode
    req_dir = run_dir / "requirements"
    (req_dir / "requirements.json").write_text(requirements.model_dump_json(indent=2), encoding="utf-8")
    (req_dir / "requirements.md").write_text(requirements.to_markdown(), encoding="utf-8")
    _notify("checkpoint", "complete", {"mode": checkpoint_mode})

    # Stage 4: Declarative Agent Generator + Tool Gatekeeper (R3)
    _notify("generation", "running", {})
    registry = build_default_registry()
    generator = AgentGenerator(llm, registry)
    definition = generator.generate(requirements, manifest, run_dir)
    run_manifest.stages["generation"] = "complete"
    _notify("generation", "complete", {"tools": [t.tool_id for t in definition.selected_tools]})

    # Stage 5: Stratified Eval Generator (R4)
    _notify("evaluation", "running", {})
    eval_gen = EvalGenerator(llm)
    eval_set = eval_gen.generate(
        requirements, manifest, chunks,
        min_cases=config.evaluation.min_cases,
        target_cases=config.evaluation.target_cases,
        definition=definition,
        run_dir=run_dir,
    )
    frozen_hash = eval_set.content_hash
    run_manifest.stages["evaluation"] = "frozen"
    _notify("evaluation", "complete", {"cases": len(eval_set.cases), "hash": frozen_hash[:12]})

    # Stage 5b: Prompt Tournament (Stretch S1)
    tournament_summary = None
    if use_tournament and len(eval_set.cases) >= 6:
        _notify("tournament", "running", {})
        tournament = PromptTournament(batch_llm, registry, manifest)
        definition, tournament_summary = tournament.run(
            definition, eval_set.cases, index, chunks, subset_size=min(6, len(eval_set.cases)), run_dir=run_dir
        )
        generator._save_artifacts(definition, run_dir)
        run_manifest.stages["tournament"] = "complete"
        _notify("tournament", "complete", {"winner": tournament_summary.get("winner_name")})
    else:
        run_manifest.stages["tournament"] = "skipped"

    # Stage 6: Hybrid Judge + Surgical Critic-Optimizer Loop (R5, R6)
    _notify("optimization", "running", {})
    runner = AgentRunner(definition, batch_llm, index, chunks, registry, docs_dir=Path(docs_dir))
    judge = Judge(batch_llm, manifest, judge_model=eff_judge_model)
    optimizer = CriticOptimizer()

    scorecards = []
    all_iterations = []
    current_definition = definition
    early_stop_reason: Optional[str] = None
    final_results = []

    for iteration in range(max_iterations + 1):
        _notify("judging", "running", {"iteration": iteration, "total_cases": len(eval_set.cases)})
        # Verify frozen eval set integrity
        eval_set_check = eval_set.content_hash
        if eval_set_check != frozen_hash:
            raise AssertionError("Frozen evaluation set mutated during optimization!")

        responses_by_id = {}
        results = []
        workers = llm.manager.current_concurrency_limit() if llm.is_live else 1
        if workers > 1 and len(eval_set.cases) > 1:
            def _eval_one(case):
                r_ans = runner.answer(case.question)
                return case.case_id, r_ans, judge.judge_case(case, r_ans)

            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool_exec:
                for cid, resp, jres in pool_exec.map(_eval_one, eval_set.cases):
                    responses_by_id[cid] = resp
                    results.append(jres)
        else:
            for case in eval_set.cases:
                resp = runner.answer(case.question)
                responses_by_id[case.case_id] = resp
                results.append(judge.judge_case(case, resp))

        scorecard = judge.compute_scorecard(eval_set.cases, results, iteration)
        scorecards.append(scorecard)
        final_results = results
        _notify("judging", "complete", {"iteration": iteration, "score": scorecard.overall_score})

        # Save per-iteration artifacts
        iter_dir = run_dir / "iterations" / f"iteration_{iteration}"
        iter_dir.mkdir(parents=True, exist_ok=True)
        (iter_dir / "scorecard.json").write_text(scorecard.model_dump_json(indent=2), encoding="utf-8")

        eval_dir = run_dir / "evaluation"
        with open(eval_dir / f"judge_results_iter{iteration}.jsonl", "w", encoding="utf-8") as f:
            for r in results:
                f.write(r.model_dump_json() + "\n")
        with open(eval_dir / f"raw_answers_iter{iteration}.jsonl", "w", encoding="utf-8") as f:
            for cid, resp in responses_by_id.items():
                f.write(json.dumps({"case_id": cid, **resp}, default=str) + "\n")

        if iteration == 0:
            accepted_scorecard = scorecard
            accepted_results = results
            run_manifest.stages["judging"] = "complete"
        else:
            # Close out previous iteration's after-scorecard & regression rollback check
            prev_rec = all_iterations[-1]
            prev_rec.scorecard_after = scorecard
            should_rb, rb_reason = optimizer.evaluate_regression_rollback(
                prev_rec, prev_rec.scorecard_before, scorecard
            )
            if should_rb:
                prev_rec.accepted = False
                prev_rec.rolled_back = True
                prev_rec.rollback_reason = rb_reason
                prev_rec.regressions.append(rb_reason or "Score regressed")
                current_definition = pre_patch_definition  # type: ignore[name-defined]
                runner = AgentRunner(current_definition, batch_llm, index, chunks, registry, docs_dir=Path(docs_dir))
                scorecard = accepted_scorecard  # type: ignore[name-defined]
                final_results = accepted_results  # type: ignore[name-defined]
                results = accepted_results  # type: ignore[name-defined]
            else:
                prev_rec.accepted = True
                prev_rec.rolled_back = False
                accepted_scorecard = scorecard
                accepted_results = results
                if scorecard.overall_score > prev_rec.scorecard_before.overall_score:
                    prev_rec.improvements.append(
                        f"Overall score improved {prev_rec.scorecard_before.overall_score:.1%} -> {scorecard.overall_score:.1%}"
                    )
            optimizer.save_iteration(prev_rec, run_dir)

            roi_ok, roi_reason = budget.check_roi(prev_rec.scorecard_before.overall_score, scorecard.overall_score)
            if not roi_ok and not scorecard.meets_thresholds:
                prev_rec.stop_reason = roi_reason
                optimizer.save_iteration(prev_rec, run_dir)

        budget_hit, budget_reason = budget.is_exhausted()
        if budget_hit:
            early_stop_reason = budget_reason
            break

        if scorecard.meets_thresholds:
            break

        if iteration >= max_iterations:
            continue

        if not optimizer.should_continue(iteration, scorecard):
            break

        failures = optimizer.classify_failures(results)
        if not failures:
            break

        pre_patch_definition = current_definition
        patched_def, record = optimizer.generate_patch(current_definition, failures, scorecard, iteration + 1)
        current_definition = patched_def
        runner = AgentRunner(current_definition, batch_llm, index, chunks, registry, docs_dir=Path(docs_dir))
        all_iterations.append(record)
        optimizer.iterations.append(record)

    # Save final agent definition (JSON & YAML) and per_case_results.csv
    generator._save_artifacts(current_definition, run_dir)
    _write_per_case_csv(eval_set.cases, final_results, run_dir / "evaluation" / "per_case_results.csv")
    run_manifest.stages["optimization"] = "complete"
    _notify("optimization", "complete", {"iterations": len(all_iterations)})

    # Stage 7: Honest Reporting (R7)
    _notify("reporting", "running", {})
    budget.save(run_dir)
    failed_cases = [
        {
            "case_id": r.case_id,
            "category": r.failure_category.value if r.failure_category else "unknown",
            "description": r.failure_reason or "Unspecified failure",
        }
        for r in final_results if not r.overall_pass
    ]
    reporter = ReportGenerator()
    report = reporter.generate(
        run_id=run_manifest.run_id,
        definition=current_definition,
        requirements=requirements,
        eval_set=eval_set,
        scorecards=scorecards,
        iterations=all_iterations,
        evidence_map=evidence_map,
        failed_cases=failed_cases,
        config_snapshot=run_manifest.config_snapshot,
        final_scorecard_override=accepted_scorecard,
        tournament_summary=tournament_summary,
        budget_summary=budget.to_ledger().model_dump(mode="json"),
        checkpoint_mode=checkpoint_mode,
        execution_mode=mode_label,
        early_stop_reason=early_stop_reason,
        run_dir=run_dir,
    )
    run_manifest.stages["reporting"] = "complete"
    _notify("reporting", "complete", {"status": report.final_status.value, "score": report.overall_score})

    # Stage 8: Sample Chat Transcript (R8) — span answerable, multi-doc, tool-required, and refusal
    transcript_dir = run_dir / "transcripts"
    transcript_dir.mkdir(parents=True, exist_ok=True)
    sample_qs: list[str] = []
    for target_cat in ("answerable", "multi_document", "tool_required", "out_of_scope"):
        match = next((c for c in eval_set.cases if c.category.value == target_cat and c.question not in sample_qs), None)
        if match:
            sample_qs.append(match.question)
    if len(sample_qs) < 4:
        for c in eval_set.cases:
            if c.question not in sample_qs:
                sample_qs.append(c.question)
            if len(sample_qs) >= 4:
                break
    transcript_lines = [f"# Sample Chat Transcript — {current_definition.agent_name}", ""]
    for q in sample_qs:
        resp = runner.answer(q)
        transcript_lines.append(f"User: {q}")
        transcript_lines.append(f"Agent [{resp.get('status', 'ANSWERED')}]: {resp['answer'][:500]}")
        transcript_lines.append(f"Tools Used: {resp.get('used_tools', [])} | Citations: {len(resp.get('citations', []))}")
        transcript_lines.append("")
    (transcript_dir / "sample_chat.txt").write_text("\n".join(transcript_lines), encoding="utf-8")

    run_manifest.config_snapshot["provider_telemetry"] = llm.manager.snapshot(
        execution_mode=exec_mode, active_model=eff_model
    )
    run_manifest.final_status = report.final_status
    run_manifest.completed_at = datetime.now(timezone.utc)
    run_manifest.artifact_paths = {
        "brief": "input/brief.txt",
        "source_manifest": "input/source_manifest.json",
        "requirements": "requirements/requirements.json",
        "groundability": "grounding/groundability_report.json",
        "agent_json": "agent/agent_definition.json",
        "agent_yaml": "agent/agent_definition.yaml",
        "eval_set": "evaluation/eval_set.jsonl",
        "final_report": "report/final_report.json",
        "budget_ledger": "budget_ledger.json",
    }
    _save_manifest(run_manifest, run_dir)
    index.close()
    gc.collect()
    return run_manifest


def _write_per_case_csv(cases: list, results: list, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["case_id", "category", "should_refuse", "retrieval_hit", "abstained",
                         "det_pass", "overall_pass", "failure_category", "failure_reason"])
        for c, r in zip(cases, results):
            writer.writerow([
                c.case_id, c.category.value, c.should_refuse, r.retrieval_hit, r.agent_abstained,
                r.deterministic_pass, r.overall_pass,
                r.failure_category.value if r.failure_category else "", r.failure_reason or "",
            ])


def _save_manifest(manifest: RunManifest, run_dir: Path) -> None:
    (Path(run_dir) / "run_manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
