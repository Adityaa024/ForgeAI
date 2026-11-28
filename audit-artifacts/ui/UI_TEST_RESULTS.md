# UI Test Results — Target 6 End-to-End Browser Verification

## Summary

- **Test Suites:** `tests/e2e/test_workbench_target6.py` + `tests/e2e/test_workbench_e2e.py`
- **Backend Mode:** Real local `uvicorn` FastAPI server (`forgeai.web.server:app`) — zero mocked frontend API responses. (Deterministic LLM fallback runs inside `AgentRunner`/`run_factory` when `PYTEST_CURRENT_TEST` disables external `.env` network keys.)
- **Result:** **2 / 2 E2E suites PASSED (0 failures, 0 console errors, 0 page errors, 0 unexpected HTTP >= 400 responses)**.
- **Artifact Evidence:** `audit-artifacts/ui/playwright_telemetry.json`, `audit-artifacts/ui/screenshots/*.png`.

---

## Checklist of 25 Critical User Journeys

| # | User Journey | Outcome | Key Verification |
|---|---|---|---|
| 1 | Application launch & initial loading | **PASS** | `/`, `/api/health`, `/api/demos`, `/api/runs`, `/api/baseline` settled; `#health-text` shows active mode & tools |
| 2 | Dashboard navigation | **PASS** | All 5 tabs via click + WAI-ARIA keyboard (`Home`, `End`, `ArrowRight`, `ArrowLeft`), DAG node click jump |
| 3 | Create new ForgeAI project | **PASS** | Custom run label `t6_unseen_e2e`, max iters `1`, token budget `500000` |
| 4 | Enter one-paragraph brief | **PASS** | Unseen marine valve brief entered into `#brief-input` (plus XSS probe verified inert) |
| 5 | Upload PDF, CSV, TXT & Markdown | **PASS** | Simultaneous 5-file upload (`marine_valve_manual.pdf`, `valve_catalog.csv`, `safety_notes.txt`, `procurement_rules.md`, sanitized filename) -> `Uploaded 5 file(s)` |
| 6 | Validate invalid & oversized files | **PASS** | Client UI visibly rejected `payload.exe` and `empty_file.txt` (`error-text`); server rejected `.exe` and `>10MB` with HTTP `400` |
| 7 | Complete intake clarifying questions | **PASS** | Checkpoint drawer rendered `#ckpt-questions-list` labeled inputs; answered live before resuming |
| 8 | Review & edit structured requirements | **PASS** | Edited `#ckpt-scope`, `#ckpt-audience`, `#ckpt-must-answer`, `#ckpt-tone`, `#ckpt-refuse` |
| 9 | Approve / Reject / Abort checkpoint | **PASS** | Verified both `#ckpt-edit-btn` (completion) and `#ckpt-abort-btn` (clean abort recovery) + `#ckpt-approve-btn` (`test_workbench_e2e.py`) |
| 10 | Start agent generation | **PASS** | `#launch-btn` disabled with `"Building & Verifying..."`, started background pipeline |
| 11 | Monitor 9-stage pipeline | **PASS** | Polled `/api/runs/{id}/status`; DAG updated completion status across all 9 stages |
| 12 | Inspect grounding & missing info | **PASS** | Verified `#grounding-list`, `#grounding-summary-badge` |
| 13 | Review generated agent definition | **PASS** | Inspected `#tool-ledger-list` & `#agent-def-preview` JSON |
| 14 | Inspect generated evaluation cases | **PASS** | Verified `27` cases rendered for `ship_spares_demo` in `#eval-cases-tbody` |
| 15 | Execute evaluation | **PASS** | Real unseen run executed stratified eval generation, runner & judge end-to-end |
| 16 | Inspect passing & failing cases | **PASS** | Verified `#case-filter-select` filtering (`All`, `Passed Only` = 27, `Failed Only` = 0) |
| 17 | Open Case Autopsy & inspect evidence | **PASS** | Clicked `Inspect`; verified expected facts, answer, tools, retrieved docs, checks; closed via `Escape` and `#close-autopsy-btn` |
| 18 | Optimization monitoring | **PASS** | Rendered `#iterations-list` and rollback/accepted badges |
| 19 | Compare versions & scorecards | **PASS** | Rendered SVG polyline chart (`#scorecard-chart-wrap svg`) and 5 metric progress bars |
| 20 | Execute regression testing | **PASS** | Clicked `#run-regress-btn` -> verified SHA-256 diff (`Added: remote_addendum_2026_v2.md`) |
| 21 | Review final reports & baseline | **PASS** | Verified rendered Markdown tables/headings in `#final-report-md` & `#baseline-comparison-view` |
| 22 | Download & inspect generated artifacts | **PASS** | Playwright `expect_download()` verified all 5 artifacts (`agent_definition.json` 5,446 B, `requirements.json` 7,522 B, `eval_dataset.json` 23,622 B, `scorecard.json` 3,264 B, `final_report.md` 3,918 B) |
| 23 | Open generic Agent Chat Runner | **PASS** | Loaded `ship_spares_demo` and `hr_policy_demo` dynamically into Tab 5 |
| 24 | Normal questions, citations, refusals, tools | **PASS** | Verified `calculator`/`csv_lookup` trace (`Tools Executed:`), `.citation-chip` chips, out-of-scope refusal, and quick prompt buttons |
| 25 | Switch projects & verify persisted state | **PASS** | Switched between `unseen` run, `ship_spares_demo`, `hr_policy_demo`, and reloaded browser (`page.reload()`) |

