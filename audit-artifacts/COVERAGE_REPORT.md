# Statement, Branch & Function Coverage Report

**Measured Command:**
```powershell
python -m pytest tests/ --cov=forgeai --cov-branch --cov-report=term-missing --cov-fail-under=92 -v --tb=short
```
**Gate:** `>= 92%` combined statement + branch coverage (enforced in `pyproject.toml` and `.github/workflows/ci.yml`).

## Aggregate Metrics (Extracted from `.coverage` + `ast` Analysis)
- **Statement Coverage:** **94.96%** (`3501 / 3687` statements covered; `186` missed)
- **Branch Coverage:** **84.63%** (`1024 / 1210` branches covered; `160` partial branches)
- **Combined (`pytest-cov --cov-branch`) Coverage:** **92.40%** (Gate: `>= 92%` — PASS)
- **Function Coverage (`def`/`async def` in `forgeai/`):** **97.50%** (`195 / 200` functions executed)

---

## Per-Module Coverage Table

| Module | Stmts | Miss | Branch | BrPart | Cover | Risk Assessment for Remaining Gaps |
|--------|------:|-----:|-------:|-------:|------:|------------------------------------|
| `forgeai/config.py` | 56 | 0 | 0 | 0 | **100%** | Complete |
| `forgeai/core/budget.py` | 82 | 0 | 8 | 0 | **100%** | Complete |
| `forgeai/schemas/common.py` | 56 | 0 | 2 | 0 | **100%** | Complete |
| `forgeai/schemas/evaluation.py` | 120 | 0 | 0 | 0 | **100%** | Complete |
| `forgeai/tools/current_date.py` | 14 | 0 | 0 | 0 | **100%** | Complete |
| `forgeai/schemas/agent_definition.py` | 83 | 1 | 2 | 0 | **99%** | Minor validator (`empty_str_to_none`) |
| `forgeai/schemas/report.py` | 113 | 0 | 40 | 2 | **99%** | Low: Markdown optional branches |
| `forgeai/schemas/requirements.py` | 73 | 0 | 24 | 1 | **99%** | Low: Markdown optional block |
| `forgeai/core/text_utils.py` | 38 | 0 | 18 | 1 | **98%** | Low: empty suffix branch |
| `forgeai/ingestion/chunking.py` | 34 | 0 | 20 | 1 | **98%** | Low: trailing chunk condition |
| `forgeai/schemas/documents.py` | 45 | 0 | 2 | 1 | **98%** | Complete |
| `forgeai/orchestrator.py` | 217 | 3 | 48 | 7 | **96%** | Low: rare tournament/budget fallback paths |
| `forgeai/tools/registry.py` | 70 | 1 | 10 | 2 | **96%** | Low: unknown schema lookup |
| `forgeai/optimization/critic_optimizer.py` | 107 | 1 | 38 | 6 | **95%** | Low: secondary no-op patch fallbacks |
| `forgeai/retrieval/search.py` | 156 | 8 | 56 | 3 | **95%** | Low: degenerate empty-corpus branches |
| `forgeai/generator/tournament.py` | 83 | 3 | 20 | 3 | **94%** | Low: empty candidate branch |
| `forgeai/reporting/final_report.py` | 80 | 3 | 42 | 4 | **94%** | Low: alternate verdict formatting |
| `forgeai/tools/public_http.py` | 62 | 3 | 18 | 2 | **94%** | Low: DNS resolution socket edge cases |
| `forgeai/cli.py` | 101 | 5 | 20 | 3 | **93%** | Low: `__main__` entrypoint & `ui` Streamlit subprocess wrapper |
| `forgeai/generator/validators.py` | 72 | 4 | 40 | 4 | **93%** | Low: secondary prompt-check warnings |
| `forgeai/grounding/guard.py` | 163 | 8 | 88 | 7 | **93%** | Low: partial overlap edge branches |
| `forgeai/generator/agent_generator.py` | 81 | 5 | 16 | 3 | **92%** | Low: LLM invalid JSON fallback |
| `forgeai/intake/checkpoint.py` | 78 | 3 | 34 | 4 | **92%** | Low: interactive input cancellation edge |
| `forgeai/intake/interviewer.py` | 156 | 8 | 76 | 9 | **92%** | Low: interactive stdin empty-input loop |
| `forgeai/tools/csv_lookup.py` | 64 | 3 | 28 | 4 | **92%** | Low: malformed filter coercion edge |
| `forgeai/runtime/output_validator.py` | 23 | 2 | 20 | 2 | **91%** | Low: schema coercion fallback |
| `forgeai/llm/providers.py` | 185 | 15 | 52 | 8 | **90%** | Medium: live API client creation / timeout backoff sub-paths (mocked in tests) |
| `forgeai/optimization/regression.py` | 81 | 4 | 16 | 4 | **90%** | Low: identical-corpus shortcut branches |
| `forgeai/ingestion/loaders.py` | 206 | 20 | 86 | 12 | **89%** | Low: rare PyMuPDF table extraction errors |
| `forgeai/web/server.py` | 247 | 16 | 64 | 16 | **89%** | Medium: background job concurrency & rare 4xx error handlers |
| `forgeai/evaluation/judge.py` | 162 | 14 | 56 | 6 | **88%** | Medium: live Tier-2 judge tie-breaking edge branches |
| `forgeai/ingestion/manifest.py` | 42 | 4 | 22 | 4 | **88%** | Low: unreadable OS file permission edge |
| `forgeai/tools/calculator.py` | 65 | 6 | 24 | 5 | **88%** | Low: Python <3.8 `visit_Num` compatibility & rare AST node errors |
| `forgeai/evaluation/eval_generator.py` | 230 | 26 | 96 | 16 | **87%** | Medium: live LLM candidate filter branches vs deterministic synthesis |
| `forgeai/runtime/agent_runner.py` | 242 | 20 | 124 | 20 | **86%** | Medium: live LLM multi-turn tool-call loop vs deterministic extraction |
| **TOTAL** | **3687** | **186** | **1210** | **160** | **92.40%** | `94.96%` stmts, `84.63%` branches, `97.50%` functions |

---

## Uncovered Functions (`5 / 200`) & Gap Analysis
1. `forgeai/cli.py:162` (`ui`) — invokes `subprocess.run(["streamlit", "run", ...])` wrapper; low risk because FastAPI workbench is primary UI and Streamlit imports/runs separately.
2. `forgeai/llm/providers.py:108` (`_get_client`) — constructs live `httpx.Client`; bypassed intentionally in mocked HTTP unit tests.
3. `forgeai/llm/providers.py:209` (`complete_json`) — unused helper wrapper; core modules call `complete_structured`. Low risk.
4. `forgeai/schemas/agent_definition.py:51` (`empty_str_to_none`) — Pydantic pre-validator returning `None` on blank optional string. Low risk.
5. `forgeai/tools/calculator.py:53` (`visit_Num`) — legacy Python `<3.8` AST node method (`ast.Constant` handles all numeric literals on Python 3.13). Zero risk.
