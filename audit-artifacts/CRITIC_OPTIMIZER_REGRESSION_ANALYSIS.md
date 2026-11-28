# Critic-Optimizer Regression Analysis (`CRITIC_OPTIMIZER_REGRESSION_ANALYSIS.md`)

**Scope:** Why Iteration 1 degraded (`0.48 -> 0.24`), why `final_report.json` still surfaced `0.24` despite `rolled_back=True`, and how regression-aware rollback + targeted patching were repaired.

---

## 1. Why the Prior Run Reported `0.48 -> 0.24` (`run_75e95b74381d`)

Two bugs compounded to produce the misleading `0.24` final score:

1. **Cooldown Wipeout Between Iterations:** Iteration 0 left all 3 providers in temporary rate-limit/OTPM cooldown (`15s`–`42s`). Iteration 1 immediately began at `07:24:09.883` -> finished at `07:24:09.971` (`88 ms`!), making **0** `runtime_controller` calls and converting Cases `[01]`–`[06]` from PASS -> `answer=""` FAIL (`wrongful_refusal_rate = 1.0`).
2. **Incomplete Rollback Restoration in `forgeai/orchestrator.py`:** Although `CriticOptimizer.evaluate_regression_rollback()` properly flagged `rolled_back = True` (`"Overall score regressed (48.0% -> 24.0%)"`) and restored `current_definition = pre_patch_definition`, `orchestrator.py` left a `# Restore scorecard...` placeholder without restoring `scorecard` or `final_results`. Consequently `ReportGenerator.generate()` took `scorecards[-1]` (`0.24`) and failed-case lists from the rejected candidate rather than the deployed `0.48` definition.

---

## 2. Repairs Implemented in `critic_optimizer.py`, `orchestrator.py` & `final_report.py`

1. **Full State Restoration on Rollback:** `orchestrator.py` now tracks `accepted_scorecard` and `accepted_results`. Whenever `evaluate_regression_rollback()` returns `True`:
   - `scorecards` still retains the iteration's observed scorecard for historical transparency in `iteration_scorecards`.
   - `scorecard`, `final_results`, `results`, and `final_scorecard_override` are restored cleanly to `accepted_scorecard` / `accepted_results`, so `final_scorecard`, `overall_score`, `failed_cases`, and `per_case_results.csv` reflect the active deployed version (`verified in test_wrongful_refusal_cooldown_wait_and_rollback_repairs` where Iter 0 `0.6667` -> Iter 1 `0.3333` rolls back and `final_report.json` retains `0.6667`).
2. **Expanded Safety-First Rollback Gates (`CriticOptimizer.evaluate_regression_rollback`):** Candidate patches are now rejected if **any** of the following occur (even if another metric improves):
   - `overall_score` drops (`after.overall_score < before.overall_score`)
   - `hallucination_rate` increases by `> 2.0pp`
   - `correct_refusal_rate` drops by `> 5.0pp`
   - `grounding_rate` drops by `> 3.0pp` or `citation_validity` drops by `> 5.0pp`
   - `output_contract_validity` regresses below baseline
3. **Stronger Targeted `WRONG_REFUSAL` Patch (`CriticOptimizer.generate_patch`):** Expands `retrieval.top_k` (`+3`, max `12`), calibrates `evidence_policy` for evidence-first `ANSWERED`/`PARTIAL` responses, and adds explicit non-refusal boundaries for supported queries.

---

## 3. Before vs. After Live Optimizer Trajectory (`IT Helpdesk`, Frozen Eval Sets)

| Run | Iter 0 (`overall` / `fact_cov` / `wrong_ref`) | Targeted Patch Applied | Iter 1 (`overall` / `fact_cov` / `wrong_ref`) | Rollback Decision | Final Reported Score |
|---|---|---|---|---|---|
| **Before (`run_75e95b74381d`)** | `0.4800` / `0.3158` / `0.6842` | `wrong_refusal` (13 cases): weak suffix + threshold `-0.03` | `0.2400` / `0.0000` / `1.0000` | `rolled_back = True` (scorecard restore bug) | **`0.2400`** (broken) |
| **After (`run_df6f767a2b68`)** | **`0.8750`** (`21/24`) / `0.9211` / **`0.0000`** | `prompt_defect` (3 cases): `system_prompt.task_instructions` + `top_k: 5 -> 7` | **`0.9583`** (`23/24`) / `0.9737` / **`0.0000`** | **`accepted = True`** (`+8.3pp` improvement, `meets_thresholds = True`) | **`0.9583`** |
| **Multi-Metric Safety Rollback Test** | `0.6667` (`2/3`) | `wrong_refusal` patch | `0.3333` (`1/3`) | `rolled_back = True` (restored baseline) | **`0.6667`** (honest) |

