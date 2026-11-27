# Top High-Value Engineering Improvements Roadmap (`TOP_IMPROVEMENTS_ROADMAP.md`)

Focused strictly on measurable accuracy, generalization, reliability, and product differentiation (rejecting cosmetic bloat).

---

## Implemented in Phase 10 (Completed & Verified)

| ID | Priority | Problem Solved | Fix Applied & Measured Benefit |
|---|---|---|---|
| **IMP-01** | **P0** | Groq failover model `openai/gpt-oss-20b` threw `HTTP 400 tool_use_failed` (`browser.open`) when tools were absent, and `qwen/qwen3.8-27b` hit `1,000 OTPM` cap on `max_tokens > 1000`. | Switched `.env` & `providers.py` Groq default to `qwen/qwen3.8-27b`, clamped `max_tokens=min(mtok, 900)` on Groq Qwen endpoints, and rotated active Gemini model from exhausted `gemini-3.5-flash-lite` (500 RPD) to `gemini-3.1-flash-lite-preview`. Eliminated all Groq HTTP 400 crashes. |
| **IMP-02** | **P0** | Live Groundability Guard downgraded valid brief topics (`VPN connectivity`, `MFA resets`, `laptop warranty`) into `must_refuse_topics` on `it_helpdesk` (`1/5` supported, poisoning the agent). | Added verbatim quote instruction (`4-10 words verbatim`), acronym expansion (`_expand_topic_tokens`: `multi-factor authentication -> mfa`), raising live `it_helpdesk` Groundability accuracy from **1/5 to 4/5 supported (`100%` precision: ONLY true gap flagged)**. |
| **IMP-03** | **P0** | Live `judge.py` false negatives on valid answers (`$11,210.00` vs `11210.0`, Unicode non-breaking hyphens `DOCK‑TB4`, 2-digit policy numbers `14`, and clean refusal without `abstained=true`). | Updated `judge.py` (`strip_markdown_formatting` hyphen normalization, comma-stripped float tolerance in `tool_contract`, `w.isdigit()` in `fact_coverage`, refusal-consistent `citation_validity`) + `agent_runner.py` (`REFUSED -> abstained=True` & invalid citation cleanup). |
| **IMP-04** | **P0** | Tool Gatekeeper failed on `finops_policy` `"computes total"` and falsely triggered `public_http_get` on `"weather deck"` in maritime hazmat manuals; CSV question formulation ignored `infer_csv_columns`. | Refined `ToolGatekeeper` preconditions (`calculator` triggers + tight external-weather triggers) and wired `infer_csv_columns` into `EvalGenerator._formulate_question_from_sentence`. Verified `maritime_safety` offline excludes `public_http_get`. |
| **IMP-05** | **P0** | GitHub CI failed (`RuntimeError: python-multipart required`), WCAG `axe-core` flagged 3 UI defects, mobile `390x844` clipped table `Inspect` buttons, and Checkpoint Abort caused transient 404 + orphaned dirs. | Added `python-multipart>=0.0.9` to `pyproject.toml`, set `--cov-fail-under=100`, fixed WCAG label/scroll/contrast defects (`0` axe violations), card-stacked mobile tables (`0` clipped buttons), sanitized upload filenames, and added real downloads & Intake Q&A Checkpoint editor. |

---

## Prioritized Backlog (P1–P3 Remaining Opportunities)

| Priority | Improvement | Problem Solved & Current Limitation | Proposed Solution | Complexity / Regression Risk |
|---|---|---|---|---|
| **P1** | **Bounded Concurrent Evaluation + Multi-Key Round-Robin Load Spreading** | Sequential per-case Runner + Judge calls take ~4–6 min under single-key free-tier `15 RPM` limits, while hitting one key until 429 wastes cross-key headroom. | Track per-endpoint sliding RPM/TPM windows inside `LLMProvider` to proactively round-robin healthy endpoints *before* hitting 429, plus optional `max_concurrency=2` thread pool for evaluation cases. Expected **2–3× live speedup**. | Medium / Low (requires thread-safe `BudgetTracker` lock — `_LOCK` pattern already proven in `server.py`). |
| **P1** | **Adaptive Endpoint Model List on Daily Quota (`GenerateRequestsPerDay`)** | When `gemini-flash-lite-latest` exhausts its `500 RPD` bucket, retries still attempt the primary model before failover or hit `groq` OTPM limits. | Automatically mark `(endpoint, model)` pairs returning `GenerateRequestsPerDay` as day-exhausted and fall back through a configured model list (e.g., `gemini-3.1-flash-lite-preview` -> Groq `qwen/qwen3.8-27b` -> Ollama). | Low / Low |
| **P2** | **Clause-Level Fact Decomposition in `EvalGenerator` & `Judge`** | Long multi-clause sentences (separated by `;` or bullets) in `expected_facts` dilute token-overlap scoring when an LLM answers the asked sub-clause concisely. | Split semi-colon/compound factual sentences into atomic sub-facts during `EvalGenerator` synthesis. Improves precision of `fact_coverage` without lowering threshold rigor. | Low / Medium (requires regenerating baseline demos to verify no score inflation). |
| **P2** | **Lightweight Local Dense-Vector Option (`fastembed` / `sentence-transformers` Optional Extra)** | Lexical FTS5 + TF-IDF misses unseen conceptual synonyms absent exact keyword overlap (e.g. `"home broadband"` vs `"personal fiber"`) when offline. | Add an optional `--dense` hybrid embedding backend (`all-MiniLM-L6-v2` via ONNX) keeping FTS5+TF-IDF as zero-dependency default. | Medium / Low |
| **P3** | **Free-Tier Cloud Hosting Blueprint (Render / Hugging Face Spaces Dockerfile) & Multi-Run Export** | Project is runnable locally via FastAPI & `app/streamlit_app.py`, but lacks a one-click `Dockerfile` / `render.yaml` healthcheck bundle. | Commit a minimal `Dockerfile` + `render.yaml` pointing `uvicorn forgeai.web.server:app` to `$PORT` with demo runs pre-populated. | Low / Zero |

