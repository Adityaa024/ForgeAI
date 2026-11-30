"""FastAPI backend for the ForgeAI Foundry Workbench."""
from __future__ import annotations

import gc
import json
import os
import re
import shutil
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from forgeai.config import ForgeAIConfig
from forgeai.llm.manager import get_global_provider_manager
from forgeai.llm.providers import LLMProvider
from forgeai.optimization.regression import RegressionRunner
from forgeai.orchestrator import run_factory
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.agent_definition import AgentDefinition
from forgeai.tools.registry import build_default_registry

BASE_DIR = Path(__file__).resolve().parent.parent.parent
_ENV_DATA_DIR = os.getenv("FORGEAI_DATA_DIR", "").strip()
_DATA_ROOT = Path(_ENV_DATA_DIR).resolve() if _ENV_DATA_DIR else None
RUNS_DIR = (_DATA_ROOT / "runs") if _DATA_ROOT else (BASE_DIR / "runs")
DEMOS_DIR = BASE_DIR / "data" / "demos"
STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="ForgeAI Foundry Workbench", version="1.0.0")
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# In-memory live run & regression job trackers (bounded for small Render instances)
_ACTIVE_RUNS: dict[str, dict[str, Any]] = {}
_REGRESS_JOBS: dict[str, dict[str, Any]] = {}
_CHECKPOINT_EVENTS: dict[str, threading.Event] = {}
_CHECKPOINT_DECISIONS: dict[str, dict[str, Any]] = {}
_LOCK = threading.Lock()
_BUILD_SEMAPHORE = threading.Semaphore(1)


def _uploads_root() -> Path:
    return (_DATA_ROOT / "uploads") if _DATA_ROOT else (BASE_DIR / ".tmp" / "uploads")


def _prune_tracker(tracker: dict[str, dict[str, Any]], limit: int) -> None:
    if len(tracker) >= limit:
        oldest = next((k for k, v in tracker.items() if v.get("status") not in ("queued", "running")), None)
        if oldest:
            tracker.pop(oldest, None)


def _safe_run_dir(run_id: str) -> Path:
    """Prevent path traversal on run_id parameters."""
    if not re.fullmatch(r"[A-Za-z0-9._-]+", run_id):
        raise HTTPException(status_code=400, detail="Invalid run_id format")
    candidate = (RUNS_DIR / run_id).resolve()
    if not candidate.is_relative_to(RUNS_DIR.resolve()):
        raise HTTPException(status_code=400, detail="Path traversal blocked")
    return candidate


def _safe_docs_preset_dir(preset: str, missing_detail: str) -> Path:
    """Prevent path traversal on source_preset / new_docs_preset parameters."""
    if not re.fullmatch(r"[A-Za-z0-9._-]+", preset):
        raise HTTPException(status_code=400, detail="Invalid preset identifier")
    base_root = _uploads_root() if preset.startswith("upload_") else DEMOS_DIR
    candidate = ((base_root / preset) if preset.startswith("upload_") else (base_root / preset / "source")).resolve()
    if not candidate.is_relative_to(base_root.resolve()):
        raise HTTPException(status_code=400, detail="Path traversal blocked")
    if not candidate.exists():
        raise HTTPException(status_code=400, detail=missing_detail)
    return candidate


def _read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                items.append(json.loads(line))
            except Exception:
                continue
    return items


class StartRunRequest(BaseModel):
    brief_text: str = Field(..., min_length=10)
    source_preset: str = Field(default="hr_policy", description="hr_policy, ship_spares, or custom_upload_id")
    run_name: Optional[str] = None
    max_iterations: int = Field(default=3, ge=0, le=3)
    use_tournament: bool = True
    max_tokens: int = Field(default=500000, ge=1000)
    max_minutes: float = Field(default=30.0, ge=0.5)
    pause_at_checkpoint: bool = False


