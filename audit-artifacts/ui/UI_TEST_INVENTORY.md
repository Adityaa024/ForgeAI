# UI Test Inventory — ForgeAI Foundry Workbench

Complete inventory of routes, views, components, interactive controls, expected vs. actual browser behaviour, verification status, and evidence artifacts verified by Playwright (`tests/e2e/test_workbench_target6.py`, `tests/e2e/test_workbench_e2e.py`).

## 1. Routes & Static Entrypoints

| Route / Asset | Purpose | Verified Behaviour | Status | Evidence |
|---|---|---|---|---|
| `GET /` | Foundry Workbench HTML shell (`index.html`) | Serves workbench UI with landmarks & initial boot calls | PASS | `playwright_telemetry.json` (`J1_initial_load`) |
| `GET /static/styles.css` | Foundry Workbench responsive & theme CSS | Dark/Light CSS tokens, 6-viewport responsive layout & mobile cards | PASS | `screenshots/*.png` |
| `GET /static/app.js` | Safe-DOM client controller (zero `innerHTML`) | Controls 5 panels, DAG, uploads, checkpoint, downloads, chat, regression | PASS | `playwright_telemetry.json` (`99.73%` bytes) |
| `GET /api/health` | Runtime health, active mode & tool count | Updates `#health-text` without exposing API keys | PASS | `J1_initial_load`, `test_security.py` |
| `GET /api/providers/health` | Multi-provider quota & health telemetry (`?recheck=true\|false`) | Updates `#provider-health-tbody` & mode/cache summary with zero exposed keys | PASS | `test_workbench_target6.py`, `test_provider_manager_and_limitations.py` |
| `GET /api/demos` | Corpus preset list (`hr_policy`, `ship_spares`, `unseen_review`) | Populates `#preset-select` and pre-fills `#brief-input` | PASS | `desktop_1440_console.png` |
| `POST /api/uploads` | Multi-format upload + ext/size/filename guard | Saves `.pdf/.csv/.txt/.md`, rejects `.exe`/empty/`>10MB` with 400 | PASS | `J5_multi_format_upload`, `J6_invalid_oversized_upload` |
| `GET /api/runs` & `GET /api/runs/{run_id}` | Project run switcher & full state loader | Loads persisted demos & user runs, switches projects cleanly | PASS | `J25` reload check |
| `POST /api/runs/start` & `GET /api/runs/{run_id}/status` | Asynchronous 9-stage build execution & polling | Polls stages every 800ms, triggers checkpoint drawer or final reload | PASS | `J7_to_J11_intake_checkpoint_pipeline` |
| `POST /api/runs/{run_id}/checkpoint` | Intake Q&A + requirements edit/approve/abort | Updates `requirements_approved.json` and resumes/aborts pipeline | PASS | `J7_to_J11`, `J9_checkpoint_abort` |
| `GET /api/runs/{run_id}/download/{artifact_name}` | Whitelisted artifact downloader (`5` artifacts) | Triggers real browser download with non-empty JSON/Markdown | PASS | `J22_artifact_downloads` |
| `POST /api/chat` | Generic runtime `AgentRunner` endpoint | Executes retrieved grounding, attached tools, citations & refusals | PASS | `J23_J24_chat_tools_citations_refusal` |
| `POST /api/regress` | SHA-256 corpus diff & stale/broken detector | Runs `RegressionRunner` against `hr_policy_modified` | PASS | `J20_regression` |
| `GET /api/baseline` | Factory vs. human baseline Markdown view | Renders Baseline Comparison card in Tab 4 | PASS | `dark_tab-report` |

---

## 2. Full Interactive Component Inventory

