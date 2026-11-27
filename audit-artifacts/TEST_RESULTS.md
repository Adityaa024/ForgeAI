# Test Execution Results

> Updated with final post-edit suite run. See `FINAL_TEST_AND_COVERAGE_REPORT.md` and `audit-artifacts/ui/UI_TEST_RESULTS.md`.

**Command Executed:**
```powershell
python -m pytest tests/ --cov=forgeai --cov-branch --cov-report=term-missing --cov-fail-under=100 -v --tb=short
```
**Environment:** Windows (`win32`), Python `3.13.4`, `pytest 9.0.2`, `pytest-cov 7.0.0`, `anyio 4.12.1`, `asyncio 1.4.0`.  
**Outcome:** **157 passed, 0 failed, 0 skipped** in `291.59s (0:04:51)` — **exit code 0**.  
**Coverage Gate:** `--cov-fail-under=100` with `--cov-branch` PASSED (**100.00%**).

---

## Suite Breakdown (Observed from Final Pytest Output)

| Category | Test Files | Collected & Passed | Key Areas Covered |
|---|---|---:|---|
| **E2E, UI/UX, Accessibility & Security** | `tests/e2e/test_workbench_e2e.py`, `tests/e2e/test_workbench_target6.py` | **2** | Live FastAPI/Uvicorn Chromium Playwright browser verification across all 25 journeys, multi-format uploads + `.exe`/0B/`>10MB` rejection, Intake Q&A + Checkpoint Edit/Approve/Abort, 5 real artifact downloads, Chat + XSS checks, Regression mode, `axe-core` WCAG 2.2 AA (`0` violations across 11 Dark/Light/Autopsy states), 6 viewports (`1440`..`360`), CDP V8 JS coverage |
| **Integration** | `tests/integration/test_pipeline.py` | **7** | End-to-end HR & procurement ingestion->retrieval, groundability check, least-privilege tool attachment, optimizer 3-iteration cap, frozen eval set SHA-256 immutability |
| **Security** | `tests/security/test_security.py` | **21** | Prompt-injection neutralization, unattached tool blocking, SSRF private/metadata IP block, AST calculator RCE/DoS guards, path traversal, API secret redaction |
| **Unit (`tests/unit/`)** | `test_branch_coverage.py`, `test_core_modules.py`, `test_coverage_95.py`, `test_coverage_100.py`, `test_deep_coverage.py`, `test_ingestion.py`, `test_retrieval.py`, `test_schemas.py`, `test_tools.py`, `test_web_api.py` | **127** | Full 35-module 100% statement/branch/function coverage including failover pool, ToolGatekeeper, schema-agnostic CSV, Judge decimal/comma/refusal checks, Critic rollback, CLI & FastAPI endpoints |

---

## CLI Artifact Validation (`forgeai.cli validate`)

Executed after cleanup (`exit code 0` for all 3 runs):
- `python -m forgeai.cli validate --run-dir runs/hr_policy_demo` -> **All artifacts present** (`100.0%` vs `91.67%` baseline)
- `python -m forgeai.cli validate --run-dir runs/ship_spares_demo` -> **All artifacts present** (`88.9% -> 100.0%`)
- `python -m forgeai.cli validate --run-dir runs/unseen_review_demo` -> **All artifacts present** (`90.0% -> 100.0%`)

---

## Live Multi-Provider LLM Verification & Honest Quota Note

- **Holdout Pre-Fix Baseline (`it_helpdesk` Iter 0 live):** `64.0%` (`16/25`), exposing real live formatting/groundability/Groq `gpt-oss-20b` defects fixed in Phase 10.
- **Holdout Post-Fix Live Verification (`it_helpdesk`):** Verified live Intake, Groundability (`4/5` supported, `1/5` true gap only), AgentGenerator (`csv_lookup` + `calculator`), EvalGenerator (`25` frozen cases), and silent failover across Gemini timeout/`503` -> Groq `qwen/qwen3.8-27b`.
- **Full Post-Fix Live Multi-Iteration Sweeps (`finops_policy`, `maritime_safety`, post-fix `it_helpdesk` eval loops):** `PARTIALLY VERIFIED` due to external free-tier quotas/outages (`gemini-3.5-flash-lite` `500 RPD` cap, `gemini-3.1-flash-lite-preview` `503 UNAVAILABLE` / `60s` timeout, Groq `qwen/qwen3.8-27b` `1,000 OTPM`). See `UNSEEN_BRIEF_STRESS_TEST_REPORT.md`.