class CheckpointActionRequest(BaseModel):
    action: str = Field(default="approve", pattern="^(approve|edit|abort)$")
    tone: Optional[str] = None
    scope: Optional[str] = None
    audience: Optional[str] = None
    must_answer_topics: Optional[list[str]] = None
    clarifying_answers: dict[str, str] = Field(default_factory=dict)
    add_must_refuse: list[str] = Field(default_factory=list)


class ChatRequest(BaseModel):
    run_id: str
    question: str = Field(..., min_length=1)


class RegressRequest(BaseModel):
    prev_run_id: str
    new_docs_preset: str = Field(default="hr_policy_modified")


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    html_path = STATIC_DIR / "index.html"
    if not html_path.exists():
        return HTMLResponse("<h1>Foundry Workbench UI not found</h1>", status_code=404)
    return HTMLResponse(html_path.read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> dict[str, Any]:
    llm = LLMProvider.from_env()
    return {
        "status": "ok",
        "version": "1.0.0",
        "llm_mode": llm.resolve_mode(),
        "llm_live": llm.is_live,
        "model": llm.model,
        "tools_registered": build_default_registry().list_tool_ids(),
    }


@app.get("/api/providers/health")
def provider_health(recheck: bool = False) -> dict[str, Any]:
    """Expose sanitized multi-provider health, project/org quotas, and failover telemetry."""
    existing = get_global_provider_manager()
    llm = LLMProvider.from_env() if existing is None else None
    mgr = existing or llm.manager  # type: ignore[union-attr]
    if recheck:
        mgr.recheck_health()
    mode = llm.resolve_mode() if llm is not None else ("openai" if mgr._endpoints else "offline")
    active_model = llm.model if llm is not None else ""
    return mgr.snapshot(execution_mode=mode, active_model=active_model)


@app.get("/api/tools")
def list_tools() -> list[dict[str, Any]]:
    return [t.model_dump() for t in build_default_registry().list_tools()]


@app.get("/api/demos")
def list_demos() -> list[dict[str, Any]]:
    demos = []
    if DEMOS_DIR.exists():
        for d in sorted(DEMOS_DIR.iterdir()):
            if not d.is_dir() or d.name == "human_baseline":
                continue
            brief_file = d / "brief.txt"
            src_dir = d / "source"
            if brief_file.exists() and src_dir.exists():
                files = [f.name for f in sorted(src_dir.iterdir()) if f.is_file() and not f.name.startswith(".")]
                demos.append({
                    "id": d.name,
                    "title": d.name.replace("_", " ").title(),
                    "brief": brief_file.read_text(encoding="utf-8").strip(),
                    "files": files,
                })
    return demos


@app.get("/api/demos/{preset_id}/files/{filename}")
def download_demo_file(preset_id: str, filename: str) -> FileResponse:
    """Securely download a built-in demo source document or CSV."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", filename):
        raise HTTPException(status_code=400, detail="Invalid filename")
    src_dir = _safe_docs_preset_dir(preset_id, f"Demo preset '{preset_id}' not found")
    target = (src_dir / filename).resolve()
    if not target.is_file():
        raise HTTPException(status_code=404, detail=f"Demo file '{filename}' not found in '{preset_id}'")
    return FileResponse(path=target, filename=filename)


_ALLOWED_UPLOAD_EXTS = {".pdf", ".csv", ".txt", ".md", ".markdown"}
_MAX_UPLOAD_BYTES = 10 * 1024 * 1024
_DOWNLOADABLE_ARTIFACTS: dict[str, tuple[str, str]] = {
    "agent_definition.json": ("agent/agent_definition.json", "application/json"),
    "requirements.json": ("requirements/requirements.json", "application/json"),
    "eval_dataset.json": ("evaluation/eval_dataset.json", "application/json"),
    "scorecard.json": ("report/scorecard.json", "application/json"),
    "final_report.md": ("report/final_report.md", "text/markdown"),
}


@app.post("/api/uploads")
async def upload_corpus(files: list[UploadFile] = File(...)) -> dict[str, Any]:
    """Upload custom documents for an unseen-brief run inside Foundry Workbench."""
    upload_id = f"upload_{uuid.uuid4().hex[:10]}"
    target_dir = _uploads_root() / upload_id
    target_dir.mkdir(parents=True, exist_ok=True)
    saved = []
    for f in files:
        raw_name = Path((f.filename or "doc.txt").replace("\\", "/")).name
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", raw_name)
        if not safe_name or safe_name.startswith("."):
            continue
        ext = Path(safe_name).suffix.lower()
        if ext not in _ALLOWED_UPLOAD_EXTS:
            raise HTTPException(status_code=400, detail=f"Unsupported file type '{ext}' for '{safe_name}'. Allowed: PDF, CSV, TXT, MD.")
        dest = (target_dir / safe_name).resolve()
        if not dest.is_relative_to(target_dir.resolve()):
            raise HTTPException(status_code=400, detail="Invalid filename")
        data = await f.read()
        if len(data) == 0 or len(data) > _MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=400, detail=f"File '{safe_name}' is empty or exceeds 10 MB limit ({len(data)} bytes).")
        dest.write_bytes(data)
        saved.append(safe_name)
    if not saved:
        raise HTTPException(status_code=400, detail="No valid files uploaded")
    return {"upload_id": upload_id, "files": saved}


@app.get("/api/runs")
def list_runs() -> list[dict[str, Any]]:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    if _DATA_ROOT is not None and RUNS_DIR == (_DATA_ROOT / "runs"):
        seed_src = BASE_DIR / "runs"
        if seed_src.exists():
            for demo_dir in seed_src.iterdir():
                if demo_dir.is_dir() and not demo_dir.name.startswith(".") and not (RUNS_DIR / demo_dir.name).exists():
                    shutil.copytree(demo_dir, RUNS_DIR / demo_dir.name)
    runs_out = []
    for d in sorted(RUNS_DIR.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if not d.is_dir() or d.name.startswith("."):
            continue
        manifest = _read_json(d / "run_manifest.json", {})
        report = _read_json(d / "report" / "final_report.json", {})
        agent = _read_json(d / "agent" / "agent_definition.json", {})
        if not manifest and d.name not in _ACTIVE_RUNS:
            continue
        live_state = _ACTIVE_RUNS.get(d.name, {})
        runs_out.append({
            "run_id": d.name,
            "agent_name": report.get("agent_name") or agent.get("agent_name") or d.name,
            "final_status": live_state.get("status") or manifest.get("final_status", "in_progress"),
            "overall_score": report.get("overall_score"),
            "total_cases": report.get("total_cases", 0),
            "execution_mode": manifest.get("execution_mode", "unknown"),
            "tools": [t.get("tool_id") for t in agent.get("selected_tools", [])],
            "created_at": manifest.get("created_at"),
        })
    return runs_out


@app.get("/api/runs/{run_id}")
def get_run_detail(run_id: str) -> dict[str, Any]:
    run_dir = _safe_run_dir(run_id)
    if not run_dir.exists():
        raise HTTPException(status_code=404, detail="Run not found")

    eval_dir = run_dir / "evaluation"
    judge_files = sorted(eval_dir.glob("judge_results_iter*.jsonl")) if eval_dir.exists() else []
    latest_judge = _read_jsonl(judge_files[-1]) if judge_files else []
    eval_dataset = _read_json(eval_dir / "eval_dataset.json", {})
    eval_cases = eval_dataset.get("cases") or _read_jsonl(eval_dir / "eval_set.jsonl")

    return {
        "run_id": run_id,
        "live_state": _ACTIVE_RUNS.get(run_id),
        "run_manifest": _read_json(run_dir / "run_manifest.json", {}),
        "brief": (run_dir / "input" / "brief.txt").read_text(encoding="utf-8") if (run_dir / "input" / "brief.txt").exists() else "",
        "source_manifest": _read_json(run_dir / "input" / "source_manifest.json", {}),
        "corpus_inventory": _read_json(run_dir / "input" / "corpus_inventory.json", {}),
        "requirements": _read_json(run_dir / "requirements" / "requirements.json", {}),
        "groundability": _read_json(run_dir / "grounding" / "groundability_report.json", {}),
        "agent_definition": _read_json(run_dir / "agent" / "agent_definition.json", {}),
        "selected_tools": _read_json(run_dir / "agent" / "selected_tools.json", {}),
        "tournament": _read_json(run_dir / "agent" / "tournament_results.json"),
        "eval_cases": eval_cases,
        "eval_hash": (eval_dir / "eval_set.sha256").read_text(encoding="utf-8").strip() if (eval_dir / "eval_set.sha256").exists() else "",
        "scorecards": _read_json(run_dir / "report" / "scorecard.json", []),
        "iterations": _read_json(run_dir / "iterations" / "iteration_log.json", []),
        "judge_results": latest_judge,
        "final_report": _read_json(run_dir / "report" / "final_report.json", {}),
        "final_report_md": (run_dir / "report" / "final_report.md").read_text(encoding="utf-8") if (run_dir / "report" / "final_report.md").exists() else "",
        "budget_ledger": _read_json(run_dir / "budget_ledger.json"),
        "sample_chat": (run_dir / "transcripts" / "sample_chat.txt").read_text(encoding="utf-8") if (run_dir / "transcripts" / "sample_chat.txt").exists() else "",
        "regression": _read_json(run_dir / "regression" / "regression_report.json"),
    }


@app.post("/api/runs/start")
def start_run(req: StartRunRequest) -> dict[str, Any]:
    """Start a real ForgeAI factory run in a background thread."""
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", (req.run_name or req.source_preset or "run")).strip("_")[:30]
    run_id = f"{slug}_{uuid.uuid4().hex[:6]}"
    run_dir = _safe_run_dir(run_id)

    # Resolve documents source before creating any run directory
    docs_dir = _safe_docs_preset_dir(
        req.source_preset,
        f"Document folder not found for preset '{req.source_preset}'",
    )
    run_dir.mkdir(parents=True, exist_ok=True)

    brief_path = run_dir / "brief_input.txt"
    brief_path.write_text(req.brief_text, encoding="utf-8")

    with _LOCK:
        _prune_tracker(_ACTIVE_RUNS, 32)
        _ACTIVE_RUNS[run_id] = {
            "status": "queued",
            "current_stage": "queued",
            "stages": {},
            "checkpoint_pending": False,
            "started_at": time.time(),
            "error": None,
        }
        if req.pause_at_checkpoint:
            _CHECKPOINT_EVENTS[run_id] = threading.Event()

    def _progress(stage: str, status: str, detail: dict[str, Any]) -> None:
        with _LOCK:
            state = _ACTIVE_RUNS.setdefault(run_id, {})
            state["current_stage"] = stage
            state.setdefault("stages", {})[stage] = {"status": status, "detail": detail}

    def _worker() -> None:
        _BUILD_SEMAPHORE.acquire()
        try:
            with _LOCK:
                _ACTIVE_RUNS[run_id]["status"] = "running"
                _ACTIVE_RUNS[run_id]["current_stage"] = "ingestion"
            cfg = ForgeAIConfig.from_env()
            cfg.budget.max_tokens = req.max_tokens
            cfg.budget.max_minutes = req.max_minutes

            def _ckpt_cb(reqs_doc: Any, ev_map: dict[str, Any]) -> dict[str, Any]:
                with _LOCK:
                    _ACTIVE_RUNS[run_id]["checkpoint_pending"] = True
                    _ACTIVE_RUNS[run_id]["checkpoint_payload"] = {
                        "requirements": reqs_doc.model_dump(mode="json"),
                        "groundability": ev_map,
                    }
                evt = _CHECKPOINT_EVENTS[run_id]
                evt.wait(timeout=300)
                with _LOCK:
                    _ACTIVE_RUNS[run_id]["checkpoint_pending"] = False
                    return _CHECKPOINT_DECISIONS.pop(run_id, {"action": "approve"})

            manifest = run_factory(
                brief_file=brief_path,
                docs_dir=docs_dir,
                run_dir=run_dir,
                interactive=False,
                max_iterations=req.max_iterations,
                config=cfg,
                use_tournament=req.use_tournament,
                checkpoint_callback=_ckpt_cb if req.pause_at_checkpoint else None,
                progress_callback=_progress,
            )
            with _LOCK:
                _ACTIVE_RUNS[run_id]["status"] = manifest.final_status.value
                _ACTIVE_RUNS[run_id].pop("checkpoint_payload", None)
        except Exception as exc:
            with _LOCK:
                _ACTIVE_RUNS[run_id]["status"] = "failed"
                _ACTIVE_RUNS[run_id]["error"] = str(exc)
        finally:
            _BUILD_SEMAPHORE.release()
            gc.collect()

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()
    return {"run_id": run_id, "status": "queued"}


@app.post("/api/runs/{run_id}/checkpoint")
def submit_checkpoint(run_id: str, req: CheckpointActionRequest) -> dict[str, Any]:
    """Submit Approve / Edit / Abort decision for a paused Human Checkpoint run."""
    _safe_run_dir(run_id)
    with _LOCK:
        evt = _CHECKPOINT_EVENTS.get(run_id)
        if not evt:
            raise HTTPException(status_code=404, detail="No active checkpoint waiting for this run")
        _CHECKPOINT_DECISIONS[run_id] = req.model_dump()
        evt.set()
    return {"run_id": run_id, "accepted_action": req.action}


@app.get("/api/runs/{run_id}/status")
def get_run_status(run_id: str) -> dict[str, Any]:
    _safe_run_dir(run_id)
    with _LOCK:
        state = _ACTIVE_RUNS.get(run_id)
        payload = (
            {
                "run_id": run_id,
                **state,
                "elapsed_seconds": round(time.time() - state.get("started_at", time.time()), 1),
            }
            if state
            else None
        )
    if payload:
        return payload
    run_dir = _safe_run_dir(run_id)
    manifest = _read_json(run_dir / "run_manifest.json")
    if manifest:
        return {"run_id": run_id, "status": manifest.get("final_status"), "stages": manifest.get("stages", {})}
    raise HTTPException(status_code=404, detail="Run not found")


@app.post("/api/chat")
def chat_with_agent(req: ChatRequest) -> dict[str, Any]:
    """Run a live query against any generated run's agent_definition.json."""
    run_dir = _safe_run_dir(req.run_id)
    agent_path = run_dir / "agent" / "agent_definition.json"
    if not agent_path.exists():
        raise HTTPException(status_code=404, detail=f"Agent definition not found for run '{req.run_id}'")
    definition = AgentDefinition.from_file(agent_path)
    preflight = AgentRunner.check_preflight_refusal(definition, req.question)
    if preflight is not None:
        return preflight
    chat_llm = LLMProvider.from_env()
    if chat_llm.is_live:
        chat_llm.timeout = min(chat_llm.timeout, 12)
        chat_llm.max_retries = 1
        chat_llm.max_wall_seconds = 14.0
    runner = AgentRunner.from_definition(agent_path, llm=chat_llm)
    try:
        return runner.answer(req.question)
    finally:
        runner.close()


def _resolve_regression_dirs(req: RegressRequest) -> tuple[Path, Path]:
    """Validate and resolve previous run and target updated corpus directories."""
    prev_dir = _safe_run_dir(req.prev_run_id)
    if not prev_dir.exists():
        raise HTTPException(status_code=404, detail="Previous run not found")

    if req.new_docs_preset == "hr_policy_modified":
        mod_dir = BASE_DIR / ".tmp" / "regression_hr_v2"
        src_hr = DEMOS_DIR / "hr_policy" / "source"
        if mod_dir.exists():
            shutil.rmtree(mod_dir)
        shutil.copytree(src_hr, mod_dir)
        (mod_dir / "remote_addendum_2026_v2.md").write_text(
            "# Remote Hybrid Policy Addendum 2026-Q4\n\n"
            "Core collaboration hours are adjusted to 09:30 - 15:00 local time.\n"
            "Equipment stipend updated to $650 for full-time shore staff.\n",
            encoding="utf-8",
        )
        new_docs_dir = mod_dir
    else:
        new_docs_dir = _safe_docs_preset_dir(req.new_docs_preset, "Target regression docs folder not found")
    return prev_dir, new_docs_dir


@app.post("/api/regress")
def run_regression(req: RegressRequest) -> dict[str, Any]:
    """Run SHA-256 corpus regression synchronously against an updated document directory."""
    prev_dir, new_docs_dir = _resolve_regression_dirs(req)
    _BUILD_SEMAPHORE.acquire()
    try:
        reg = RegressionRunner()
        return reg.run_regression(prev_dir, new_docs_dir)
    finally:
        _BUILD_SEMAPHORE.release()
        gc.collect()


@app.post("/api/regress/start")
def start_regression(req: RegressRequest) -> dict[str, Any]:
    """Launch SHA-256 corpus regression asynchronously to avoid HTTP proxy gateway timeouts."""
    prev_dir, new_docs_dir = _resolve_regression_dirs(req)
    job_id = f"reg_{uuid.uuid4().hex[:8]}"
    with _LOCK:
        _prune_tracker(_REGRESS_JOBS, 16)
        _REGRESS_JOBS[job_id] = {"job_id": job_id, "status": "queued", "result": None, "error": None}

    def _reg_worker() -> None:
        _BUILD_SEMAPHORE.acquire()
        try:
            with _LOCK:
                _REGRESS_JOBS[job_id]["status"] = "running"
            res = RegressionRunner().run_regression(prev_dir, new_docs_dir)
            with _LOCK:
                _REGRESS_JOBS[job_id]["status"] = "complete"
                _REGRESS_JOBS[job_id]["result"] = res
        except Exception as exc:
            with _LOCK:
                _REGRESS_JOBS[job_id]["status"] = "failed"
                _REGRESS_JOBS[job_id]["error"] = str(exc)
        finally:
            _BUILD_SEMAPHORE.release()
            gc.collect()

    threading.Thread(target=_reg_worker, daemon=True).start()
    return {"job_id": job_id, "status": "queued"}


@app.get("/api/regress/{job_id}/status")
def get_regression_status(job_id: str) -> dict[str, Any]:
    """Return status and report payload for an asynchronous corpus regression job."""
    with _LOCK:
        job = _REGRESS_JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Regression job not found")
    return job


@app.get("/api/baseline")
def get_baseline_comparison() -> dict[str, Any]:
    base_dir = DEMOS_DIR / "human_baseline"
    comp_json = _read_json(base_dir / "baseline_comparison.json")
    comp_md = (base_dir / "baseline_comparison.md").read_text(encoding="utf-8") if (base_dir / "baseline_comparison.md").exists() else ""
    return {"comparison": comp_json, "markdown": comp_md}


@app.get("/api/runs/{run_id}/download/{artifact_name}")
def download_artifact(run_id: str, artifact_name: str) -> FileResponse:
    """Securely download a whitelisted run artifact."""
    run_dir = _safe_run_dir(run_id)
    spec = _DOWNLOADABLE_ARTIFACTS.get(artifact_name)
    if not spec:
        raise HTTPException(status_code=404, detail=f"Artifact '{artifact_name}' not downloadable")
    rel_path, media_type = spec
    target = (run_dir / rel_path).resolve()
    if not target.exists():
        raise HTTPException(status_code=404, detail=f"Artifact '{artifact_name}' missing for run '{run_id}'")
    return FileResponse(path=target, media_type=media_type, filename=artifact_name)
