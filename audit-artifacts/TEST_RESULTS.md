# Test Execution Results

> Updated with final Phase 11.6 post-remediation suite run (`task-2669`, vs. `6189cf7` baseline `163`). See `FINAL_TEST_AND_COVERAGE_REPORT.md`, `FINAL_QUALITY_REPORT.md`, `RELEASE_READINESS_REPORT.md`, `LIVE_EVALUATION_RESULTS.md`, and `audit-artifacts/ui/UI_TEST_RESULTS.md`.

**Command Executed:**
```powershell
python -m pytest tests/ --cov=forgeai --cov-branch --cov-report=term-missing --cov-fail-under=100 -v --tb=short
```
**Environment:** Windows (`win32`), Python `3.13.4`, `pytest 9.0.2`, `pytest-cov 7.0.0`, `anyio 4.12.1`, `asyncio 1.4.0`.  
**Outcome:** **165 passed, 0 failed, 0 skipped** in `485.41s (0:08:05)` — **exit code 0**.  
**Coverage Gate:** `--cov-fail-under=100` with `--cov-branch` PASSED (**100.00%**).

---

## Suite Breakdown (Observed from Final Pytest Output)

| Category | Test Files | Collected & Passed | Key Areas Covered |
|---|---|---:|---|
| **E2E, UI/UX, Accessibility & Security** | `tests/e2e/test_workbench_e2e.py`, `tests/e2e/test_workbench_target6.py` | **2** | Live FastAPI/Uvicorn Chromium Playwright browser verification across all 25 journeys + Multi-Provider Dashboard (`#provider-dashboard-card`), multi-format uploads + `.exe`/0B/`>10MB` rejection, Intake Q&A + Checkpoint Edit/Approve/Abort, 5 real artifact downloads, Chat + XSS checks, Regression mode, `axe-core` WCAG 2.2 AA (`0` violations across Dark/Light states), 6 viewports (`1440`..`360`), CDP V8 JS coverage (`99.73%`) |
| **Integration** | `tests/integration/test_pipeline.py` | **7** | End-to-end HR & procurement ingestion->retrieval, groundability check, least-privilege tool attachment, optimizer 3-iteration cap, frozen eval set SHA-256 immutability |
| **Security** | `tests/security/test_security.py` | **22** | Prompt-injection neutralization, unattached tool blocking, SSRF private/metadata IP block, AST calculator RCE/DoS guards, path traversal & upload preset confinement (`SEC-01`), citation prefix validation (`SEC-02`), API secret redaction |
| **Unit (`tests/unit/`)** | `test_branch_coverage.py`, `test_core_modules.py`, `test_coverage_95.py`, `test_coverage_100.py`, `test_deep_coverage.py`, `test_ingestion.py`, `test_provider_manager_and_limitations.py`, `test_retrieval.py`, `test_schemas.py`, `test_tools.py`, `test_web_api.py` | **134** | Full 36-module 100% statement/branch/function coverage including project/org-aware `ProviderManager`, cooldown wait recovery, single-pass structured runtime contract, safety-aware rollback restoration, local semantic embeddings, scanned PDF OCR, atomic facts, maritime `weather deck` guard, corpus cache, concurrent eval, ToolGatekeeper, Phase 11.6 `calculat*`/exclusion-stem/live-inventory/offline-model attribution guards, CLI & FastAPI endpoints |

---

## CLI Artifact Validation (`forgeai.cli validate`)

Executed (`exit code 0` for all 3 runs):
- `python -m forgeai.cli validate --run-dir runs/hr_policy_demo` -> **All artifacts present** (`100.0%` vs `91.67%` baseline)
- `python -m forgeai.cli validate --run-dir runs/ship_spares_demo` -> **All artifacts present** (`100.0%`, `1.0` vs `0.9167` human baseline)
- `python -m forgeai.cli validate --run-dir runs/unseen_review_demo` -> **All artifacts present** (`100.0%`)

---

## Live Multi-Provider LLM Verification & Offline Holdout Separation

- **Holdout Pre-Fix Baseline (`it_helpdesk` Iter 0 live):** `64.0%` (`16/25`), `0.08` hallucination rate (`holdout_it_helpdesk_before_fixes.json`).
- **Live Multi-Provider End-to-End Verification (`task-1842`):** Distributed `42` live LLM calls (`25,114` tokens + `4` cache hits) cleanly across Gemini `primary` (`gcp_project_primary`, `19` calls), separate-project `gemini_backup` (`gcp_project_backup`, `17` calls), and Groq `groq_backup` (`groq_org_default`, `6` calls), automatically recovering from live Gemini `503` spikes and Groq `429 OTPM` limits (`FINAL_PROVIDER_STRESS_TEST_REPORT.md`).
- **Offline Unseen Holdouts After Part 5 Remediations (`task-1842`):** `it_helpdesk` `25/25 (1.0)`, `finops_policy` `24/24 (1.0)`, `maritime_safety` `19/20 (0.95, public_http_get blocked on weather deck)`.
