# Final Test & Coverage Report

**Verification Date:** 2026-11-28  
**CI Enforced Gate:** `pyproject.toml` (`fail_under = 100`) & `.github/workflows/ci.yml` (`pytest tests/ -v --cov=forgeai --cov-branch --cov-report=term-missing --cov-fail-under=100` + `pytest tests/e2e/ -v`)

---

## 1. Python Code Coverage Summary (Zero Exclusions)

Executed via `python -m pytest tests/ --cov=forgeai --cov-branch --cov-report=term-missing --cov-fail-under=100 -v --tb=short`:

| Metric | Covered | Total | Rate | Method |
|---|---:|---:|---:|---|
| **Statement Coverage** | 4,453 | 4,453 | **100.00%** | `pytest-cov` / `coverage.py` across all 36 modules |
| **Branch Coverage** | 1,470 | 1,470 | **100.00%** | `coverage.py --cov-branch` (`0` partial branches) |
| **Function Coverage** | 246 | 246 | **100.00%** | AST function-body intersection against `.coverage` |

**Packaging / Environment Fix Applied:** Added `python-multipart>=0.0.9` to `pyproject.toml` dependencies (fixing the GitHub Actions collection error on FastAPI `UploadFile` endpoints) and `axe-core` installation inside `.github/workflows/ci.yml`.

---

## 2. Automated Pytest Suite Breakdown

| Category | Scope Verified | Outcome |
|---|---|---|
| `tests/unit/` | Schemas, ingestion loaders, retrieval FTS5/TF-IDF, safe AST calculator, CSV lookup, current_date, public_http SSRF guard, multi-provider failover, validators, judge, critic rollback, server upload/download | **PASSED** (`100%`) |
| `tests/integration/` | Document-to-index flow, Groundability Guard, Tool Gatekeeper discipline, max-3 iteration & SHA-256 frozen eval invariants | **PASSED** (`100%`) |
| `tests/security/` | Prompt injection neutralization, unattached tool execution block, OutputValidator hallucinated-tool rejection, private/loopback/metadata IP SSRF block, calculator RCE/DoS AST blocks, path traversal prefix-bypass block, secret redaction | **PASSED** (`100%`) |
| `tests/e2e/` | Real `uvicorn` FastAPI + Chromium Playwright journeys, multi-format uploads + `.exe`/empty/`>10MB` rejection, Intake Q&A + Checkpoint Approve/Edit/Abort, 5 real artifact downloads, Chat + XSS payloads, Regression Mode, `axe-core` WCAG 2.2 AA, 6-viewport geometry, V8 CDP coverage | **PASSED** (`2 / 2`) |
| **Total Suite** | **163 / 163 tests** (`316.88s`) | **PASSED (0 failures, 0 skipped)** |

---

## 3. Canonical Offline Runs & Baseline Check (Clearly Distinguished from Live LLM Results)

Executed with `FORGEAI_LLM_PROVIDER="offline"`:

| Workflow | Mode | Iter 0 -> Final | Eval Cases | Tools Selected | `forgeai.cli validate` |
|---|---|---|---:|---|---|
| **Demo A — HR Policy Assistant** (`runs/hr_policy_demo`) | `deterministic_offline_fallback` | `91.67%` -> `100.0%` *(Human Baseline: `91.67%`)* | 24 | `[]` | **EXIT 0 (Valid)** |
| **Demo B — Ship-Spares Procurement** (`runs/ship_spares_demo`) | `deterministic_offline_fallback` | `88.9%` -> `100.0%` *(fixed decimal trailing-period regex in `judge.py`)* | 27 | `['csv_lookup', 'calculator', 'current_date']` | **EXIT 0 (Valid)** |
| **Demo C — Unseen Review IT** (`runs/unseen_review_demo`) | `deterministic_offline_fallback` | `90.0%` -> `100.0%` | 20 | `[]` | **EXIT 0 (Valid)** |

*(See `UNSEEN_BRIEF_STRESS_TEST_REPORT.md` for separate live multi-provider LLM accuracy results under free-tier API quotas and exact comparison against offline holdouts.)*

