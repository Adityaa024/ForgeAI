# ForgeAI — System Architecture

ForgeAI operates as a deterministic state machine that delegates narrow semantic tasks (intake synthesis, quote verification, prompt drafting, test generation, and atomic claim judging) to configurable LLMs (OpenAI-compatible or local Ollama) while keeping corpus indexing, groundability quote checking, tool authorization, output validation, scoring math, and regression rollback strictly deterministic in Python.

## Pipeline Stages

1. **Multi-Format Ingestion (`forgeai/ingestion/`)**
   - PyMuPDF (`pymupdf`) table-aware PDF extraction (`page.find_tables()` -> Markdown tables with page provenance) + `pypdf` fallback
   - CSV row-level provenance (`utf-8-sig` / `latin-1` fallback)
   - Path-traversal protection (`is_relative_to`) and prompt-injection pattern detection (`injection_warnings`)
   - Explicit handling of `UNREADABLE_SCANNED_PDF` and `ENCRYPTED_PDF`

2. **Hybrid SQLite FTS5 + TF-IDF RRF Retrieval (`forgeai/retrieval/search.py`)**
   - SQLite FTS5 `chunks_fts` ordered with `ORDER BY bm25(...) ASC` (handling SQLite's negative BM25 sign)
   - Punctuation/boolean-operator query sanitization and stopword removal
   - Reciprocal Rank Fusion (`k=60`) with configurable `hybrid_alpha`

3. **Intake Interviewer & Human Checkpoint (`forgeai/intake/`)**
   - Deterministic `CorpusInventory` profiling prior to question drafting
   - Hard cap of `<= 5` prioritized clarifying questions; interactive & `--non-interactive` / `--unattended` modes
   - Optional `HumanCheckpoint` (Approve / Edit / Abort) after groundability

4. **Two-Layer Groundability Guard (`forgeai/grounding/guard.py`)**
   - Layer 1 hybrid retrieval probe + live-system/out-of-scope trap detection
   - Layer 2 quote-verified classification; unverified LLM claims downgraded to `UNSUPPORTED`
   - Moves `UNSUPPORTED` topics from `must_answer_topics` into `must_refuse_topics` prior to generation

5. **Declarative Agent Generator, Tool Gatekeeper, & Prompt Tournament (`forgeai/generator/`)**
   - Emits declarative JSON and YAML (`AgentDefinition`), never executable code
   - `ToolGatekeeper` enforces strict preconditions for `csv_lookup`, `calculator`, `public_http_get`, and `current_date`
   - `PromptTournament` scores 3 distinct archetypes with mirrored `(A,B)/(B,A)` tie-breaking

6. **Generic Agent Runtime (`forgeai/runtime/agent_runner.py`)**
   - Loads any JSON/YAML `AgentDefinition` with zero domain hardcoding
   - Enforces runtime tool whitelist (`execute_tool` blocks unauthorized tools)
   - Wraps retrieved chunks in `<untrusted_evidence>` delimiters
   - Two-phase Controller-then-Formatter pattern with deterministic `used_tools` truth override

7. **Stratified Eval Generator, Hybrid Debiased Judge, & Surgical Optimizer (`forgeai/evaluation/`, `forgeai/optimization/`)**
   - Generates `>= 20` provenance-verified, deduplicated, SHA-256 frozen evaluation cases
   - Tier-1 deterministic checks + Tier-2 Markdown-stripped, CoT-first atomic judge
   - Max 3 targeted critic-optimizer iterations with unified diffs and automatic regression rollback
   - SHA-256 `RegressionRunner` for updated-document regression checks

8. **Foundry Workbench UI (`forgeai/web/`, `app/streamlit_app.py`)**
   - FastAPI backend + accessible WCAG 2.1 AA dark/light industrial workbench UI
   - Streamlit Community Cloud companion app (`app/streamlit_app.py`)

