# Statement, Branch & Function Coverage Report

> Updated to reflect final verified `100.00%` coverage across all 35 first-party modules. See also `FINAL_TEST_AND_COVERAGE_REPORT.md` and `ui/UI_COVERAGE_REPORT.md`.

**Measured Command:**
```powershell
python -m pytest tests/ --cov=forgeai --cov-branch --cov-report=term-missing --cov-fail-under=100 -v --tb=short
```
**Gate:** `100%` statement + branch coverage enforced in `pyproject.toml` (`fail_under = 100`) and `.github/workflows/ci.yml`.

## Aggregate Metrics (Extracted from Post-Final-Edit `.coverage` + `ast` Analysis)
- **Statement Coverage:** **100.00%** (`3,836 / 3,836` statements covered; `0` missed)
- **Branch Coverage:** **100.00%** (`1,274 / 1,274` branches covered; `0` partial branches)
- **Combined (`pytest-cov --cov-branch`) Coverage:** **100.00%** (`Required test coverage of 100% reached. Total coverage: 100.00%`)
- **Function Coverage (`def`/`async def` in `forgeai/`):** **100.00%** (`206 / 206` functions executed; `0` missed)
- **Frontend Client JS Coverage (`forgeai/web/static/app.js` via Chromium CDP V8 Profiler):** **99.71% inner bytes (`34,453 / 34,554`)**, **96.15% functions (`75 / 78`)**

---

## Per-Module Coverage Table (`pytest-cov`)

| Module | Stmts | Miss | Branch | BrPart | Cover |
|--------|------:|-----:|-------:|-------:|------:|
| `forgeai/cli.py` | 101 | 0 | 20 | 0 | **100%** |
| `forgeai/config.py` | 70 | 0 | 6 | 0 | **100%** |
| `forgeai/core/budget.py` | 82 | 0 | 8 | 0 | **100%** |
| `forgeai/core/text_utils.py` | 61 | 0 | 28 | 0 | **100%** |
| `forgeai/evaluation/eval_generator.py` | 230 | 0 | 94 | 0 | **100%** |
| `forgeai/evaluation/judge.py` | 169 | 0 | 56 | 0 | **100%** |
| `forgeai/generator/agent_generator.py` | 84 | 0 | 18 | 0 | **100%** |
| `forgeai/generator/tournament.py` | 83 | 0 | 20 | 0 | **100%** |
| `forgeai/generator/validators.py` | 72 | 0 | 40 | 0 | **100%** |
| `forgeai/grounding/guard.py` | 193 | 0 | 108 | 0 | **100%** |
| `forgeai/ingestion/chunking.py` | 34 | 0 | 20 | 0 | **100%** |
| `forgeai/ingestion/loaders.py` | 204 | 0 | 84 | 0 | **100%** |
| `forgeai/ingestion/manifest.py` | 42 | 0 | 22 | 0 | **100%** |
| `forgeai/intake/checkpoint.py` | 86 | 0 | 42 | 0 | **100%** |
| `forgeai/intake/interviewer.py` | 156 | 0 | 76 | 0 | **100%** |
| `forgeai/llm/providers.py` | 234 | 0 | 68 | 0 | **100%** |
| `forgeai/optimization/critic_optimizer.py` | 107 | 0 | 38 | 0 | **100%** |
| `forgeai/optimization/regression.py` | 81 | 0 | 16 | 0 | **100%** |
| `forgeai/orchestrator.py` | 219 | 0 | 50 | 0 | **100%** |
| `forgeai/reporting/final_report.py` | 80 | 0 | 42 | 0 | **100%** |
| `forgeai/retrieval/search.py` | 156 | 0 | 56 | 0 | **100%** |
| `forgeai/runtime/agent_runner.py` | 241 | 0 | 124 | 0 | **100%** |
| `forgeai/runtime/output_validator.py` | 23 | 0 | 20 | 0 | **100%** |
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
| `forgeai/web/server.py` | 271 | 0 | 72 | 0 | **100%** |
| **TOTAL** | **3836** | **0** | **1274** | **0** | **100.00%** |
