# Test Execution Results

**Command Executed:**
```powershell
python -m pytest tests/ --cov=forgeai --cov-branch --cov-report=term-missing --cov-fail-under=92 -v --tb=short
```
**Environment:** Windows (`win32`), Python `3.13.4`, `pytest 9.0.2`, `pytest-cov 7.0.0`, `anyio 4.12.1`, `asyncio 1.4.0`.  
**Outcome:** **147 passed, 0 failed, 0 skipped, 4 third-party warnings** in `117.85s (0:01:57)` — **exit code 0**.  
**Coverage Gate:** `--cov-fail-under=92` with `--cov-branch` PASSED (`92.13%`).

---

## Suite Breakdown (Observed from Pytest Output)

| Category | Test File | Collected & Passed | Key Areas Covered |
|----------|-----------|--------------------|-------------------|
| **E2E & Accessibility** | `tests/e2e/test_workbench_e2e.py` | **1** (`test_foundry_workbench_e2e_and_accessibility`) | Live FastAPI/Uvicorn browser launch in Chromium via Playwright, tab navigation & keyboard `ArrowRight`, DAG stage jump, Case Autopsy drawer, Markdown rendering, XSS payload escape, interactive checkpoint approval, theme switch, baseline & regression checks |
| **Integration** | `tests/integration/test_pipeline.py` | **7** | End-to-end HR & procurement ingestion->retrieval, groundability supported check, least-privilege tool attachment (HR excludes `csv_lookup`/`public_http_get`; procurement includes `csv_lookup`), optimizer 3-iteration cap, frozen eval set SHA-256 immutability |
| **Security** | `tests/security/test_security.py` | **21** (with parametrized cases) | Prompt-injection regex & `<system>`/`\x00` sanitization; unattached tool blocking & unauthorized claim rejection; SSRF private/metadata IP blocking (`127.0.0.1`, `10.0.0.5`, `192.168.1.1`, `169.254.169.254`, `::1`), non-allowlisted domains, non-HTTP schemes; AST calculator RCE/huge-exponent guards; path traversal & corrupt/empty PDF resilience; Web API path traversal & secret redaction |
| **Unit — Branch & Edge Paths** | `tests/unit/test_branch_coverage.py` | **11** | Text utils, manifest limits, retrieval filters, CSV min/max & HTTP errors, YAML runtime + CSV keyword lookup, interactive checkpoint/rollback, optimizer stop conditions, output contract violations, groundability layer 2 |
| **Unit — Core Modules** | `tests/unit/test_core_modules.py` | **14** | `BudgetTracker`, `LLMProvider` offline/JSON repair/mocked Ollama, intake cap <=5 & checkpoints, `ToolGatekeeper`, prompt tournament & YAML roundtrip, Markdown-stripped judge buckets, optimizer rollback, regression runner, CLI subcommands |
| **Unit — 95% Target Paths** | `tests/unit/test_coverage_95.py` | **6** | Single-doc cross-section & `current_date` evals, `pypdf` fallback/empty CSV, OpenAI/Ollama retry exhaustion, runner tool fallbacks, gatekeeper auto-attach, CLI interactive chat |
| **Unit — Deep Coverage** | `tests/unit/test_deep_coverage.py` | **10** | CSV sorting/aggregation/latin1, timezone `current_date`, mocked Open-Meteo HTTP, AST unary ops, PDF tables/scanned/encrypted handling, mocked live LLM intake/guard/generator/eval/judge/runner, all optimizer patch categories, error exits |
| **Unit — Ingestion** | `tests/unit/test_ingestion.py` | **20** | File-type detection, path safety, TXT/MD/CSV loaders, null-byte/truncation sanitization, chunking & rechunking, manifest edge cases |
| **Unit — Retrieval** | `tests/unit/test_retrieval.py` | **6** | Index build/search, relevance ordering, empty index/query handling, `top_k`, source provenance |
| **Unit — Schemas** | `tests/unit/test_schemas.py` | **18** | ID generation, deterministic hashes, enums, document/requirements/agent/evaluation/report schema validation & roundtrips |
| **Unit — Tools** | `tests/unit/test_tools.py` | **29** | Calculator AST arithmetic & injection rejection, `csv_lookup` filters/columns/row caps/case-insensitivity/missing file, `current_date`, `ToolRegistry` allowlist execution |
| **Unit — Web API** | `tests/unit/test_web_api.py` | **3** | `/health`, `/tools`, `/demos`, `/runs`, run detail, live chat, baseline comparison, custom file upload, 404/error handling |

*(Note: Parameterized test expansions bring the total pytest collected item count to 147.)*

---

## CLI Artifact Validation (`forgeai.cli validate`)

Executed after final edits and cleanup (`exit code 0` for all 3 runs):
- `python -m forgeai.cli validate --run-dir runs/hr_policy_demo` -> `All artifacts present.` (PASS)
- `python -m forgeai.cli validate --run-dir runs/ship_spares_demo` -> `All artifacts present.` (PASS)
- `python -m forgeai.cli validate --run-dir runs/unseen_review_demo` -> `All artifacts present.` (PASS)

---

## Live Gemini End-to-End Verification (`gemini-flash-lite-latest` + `gemini-3.1-flash-lite-preview`)

In addition to deterministic mocked HTTP tests, live API stages were verified against Google's OpenAI-compatible Gemini endpoint using `unseen_it_sample`:
- `/api/health`: `llm_mode='openai'`, `llm_live=True`, `model='gemini-flash-lite-latest'`.
- **Stage 1 (`IntakeInterviewer`):** Generated `2` corpus-specific clarifying questions (`<= 5`), `4` must-answer topics, `2` must-refuse topics.
- **Stage 2 (`GroundabilityGuard`):** Verified `checked=4, supported=3, partial=0, unsupported=1` (`MFA setup` cleanly flagged unsupported).
- **Stage 3 (`AgentGenerator`):** Produced `'IT Helpdesk Assistant for New Engineers'` with least-privilege `tools=['csv_lookup']`.
- **Stage 4 (`EvalGenerator`):** Built `20` frozen corpus test cases (`sha256=a8042bc168db04c2`).
- **Stage 5 (`AgentRunner._answer_live_llm`):** Answered stipend query with `5` citations (`$400 USD`), invoked `csv_lookup` for `HW-102` (`$55 USD` from unseen `approved_hardware.csv`), and refused out-of-scope weather/payroll query (`abstained=True`).
- **Stage 6 (`Judge` Tier-2 Cross-Model):** Independent `gemini-3.1-flash-lite-preview` judge passed (`atomic_fact_support=1.0`, `no_unsupported_claims=1.0`).
- *(Note: Free-tier Gemini imposes `15 RPM` limits; full multi-iteration `--max-iterations 3` batch runs trigger transient `429` backoffs cleanly handled by `providers.py`, whereas committed runs remain `deterministic_offline_fallback` for instant CI reproducibility.)*

