# ForgeAI — OceanAI & Hackathon Readiness Report

**Assessment Date:** 2026-11-28  
**Verification Basis:** Independent audit of codebase, regenerated artifacts across 3 runs, CLI validation, 147 pytest checks (unit/integration/security/Playwright E2E), and 92.40% combined statement+branch coverage.  
**Execution Caveat (Honest Reporting):** On this workstation (no live API key or running Ollama `:11434` daemon), all 3 end-to-end runs executed in `deterministic_offline_fallback` mode. Live OpenAI/Ollama HTTP adapters, retry logic, and live Tier-2 judge paths are verified via unit mocks (`test_core_modules.py`, `test_coverage_95.py`, `test_deep_coverage.py`).

---

## 1. OceanAI 9 Mandatory Requirements Matrix

| Req | Name | Status | Concrete Verified Evidence |
|-----|------|--------|--------------------------|
| **R1** | **Intake Interviewer** | `VERIFIED` | Caps at `IntakeInterviewer.MAX_QUESTIONS = 5` (matching official screenshot *"at most 5 clarifying questions"*). Produces structured `requirements.json` & `.md` capturing scope, audience, tone, must-answer, and must-refuse topics (`runs/hr_policy_demo`, `ship_spares_demo`, `unseen_review_demo`). |
| **R2** | **Groundability Guard** | `VERIFIED` | Cross-checks brief requirements against indexed corpus chunks (`guard.py`). Blocks unsupported topics *before* generation (`hr_policy_demo` moved PTO balance & local office weather to `must_refuse`; `unseen_review_demo` moved `mfa setup` to `must_refuse`). Boilerplate leakage (`P1-01`) and weak topic sentence selection (`P1-02`) fixed and verified. |
| **R3** | **Agent Generator** | `VERIFIED` | Emits declarative `agent_definition.json` & `.yaml` with system prompt, retrieval params, output contract, and least-privilege tools checked by `ToolGatekeeper` (`hr_policy_demo -> []`; `ship_spares_demo -> ['csv_lookup', 'calculator', 'current_date']`; `unseen_review_demo -> []`). Agent names (`P2-02`) fixed cleanly. |
| **R4** | **Evaluation Generator** | `VERIFIED` | Automatically builds and SHA-256 freezes (`eval_set.sha256`) corpus-grounded test sets (`24` cases HR, `27` cases Ship-Spares, `20` cases Unseen IT Helpdesk) spanning `answerable`, `multi_document`, `out_of_scope`, `ambiguous`, and `tool_required` / `missing_evidence`. Meta-prompts committed in `prompts/`. |
| **R5** | **Automated Judge** | `PARTIALLY VERIFIED` *(Live LLM mocked)* | Hybrid Tier-1 deterministic factual/grounding/citation/refusal/contract checks + debiased Markdown-stripped CoT Tier-2 design (`judge.py`). Tier-1 deterministic scoring is fully exercised end-to-end; live Tier-2 cross-family LLM scoring verified under mocked HTTP responses. |
| **R6** | **Critic-Optimizer Loop** | `VERIFIED` | Classifies failures (`retrieval_miss`, `prompt_defect`, `hallucination`, `wrong_refusal`), applies targeted diffs (`<= 3` iterations), tracks score before/after, and rolls back regressive patches (`hr_policy_demo: 0.9167 -> 1.0`; `ship_spares_demo: 0.8519 -> 0.963`; `unseen_review_demo: 0.9 -> 1.0`). |
| **R7** | **Honest Reporting** | `VERIFIED` | `final_report.md` & `.json` surface per-iteration scorecards, remaining failures (`ship_spares_demo: 96.3%`), judge independence caveat, small-N caveat, and offline mode disclosure (`PASS_WITH_LIMITATIONS` rather than misleading `100%` rubber-stamp). |
| **R8** | **Runnable Product** | `VERIFIED` | Generic runner (`forgeai/runtime/agent_runner.py`, CLI `chat`, FastAPI Workbench Chat Runner) loads any run's `agent_definition.json`/`.yaml`, enforces tool whitelist & `<untrusted_evidence>` bounds, and runs tools cleanly (`sample_chat.txt` in Demo B exercises `csv_lookup`). |
| **R9** | **Two Full Demonstrations** | `VERIFIED` | `runs/hr_policy_demo` (HR PDFs, 24 cases, 0 tools, `0.9167 -> 1.0`) and `runs/ship_spares_demo` (CSV + supplier PDFs, 27 cases, 3 tools, `0.8519 -> 0.963`) committed and validated via `python -m forgeai.cli validate` (`exit code 0`). |

---

## 2. Unseen-Brief Workflow & Stretch Goals

| Item | Status | Evidence |
|------|--------|----------|
| **Unseen-Brief Live Execution** | `VERIFIED` | `runs/unseen_review_demo` (IT Helpdesk brief + unseen onboarding docs, no HR/procurement hardcoding) passes end-to-end unattended (`20` cases, `mfa setup` flagged ungroundable, `0` tools attached, `0.9 -> 1.0`) and `forgeai.cli validate` exits `0`. Custom corpus upload also verified via Web API/E2E. |
| **S1 — Prompt Tournament** | `VERIFIED` | Compares 3 candidate archetypes (`Strict Extractive`, etc.) on the frozen eval set and records comparison in `final_report.md`. |
| **S2 — Budget Enforcement** | `VERIFIED` | `BudgetTracker` enforces token and latency ceilings with early-stop & ROI guard (`100%` coverage on `forgeai/core/budget.py`). |
| **S3 — Human Checkpoint** | `VERIFIED` | Supports interactive approve/edit/abort and unattended auto-proceed (`test_foundry_workbench_e2e_and_accessibility`, `test_checkpoint_interactive_approve_and_non_interactive_guard`). |
| **S4 — Factory vs Human Baseline** | `VERIFIED` | `hr_policy_demo` beats human baseline (`1.0` vs `0.9167`); rendered in UI tab 4 and verified in E2E. |
| **S5 — Regression Mode** | `VERIFIED` | SHA-256 corpus diff isolates `REGRESSED_BROKEN` vs `STALE_EVAL_CASE`; verified via `test_regression_runner_on_hr_demo` and Playwright UI regression check. |
| **S6 — Foundry Workbench Web UI** | `VERIFIED` | FastAPI + static Foundry Workbench (and `app/streamlit_app.py`) visually inspected via Playwright Chromium (`audit-artifacts/screenshots/*.png`), XSS-safe Markdown renderer verified, `147/147` tests & keyboard nav passing. *(Hosted cloud URL is `NOT APPLICABLE` in local evaluation workspace.)* |

---

## 3. Recommended Command Sequence for Live Reviewers
1. **Verify all tests & 92% branch coverage gate:** `python -m pytest tests/ --cov=forgeai --cov-branch --cov-report=term-missing --cov-fail-under=92 -v --tb=short`
2. **Validate all committed runs:** `python -m forgeai.cli validate --run-dir runs/hr_policy_demo` (and `ship_spares_demo`, `unseen_review_demo`)
3. **Run ForgeAI unattended on a new unseen folder:** `python -m forgeai.cli run --brief-file <brief.txt> --docs-dir <folder> --run-id <live_review> --unattended`
4. **Launch Foundry Workbench UI:** `python -m forgeai.cli serve --port 8000`

