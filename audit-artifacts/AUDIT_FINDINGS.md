# Audit Findings Register

## Summary
- **P0 (Critical):** 0 found (core pipeline, security guards, tool isolation, and unattended execution are genuine and functional).
- **P1 (High):** 3 found — all **3 fixed and VERIFIED** (`P1-01`, `P1-02`, `P1-03`).
- **P2 (Medium):** 5 found — all **5 fixed and VERIFIED** (`P2-01` through `P2-05`).

---

## Findings Detail & Verification Status

### P1-01 — Synthetic PDF Disclaimer Text Pollutes Eval Questions, Groundability Evidence, and Chat Transcripts
- **Status:** `VERIFIED` (Fixed)
- **Affected Requirement:** R2 (Groundability), R4 (Eval Generator), R9 (Demo Artifacts)
- **Original Evidence:** `runs/ship_spares_demo/transcripts/sample_chat.txt` contained `"Fictional entities only?"` and `runs/hr_policy_demo/grounding/groundability_report.md` cited `"SYNTHETIC DATA — Generated for ForgeAI Demo"`.
- **Actual Change Made:** Created centralized `forgeai/core/text_utils.py` (`is_boilerplate_sentence`, `extract_clean_sentences`, `derive_agent_name`) and integrated it across `forgeai/evaluation/eval_generator.py`, `forgeai/grounding/guard.py`, and `forgeai/runtime/agent_runner.py`.
- **Verification Proof:** Re-ran `python scripts/run_demos_and_baseline.py` (exit 0); inspected `runs/ship_spares_demo/transcripts/sample_chat.txt` and `runs/hr_policy_demo/grounding/groundability_report.md` (zero boilerplate leakage) plus `tests/unit/test_branch_coverage.py::TestTextUtilsAndIngestionBranches::test_text_utils_and_markdown_sections`.

### P1-02 — Groundability Guard Picks First Sentence of First Chunk Rather Than Topic-Matching Fact
- **Status:** `VERIFIED` (Fixed)
- **Affected Requirement:** R2 (Groundability Guard)
- **Original Evidence:** `runs/hr_policy_demo/grounding/groundability_report.md` listed unrelated sentences under `remote-work handbooks` and extracted awkward topic strings (`"shore staff across our leave"`).
- **Actual Change Made:** Refined topic extraction regex in `forgeai/intake/interviewer.py` and updated `forgeai/grounding/guard.py` to select highest-overlap non-boilerplate sentences.
- **Verification Proof:** Re-ran demos (`scripts/run_demos_and_baseline.py`) and verified `runs/hr_policy_demo/grounding/groundability_report.md` + `runs/unseen_review_demo/report/final_report.md` (`mfa setup` flagged and moved to `must_refuse`).

### P1-03 — Deterministic Runtime False Refusal (`wrong_refusal`) on Valid Short-Keyword Queries
- **Status:** `VERIFIED` (Fixed)
- **Affected Requirement:** R8 (Runnable Product), R6 (Optimizer)
- **Original Evidence:** `eval_822e44480348` (`"Please state the documented policy details about surcharge."`) returned `abstained: True` despite `nordic_marine_terms.pdf` entering `retrieved_doc_ids`.
- **Actual Change Made:** Expanded query-framing stopwords in `AgentRunner._answer_deterministic` inside `forgeai/runtime/agent_runner.py` so token overlap measures substantive domain terms.
- **Verification Proof:** Re-ran `scripts/run_demos_and_baseline.py`; `ship_spares_demo` rose `0.8519 -> 0.963` overall score with clean surcharge answers.

