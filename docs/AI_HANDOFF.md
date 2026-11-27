# ForgeAI — Persistent AI Handoff

**Last Verified:** 2026-11-27T23:21:00+05:30

## 1. Objective & Status
ForgeAI (OceanAI Jr. GenAI Engineer Assignment) is **implemented and verified** across all 9 mandatory requirements, both committed demonstrations (HR Policy PDFs & Ship-Spares CSV + Supplier PDFs), the generic unseen-brief path, and all 6 stretch goals including the **Foundry Workbench** web UI.

## 2. Key Architecture & Modules
- `forgeai/cli.py`: CLI commands (`run`, `chat`, `report`, `validate`, `regress`, `ui`).
- `forgeai/orchestrator.py`: Main state machine orchestrating Ingestion -> Intake -> Groundability -> Human Checkpoint -> Agent Gen -> Eval Gen -> Prompt Tournament -> Hybrid Judge + Surgical Optimizer (max 3 iters + regression rollback) -> Honest Report -> Sample Transcript.
- `forgeai/core/budget.py`: Token & wall-clock `BudgetTracker` and `budget_ledger.json`.
- `forgeai/ingestion/`: PyMuPDF table-aware PDF loader + CSV + TXT/MD loaders, `is_relative_to` path traversal protection, `UNREADABLE_SCANNED_PDF` & `ENCRYPTED_PDF` handling, prompt-injection scanner.
- `forgeai/retrieval/search.py`: SQLite FTS5 (`ORDER BY bm25 ASC`) + TF-IDF cosine RRF (`k=60`) hybrid search.
- `forgeai/intake/`: `IntakeInterviewer` (`<= 5` questions) + `HumanCheckpoint` (Approve/Edit/Abort).
- `forgeai/grounding/guard.py`: Two-layer Groundability Guard moving unsupported topics to `must_refuse_topics`.
- `forgeai/tools/`: 4-tool registry (`csv_lookup`, AST `calculator`, SSRF-safe `public_http_get`, IANA `current_date`).
- `forgeai/generator/`: `AgentGenerator` (JSON + YAML), `ToolGatekeeper` (`validators.py`), `PromptTournament` (`tournament.py`).
- `forgeai/runtime/agent_runner.py`: Generic runtime with strict tool permission enforcement & `<untrusted_evidence>` wrapping.
- `forgeai/evaluation/`: Stratified `EvalGenerator` (`>= 20` cases, SHA-256 frozen) + Hybrid Debiased `Judge`.
- `forgeai/optimization/`: `CriticOptimizer` (max 3 iters, unified diff, rollback) + `RegressionRunner` (SHA-256 corpus diff).
- `forgeai/web/`: FastAPI backend (`server.py`) + accessible Foundry Workbench UI (`static/index.html`, `styles.css`, `app.js`).
- `app/streamlit_app.py`: Streamlit Community Cloud companion UI.

## 3. Verified Commands & Results
- Full test suite + coverage:
  `pytest tests/ --cov=forgeai --cov-report=term-missing --cov-fail-under=92 -v`
  Result: **136 passed, 0 failed**, **92.08% coverage**.
  Package installed cleanly in editable mode (`pip install -e ".[dev]" --no-deps --no-build-isolation`).
- Artifact validation:
  `python -m forgeai.cli validate --run-dir runs/hr_policy_demo` -> Exit 0
  `python -m forgeai.cli validate --run-dir runs/ship_spares_demo` -> Exit 0
  `python -m forgeai.cli validate --run-dir runs/unseen_review_demo` -> Exit 0
- Committed Demo Metrics (offline deterministic mode):
  - `runs/hr_policy_demo`: 24 cases, `tools=[]`, `87.5% -> 95.8%` (Iter 1), 1 honest residual failure; beats Human Baseline (`95.83%` vs `87.50%`).
  - `runs/ship_spares_demo`: 27 cases, `tools=['csv_lookup', 'calculator', 'current_date']`, `88.9% -> 92.6%` (Iter 1), 2 honest residual failures.
  - `runs/unseen_review_demo`: 20 cases, `tools=[]`, `85.0% -> 95.0%` (Iter 1), 1 honest residual failure.

## 4. Environment Variables (Names Only)
`FORGEAI_LLM_PROVIDER`, `FORGEAI_LLM_API_KEY`, `OPENAI_API_KEY`, `FORGEAI_LLM_BASE_URL`, `OLLAMA_BASE_URL`, `FORGEAI_LLM_MODEL`, `FORGEAI_JUDGE_MODEL`, `FORGEAI_EMBEDDING_MODEL`, `FORGEAI_THINKING_MODEL`, `FORGEAI_MAX_RETRIES`, `FORGEAI_TIMEOUT`, `FORGEAI_MAX_TOKENS`, `FORGEAI_BUDGET_MAX_TOKENS`, `FORGEAI_BUDGET_MAX_MINUTES`.

## 5. Known Compromises / Notes
- Offline deterministic mode was used for the committed demo runs because no external API key or local Ollama daemon was running on this machine; setting `FORGEAI_LLM_API_KEY` or running Ollama enables live LLM execution transparently without code changes.
- Git repository was not initialized in `d:\oceanai`; `.github/workflows/ci.yml` is ready for GitHub Actions once initialized/pushed.

