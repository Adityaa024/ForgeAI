# ForgeAI — System Architecture (v1.0)

ForgeAI operates as a deterministic state machine that delegates narrow semantic tasks (intake synthesis, quote verification, prompt drafting, test generation, runtime synthesis, and atomic claim judging) to configurable LLMs (multi-provider Gemini/Groq/OpenAI-compatible pool or local Ollama) while keeping corpus indexing, groundability quote verification, tool authorization, output validation, scoring math, and regression rollback strictly deterministic in Python.

## Pipeline Stages & Core Modules

1. **Multi-Format Ingestion & OCR (`forgeai/ingestion/`)**
   - PyMuPDF (`pymupdf`) table-aware PDF extraction (`page.find_tables()` -> Markdown tables with page provenance), `pypdf` fallback, and PyMuPDF + `PIL` + `pytesseract` OCR (`_ocr_pdf_page`) for image-only PDFs with `UNREADABLE_SCANNED_PDF` fallback when Tesseract binary is absent.
   - CSV row-level provenance (`utf-8-sig` / `latin-1` fallback) and recursive corpus caching in `forgeai/orchestrator.py` (`_load_or_build_corpus` using recursive `rglob("*")`).
   - Path-traversal protection (`is_relative_to`) and prompt-injection pattern detection + tag redaction (`injection_warnings`).

2. **Hybrid Local Search (`forgeai/retrieval/search.py`)**
   - Thread-safe (`threading.RLock()`) SQLite FTS5 BM25 (`ORDER BY bm25(...) ASC`) fused via Reciprocal Rank Fusion (`RRF`, `k=60`) with word TF-IDF cosine similarity and local character n-gram TF-IDF + `TruncatedSVD` L2-normalized semantic vectors.

3. **Project/Org-Aware Multi-Provider Orchestration (`forgeai/llm/manager.py`, `forgeai/llm/providers.py`)**
   - `ProviderManager` isolates quotas by `(provider, scope_alias, model)` (`gcp_project_primary`, `gcp_project_backup`, `groq_org_default`).
   - Explicit error taxonomy (`rate_limit_rpm`, `rate_limit_tpm`, `rate_limit_rpd`, `rate_limit_spend`, `capacity_503`, `timeout_network`, `auth_401_403`, `bad_request_400_422`), `Retry-After` parsing, bounded cooldown wait/recovery (`min_wait_seconds` + `recheck_health()`), 3-strike circuit breakers, `<= 900` OTPM clamping on Groq Qwen, prompt compression (`>9,000` chars), and deterministic `temperature == 0.0` LRU caching.

4. **Intake Interviewer & Human Checkpoint (`forgeai/intake/`)**
   - Deterministic `CorpusInventory` profiling prior to question drafting; caps questions at `<= 5`.
   - Extracts tool signals (`csv_lookup`, `calculator`, `current_date`, `public_http_get`) and optional `HumanCheckpoint` (Approve / Edit / Abort).

5. **Two-Layer Groundability Guard (`forgeai/grounding/guard.py`)**
   - Layer 1 hybrid retrieval probe + live-system/out-of-scope pattern traps; Layer 2 quote-verified classification downgrading unverified claims to `UNSUPPORTED` and moving them to `must_refuse_topics`.

6. **Declarative Agent Generator, Tool Gatekeeper & Prompt Tournament (`forgeai/generator/`)**
   - Emits declarative JSON and YAML (`AgentDefinition`), never executable code.
   - `ToolGatekeeper` enforces strict preconditions (`public_http_get` blocks HR, procurement, and maritime `"weather deck"` false triggers).
   - `PromptTournament` evaluates 3 archetypes with mirrored pairwise tie-breaking.

7. **Generic Agent Runtime (`forgeai/runtime/agent_runner.py`, `forgeai/runtime/output_validator.py`)**
   - Loads any JSON/YAML `AgentDefinition` with portable cross-platform `docs_root` resolution (`_resolve_portable_docs_root`), runtime tool ACLs, `<untrusted_evidence>` wrapping, single-pass `AgentOutputContract` JSON parsing with structured formatter repair, explicit domain-scoped refusal checks, empty-draft refusal safety, and `is_valid_document_ref()` anti-substring citation validation.

8. **Stratified Eval Generator, Hybrid Debiased Judge & Critic-Optimizer (`forgeai/evaluation/`, `forgeai/optimization/`)**
   - Produces corpus-derived, atomic-fact-decomposed, SHA-256 frozen evaluation suites; enforces Tier-1 deterministic authority + Tier-2 CoT-first judge.
   - Regression-aware `CriticOptimizer` executes bounded concurrent evaluation passes, targets dominant failures cleanly (max 3 iterations), blocks regressions across overall score, hallucination rate, refusal precision, grounding, citations, and output contract, and restores `accepted_scorecard` / `accepted_results` cleanly on rollback.

9. **Foundry Workbench Web UI (`forgeai/web/`, `app/streamlit_app.py`)**
   - FastAPI backend with strict `_safe_run_dir` & `_safe_docs_preset_dir` path-traversal guards, sanitized `GET /api/providers/health` monitor, accessible WCAG 2.2 AA dark/light UI, responsive tables (`<= 900px` card stacking), Case Autopsy drawer, regression runner, and safe DOM rendering (zero `innerHTML`).

## Deployment & Security Boundaries

- **Default Network Binding (`127.0.0.1`):** Running `python -m forgeai.cli ui` binds Uvicorn to `127.0.0.1` (`--host 127.0.0.1`, port `8501`) for local development and single-tenant evaluation.
- **No Built-In Multi-Tenant Auth or Rate Limiting (`SEC-04`):** `forgeai/web/server.py` does not implement user authentication, role-based access control (RBAC), or per-IP rate limiting, and `/api/uploads` buffers uploaded files in memory (`await f.read()`) prior to enforcing the `10 MB` per-file cap.
- **Controlled Hosting Requirement:** Do **not** expose ForgeAI directly to untrusted multi-tenant internet traffic. Multi-user network deployments must place Foundry Workbench behind an authenticated reverse proxy enforcing TLS, rate limiting, and upstream streaming/request-size caps.
