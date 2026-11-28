# Statement, Branch & Function Coverage Report

> Updated to reflect final post-audit verified `100.00%` coverage across all 36 first-party modules (vs. `6189cf7` baseline: `4,453 / 1,470 / 246`). See also `FINAL_TEST_AND_COVERAGE_REPORT.md`, `FINAL_QUALITY_REPORT.md`, `RELEASE_READINESS_REPORT.md`, and `ui/UI_COVERAGE_REPORT.md`.

**Measured Command:**
```powershell
python -m pytest tests/ --cov=forgeai --cov-branch --cov-report=term-missing --cov-fail-under=100 -v --tb=short
```
**Gate:** `100%` statement + branch coverage enforced in `pyproject.toml` (`fail_under = 100`) and `.github/workflows/ci.yml`.

## Aggregate Metrics (Extracted from Post-Final-Edit `.coverage` + `ast` Analysis)
- **Statement Coverage:** **100.00%** (`4,501 / 4,501` statements covered; `0` missed)
- **Branch Coverage:** **100.00%** (`1,496 / 1,496` branches covered; `0` partial branches)
- **Combined (`pytest-cov --cov-branch`) Coverage:** **100.00%** (`Required test coverage of 100% reached. Total coverage: 100.00%`)
- **Function Coverage (`def`/`async def` in `forgeai/`):** **100.00%** (`249 / 249` functions executed; `0` missed)
- **Frontend Client JS Coverage (`forgeai/web/static/app.js` via Chromium CDP V8 Profiler):** **99.73% inner bytes (`37,064 / 37,165`)**, **95.06% functions (`77 / 81`)**

---

## Per-Module Coverage Table (`pytest-cov`)

| Module | Stmts | Miss | Branch | BrPart | Cover |
|--------|------:|-----:|-------:|-------:|------:|
| `forgeai/cli.py` | 101 | 0 | 20 | 0 | **100%** |
| `forgeai/config.py` | 72 | 0 | 6 | 0 | **100%** |
| `forgeai/core/budget.py` | 87 | 0 | 8 | 0 | **100%** |
| `forgeai/core/text_utils.py` | 61 | 0 | 28 | 0 | **100%** |
| `forgeai/evaluation/eval_generator.py` | 240 | 0 | 102 | 0 | **100%** |
| `forgeai/evaluation/judge.py` | 184 | 0 | 64 | 0 | **100%** |
| `forgeai/generator/agent_generator.py` | 85 | 0 | 18 | 0 | **100%** |
| `forgeai/generator/tournament.py` | 83 | 0 | 20 | 0 | **100%** |
| `forgeai/generator/validators.py` | 73 | 0 | 40 | 0 | **100%** |
| `forgeai/grounding/guard.py` | 193 | 0 | 108 | 0 | **100%** |
| `forgeai/ingestion/chunking.py` | 34 | 0 | 20 | 0 | **100%** |
| `forgeai/ingestion/loaders.py` | 219 | 0 | 86 | 0 | **100%** |
| `forgeai/ingestion/manifest.py` | 42 | 0 | 22 | 0 | **100%** |
| `forgeai/intake/checkpoint.py` | 86 | 0 | 42 | 0 | **100%** |
| `forgeai/intake/interviewer.py` | 156 | 0 | 76 | 0 | **100%** |
| `forgeai/llm/manager.py` | 404 | 0 | 122 | 0 | **100%** |
| `forgeai/llm/providers.py` | 270 | 0 | 88 | 0 | **100%** |
| `forgeai/optimization/critic_optimizer.py` | 114 | 0 | 44 | 0 | **100%** |
| `forgeai/optimization/regression.py` | 81 | 0 | 16 | 0 | **100%** |
| `forgeai/orchestrator.py` | 258 | 0 | 58 | 0 | **100%** |
| `forgeai/reporting/final_report.py` | 81 | 0 | 42 | 0 | **100%** |
| `forgeai/retrieval/search.py` | 215 | 0 | 68 | 0 | **100%** |
| `forgeai/runtime/agent_runner.py` | 288 | 0 | 152 | 0 | **100%** |
| `forgeai/runtime/output_validator.py` | 33 | 0 | 28 | 0 | **100%** |
| `forgeai/schemas/agent_definition.py` | 83 | 0 | 2 | 0 | **100%** |
| `forgeai/schemas/common.py` | 56 | 0 | 2 | 0 | **100%** |
| `forgeai/schemas/documents.py` | 45 | 0 | 2 | 0 | **100%** |
| `forgeai/schemas/evaluation.py` | 120 | 0 | 0 | 0 | **100%** |
| `forgeai/schemas/report.py` | 113 | 0 | 40 | 0 | **100%** |
| `forgeai/schemas/requirements.py` | 73 | 0 | 24 | 0 | **100%** |
| `forgeai/tools/calculator.py` | 62 | 0 | 24 | 0 | **100%** |
| `forgeai/tools/csv_lookup.py` | 59 | 0 | 24 | 0 | **100%** |
| `forgeai/tools/current_date.py` | 14 | 0 | 0 | 0 | **100%** |
| `forgeai/tools/public_http.py` | 62 | 0 | 18 | 0 | **100%** |
| `forgeai/tools/registry.py` | 70 | 0 | 10 | 0 | **100%** |
| `forgeai/web/server.py` | 284 | 0 | 72 | 0 | **100%** |
| **TOTAL** | **4501** | **0** | **1496** | **0** | **100.00%** |