| Panel / Region | Control / Selector | Interactive Elements & Expected Behaviour | Actual Behaviour & Verification Status |
|---|---|---|---|
| **Global Header (`header[role="banner"]`)** | `#health-pill`, `#health-text` | Live status indicator for mode & tool count | Updates after `/api/health`; **PASS** |
| | `#active-run-select` | Switches active project run; updates all 5 panels | Dynamically updates all panels & persists on reload; **PASS** |
| | `#theme-toggle` | Switches Dark ↔ Light theme, updates `data-theme` & `aria-pressed` | Verified in Dark & Light modes (`0` axe violations); **PASS** |
| **Skip Link & Navigation** | `a.skip-link` | Keyboard skip directly to `main#main-content` | Present, focus-revealed & accessible; **PASS** |
| | `nav[role="tablist"]` (`#tab-console`, `#tab-grounding`, `#tab-evals`, `#tab-report`, `#tab-chat`) | Mouse click + WAI-ARIA `ArrowRight`, `ArrowLeft`, `Home`, `End` tab switching | Verified keyboard & click switching; **PASS** |
| **Tab 1: Factory Console** | `#provider-dashboard-card`, `#provider-health-tbody`, `#recheck-providers-btn`, `#provider-summary-badge` | Live multi-provider status table, RPM/TPM/RPD usage, measured vs. estimated badge & manual recheck | Populates `#provider-health-tbody` on boot and `#recheck-providers-btn` click without exposing secrets; **PASS** |
| | `#preset-select` | Selects corpus preset & updates `#brief-input` | Verified changing presets updates brief & clears upload notice; **PASS** |
| | `#custom-files`, `#upload-status` | Uploads multi-format `.pdf/.csv/.txt/.md`; shows visible errors for disallowed/empty files | Uploaded 5-file batch; rejected `.exe` & 0-byte visibly (`error-text`); **PASS** |
| | `#brief-input`, `#run-name-input`, `#max-iter-input`, `#max-tokens-input` | Brief & build budget inputs with HTML validation/labels | Tested unseen brief submission with XSS string & custom budgets; **PASS** |
| | `#tournament-check`, `#checkpoint-check` | Toggles prompt tournament & Human Checkpoint pause | Tested enabled/disabled combinations; **PASS** |
| | `#launch-btn`, `#refresh-runs-btn` | Disables button (`Building & Verifying...`) while active; refreshes run dropdown | Prevents duplicate submit & recovers after completion; **PASS** |
| | `#pipeline-dag .dag-node` (9 nodes) | Clickable stage cards (`intake`..`reporting`) jump to target tab | Clickable jump verified to `#tab-grounding`; **PASS** |
| | `#checkpoint-drawer` (`#ckpt-questions-list`, `#ckpt-scope`, `#ckpt-audience`, `#ckpt-must-answer`, `#ckpt-tone`, `#ckpt-refuse`, `#ckpt-approve-btn`, `#ckpt-edit-btn`, `#ckpt-abort-btn`) | Displays intake clarifying Q&A + editable structured requirements; supports Approve, Save Edits & Continue, and Abort | Tested Q&A answering, scope/audience/tone/must-answer/refuse editing, Approve, and Abort; **PASS** |
| **Tab 2: Groundability & Tools** | `#grounding-list`, `#tool-ledger-list`, `#agent-def-preview` | Displays supported/unsupported entries, Gatekeeper accepted/rejected ledger, scrollable focusable JSON (`tabindex="0"`) | Verified populated across demos & unseen runs; **PASS** |
| | `#dl-agent-btn`, `#dl-reqs-btn` | Downloads `agent_definition.json` (5,486 B) and `requirements.json` (7,665 B) | Verified via Playwright `expect_download()`; **PASS** |
| **Tab 3: Evals & Critic Loop** | `#dl-evals-btn`, `#dl-scorecard-btn` | Downloads `eval_dataset.json` (23,622 B) and `scorecard.json` (3,234 B) | Verified via Playwright `expect_download()`; **PASS** |
| | `#scorecard-chart-wrap svg`, `#metric-bars-wrap`, `#tournament-panel`, `#iterations-list` | SVG progression polyline, 5 metric bars, tournament comparison, unified diffs (`tabindex="0"`) | Rendered SVG & bars verified (`27` cases); **PASS** |
| | `#case-filter-select`, `#eval-cases-tbody`, `button:has-text('Inspect')` | Filters `All / Passed Only / Failed Only`; opens Case Autopsy drawer | Verified filters (`27` -> `27` passed / `0` failed on `ship_spares_demo`) & Inspect; **PASS** |
| | `#case-detail-drawer`, `#close-autopsy-btn` | Displays expected facts, agent answer, used tools, retrieved docs, checks; closes via button OR `Escape` returning focus | Verified open, axe scan, `Escape` close, reopen & button close; **PASS** |
| **Tab 4: Honest Report & Baseline** | `#dl-report-btn`, `#final-report-md`, `#baseline-comparison-view` | Downloads `final_report.md` (3,905 B); renders safe Markdown tables & headings | Verified headings/tables, zero `innerHTML`, real download; **PASS** |
| **Tab 5: Agent Chat & Regression** | `#chat-history`, `#chat-form`, `#chat-input`, `#chat-send-btn`, `#quick-prompts button` | Quick prompt fill, disables button while sending (`Sending...`), renders answers, tools, citation chips, refusal reasons | Tested tool+citation answer, out-of-scope refusal, XSS payload, mobile `360x800` chat; **PASS** |
| | `#run-regress-btn`, `#regression-results` | Executes `POST /api/regress` SHA-256 diff & renders transition counts | Verified live API execution & results box; **PASS** |