### P2-01 — Exact Alphanumeric Part/SKU Codes Outranked by Generic Prose in Hybrid Search
- **Status:** `VERIFIED` (Fixed)
- **Affected Requirement:** R3 / R8 / Demo B
- **Original Evidence:** Queries containing SKU codes like `SP-1002` had CSV document provenance omitted or outranked by multi-word prose matches.
- **Actual Change Made:** Added exact alphanumeric code boost (`\b[a-z]{1,6}-?\d{2,6}\b`) in `forgeai/retrieval/search.py` and appended CSV source `document_id` into `retrieved_doc_ids` in `forgeai/runtime/agent_runner.py`.
- **Verification Proof:** Verified in `runs/ship_spares_demo/transcripts/sample_chat.txt` (`Tools Used: ['csv_lookup'] | Citations: 3`) and `tests/unit/test_branch_coverage.py::TestRetrievalToolsAndRuntimeBranches::test_runner_yaml_and_csv_keyword_lookup`.

### P2-02 — Mid-Word Truncated Agent Names in Reports & UI
- **Status:** `VERIFIED` (Fixed)
- **Affected Requirement:** R7 (Honest Reporting), UX
- **Original Evidence:** Report headers read `"# ForgeAI Quality Report: I need an assistant that answers HR policy quest"`.
- **Actual Change Made:** Implemented word-boundary clean title derivation via `derive_agent_name` in `forgeai/core/text_utils.py` and wired it into `forgeai/generator/agent_generator.py`.
- **Verification Proof:** Verified updated agent names across runs (`HR policy questions Assistant`, `Procurement assistant (vessel superintendents)`, `IT helpdesk assistant (new engineers)`).

### P2-03 — Sample Chat Transcripts Don't Exercise Tool Execution
- **Status:** `VERIFIED` (Fixed)
- **Affected Requirement:** R8, R9
- **Original Evidence:** `runs/ship_spares_demo/transcripts/sample_chat.txt` showed `Tools Used: []` for all sampled turns.
- **Actual Change Made:** Updated Stage 8 in `forgeai/orchestrator.py` to sample `answerable`, `multi_document`, `tool_required`, and `out_of_scope` turns.
- **Verification Proof:** Inspected regenerated `runs/ship_spares_demo/transcripts/sample_chat.txt` confirming `Tools Used: ['csv_lookup'] | Citations: 3`.

### P2-04 — Foundry Workbench UI Uses Raw `<pre>` Blocks & Lacks Interactive Drill-Downs
- **Status:** `VERIFIED` (Fixed)
- **Affected Requirement:** Stretch S6 / UX
- **Original Evidence:** `#final-report-md` and `#baseline-comparison-view` used plain `<pre>` blocks; eval rows lacked drill-downs and pipeline DAG nodes were non-interactive.
- **Actual Change Made:** Updated `forgeai/web/static/index.html`, `styles.css`, and `app.js` with a safe DOM Markdown renderer (`appendInlineMarkdown` + `renderSafeMarkdown`, zero `innerHTML`), clickable 9-stage DAG navigation, visual metric progress bars, expandable per-case `Case Autopsy` drawer, non-wrapping 2x2 `.kpi-strip`, and proper `#regression-results` reset/loading state.
- **Verification Proof:** Visually inspected Playwright screenshots (`audit-artifacts/screenshots/factory_console.png`, `report_and_baseline.png`, `agent_chat_runner.png`) plus `tests/e2e/test_workbench_e2e.py::test_foundry_workbench_e2e_and_accessibility` passing (including XSS escape verification).

### P2-05 — Branch Coverage (`--cov-branch`) Below `92%` Target
- **Status:** `VERIFIED` (Fixed)
- **Affected Requirement:** QA / CI Enforcement
- **Original Evidence:** Initial `--cov-branch` measured `88.98%` combined statement+branch coverage while `.github/workflows/ci.yml` lacked `--cov-branch`.
- **Actual Change Made:** Added `tests/unit/test_branch_coverage.py` (including rollback & budget exhaustion tests), stabilized E2E tests in `tests/e2e/test_workbench_e2e.py`, and added `--cov-branch` to `.github/workflows/ci.yml`.
- **Verification Proof:** Executed `python -m pytest tests/ --cov=forgeai --cov-branch --cov-report=term-missing --cov-fail-under=92 -v --tb=short` — **147 passed in 118.69s, exit code 0, Total coverage: 92.40% (3687 statements, 186 missed; 1210 branches, 160 partial)**.
