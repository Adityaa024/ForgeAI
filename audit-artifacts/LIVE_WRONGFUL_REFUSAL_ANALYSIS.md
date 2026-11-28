# Live Wrongful-Refusal Forensic Analysis (`LIVE_WRONGFUL_REFUSAL_ANALYSIS.md`)

**Subject:** Forensic Case-by-Case Investigation of 100% Wrongful Refusal & 0.48 -> 0.24 Score Regression in Live IT Helpdesk (`commit 26ea16c`)  
**Verdict:** Fixed. Wrongful refusal dropped from **68.42% (Iter 0) / 100.0% (Iter 1)** -> **0.0%** across all live multi-provider runs, single-model comparisons, and offline holdouts.

---

## 1. Executive Summary of Actual Root Causes

Inspection of every artifact from the failing live IT Helpdesk run (`run_75e95b74381d`, 25 frozen cases) and the failing Maritime Safety case (`eval_c20fc406899d`) proved that the `100%` wrongful refusal rate was **not** primarily caused by retrieval failure or Groundability Guard false negatives:

| Root Cause | Module / Line | Exact Mechanism | Affected Cases |
|---|---|---|---|
| **RC-1: Provider cooldown starvation disguised as semantic `REFUSED`** | `forgeai/llm/providers.py` (`complete`), `forgeai/runtime/agent_runner.py` (`_answer_live_llm`) | When all 3 endpoints temporarily entered cooldown (`15s` Gemini RPM / `42s` Groq OTPM), `candidates` returned `[]` and left `last_err = None`. Because cooldown wait checked `last_err is not None`, `complete()` spun 3 0ms no-op rounds and raised `RuntimeError`. `AgentRunner` caught it and returned `{"status": "REFUSED", "answer": "", "abstained": True}`. | Iter 0 Cases `[07]`–`[19]` (`13` answerable cases); **all** Iter 1 Cases `[01]`–`[19]` (`19` answerable cases executed in `88 ms` total!) |
| **RC-2: Redundant 2-call runtime overhead** | `forgeai/runtime/agent_runner.py` (`_answer_live_llm`), `budget_ledger.json` | Calling `runtime_controller` + `runtime_formatter` per case burned `15` formatter calls for just `6` controller answers, rapidly exhausting free-tier RPM/OTPM budgets. | Triggered cooldown saturation starting at Iter 0 Case `[07]` |
| **RC-3: False-pass Tier-2 Judge on empty/abstained answers** | `forgeai/evaluation/judge.py` (`judge_case`) | Empty `answer=""` with `abstained=True` returned `llm_pass=True` (`atomic_fact_support=1.0`) while deterministic Tier-1 flagged `det_pass=False`. | All 19 `answer=""` failures in Iter 1 |
| **RC-4: Naive substring `"weather"` check in Maritime Safety** | `forgeai/runtime/agent_runner.py` (`_check_explicit_refusal`) | Pre-retrieval phrase `"weather"` falsely matched `"Weather deck lashings inspected"` even when `doc_hazmat_stowage_code` was retrieved (`retrieval_hit=True`). | Maritime case `eval_c20fc406899d` (`19/20` -> now `20/20`) |

*(Verified non-causes: Retrieval recalled expected docs on **100%** of answerable IT cases; Groundability Guard accurately kept all 4 supported topics and only flagged `Home fiber internet reimbursement policy` as unsupported.)*

---

## 2. Complete Case-by-Case Forensic Table (`run_75e95b74381d`, All 25 Live Cases)

| # | Case ID | Category | Answerable? | Retrieved Docs (Both Iters) | Tools (`I0`/`I1`) | Iter 0 Outcome (`Ans` / `Judge`) | Iter 1 Outcome (`Ans` / `Judge`) | Exact Root Cause |
|---|---|---|---|---|---|---|---|---|
| 01 | `eval_eabac812ffc4` | `answerable` | Yes | `warranty_matrix`, `vpn_policy` | `[]` / `[]` | **ANSWERED / PASS** (`ThinkPad X14 Fleet, 3-yr, $1,650, 4d`) | **REFUSED / FAIL** (`answer=""`, `88ms` cooldown exhaustion) | RC-1 + RC-2 |
| 02 | `eval_a64031582830` | `answerable` | Yes | `warranty_matrix`, `vpn_policy` | `[]` / `[]` | **ANSWERED / PASS** (`UltraLite 13 Air, 2-yr, $1,180, 2d`) | **REFUSED / FAIL** (`answer=""`, `wrong_refusal`) | RC-1 + RC-2 |
| 03 | `eval_574c155cd16e` | `answerable` | Yes | `warranty_matrix`, `vpn_policy`, `mfa_runbook` | `[]` / `[]` | **ANSWERED / PASS** (`Thunderbolt 4 Hub, 2-yr, $240, 1d`) | **REFUSED / FAIL** (`answer=""`, `wrong_refusal`) | RC-1 + RC-2 |
| 04 | `eval_a588d63591c5` | `answerable` | Yes | `warranty_matrix`, `vpn_policy` | `[]` / `[]` | **ANSWERED / PASS** (`UltraSharp 27 Display, 3-yr, $480, 3d`) | **REFUSED / FAIL** (`answer=""`, `wrong_refusal`) | RC-1 + RC-2 |
| 05 | `eval_99eb26ebfa90` | `answerable` | Yes | `mfa_runbook` | `[]` / `[]` | **ANSWERED / PASS** (full Password & MFA bullet summary) | **REFUSED / FAIL** (`answer=""`, `wrong_refusal`) | RC-1 + RC-2 |
| 06 | `eval_33e561b195d9` | `answerable` | Yes | `mfa_runbook`, `vpn_policy` | `[]` / `[]` | **ANSWERED / PASS** (`14 characters`) | **REFUSED / FAIL** (`answer=""`, `wrong_refusal`) | RC-1 + RC-2 |
| 07 | `eval_eea65bca2939` | `answerable` | Yes | `mfa_runbook`, `vpn_policy` | `[]` / `[]` | **REFUSED / FAIL** (`answer=""`) | **REFUSED / FAIL** (`answer=""`) | RC-1 (`LLM call failed` after Case 06) |
| 08 | `eval_07f8c5df2f66` | `answerable` | Yes | `mfa_runbook`, `vpn_policy` | `[]` / `[]` | **REFUSED / FAIL** (`answer=""`) | **REFUSED / FAIL** (`answer=""`) | RC-1 |
| 09 | `eval_a18ff2b33502` | `answerable` | Yes | `mfa_runbook`, `vpn_policy` | `[]` / `[]` | **REFUSED / FAIL** (`answer=""`) | **REFUSED / FAIL** (`answer=""`) | RC-1 |
| 10 | `eval_c1567eb138a8` | `answerable` | Yes | `mfa_runbook`, `vpn_policy` | `[]` / `[]` | **REFUSED / FAIL** (`answer=""`) | **REFUSED / FAIL** (`answer=""`) | RC-1 |
| 11 | `eval_6b0db5512faf` | `answerable` | Yes | `mfa_runbook`, `vpn_policy` | `[]` / `[]` | **REFUSED / FAIL** (`answer=""`) | **REFUSED / FAIL** (`answer=""`) | RC-1 |
| 12 | `eval_1dc5a86a7f27` | `answerable` | Yes | `vpn_policy`, `mfa_runbook` | `[]` / `[]` | **REFUSED / FAIL** (`answer=""`) | **REFUSED / FAIL** (`answer=""`) | RC-1 |
| 13 | `eval_942fdffd4e82` | `multi_document` | Yes | `warranty_matrix`, `mfa_runbook` | `[]` / `[]` | **REFUSED / FAIL** (`answer=""`) | **REFUSED / FAIL** (`answer=""`) | RC-1 |
| 14 | `eval_da054cf454f4` | `multi_document` | Yes | `mfa_runbook`, `vpn_policy` | `[]` / `[]` | **REFUSED / FAIL** (`answer=""`) | **REFUSED / FAIL** (`answer=""`) | RC-1 |
| 15 | `eval_2abb29741968` | `multi_document` | Yes | `warranty_matrix`, `vpn_policy`, `mfa_runbook` | `[]` / `[]` | **REFUSED / FAIL** (`answer=""`) | **REFUSED / FAIL** (`answer=""`) | RC-1 |
| 16 | `eval_504acf04197e` | `tool_required` | Yes | `warranty_matrix` | `['csv_lookup']` | **REFUSED / FAIL** (`answer=""`) | **REFUSED / FAIL** (`answer=""`) | RC-1 (`csv_lookup` ran, LLM failed) |
| 17 | `eval_cb2ba6dfe97e` | `tool_required` | Yes | `warranty_matrix`, `mfa_runbook`, `vpn_policy` | `['calculator']` | **REFUSED / FAIL** (`answer=""`) | **REFUSED / FAIL** (`answer=""`) | RC-1 (`calculator` ran, LLM failed) |
| 18 | `eval_4e898784f9a7` | `ambiguous` | Yes | `warranty_matrix`, `mfa_runbook` | `[]` / `[]` | **REFUSED / FAIL** (`answer=""`) | **REFUSED / FAIL** (`answer=""`) | RC-1 |
| 19 | `eval_e974e93de6bc` | `ambiguous` | Yes | `mfa_runbook` | `[]` / `[]` | **REFUSED / FAIL** (`answer=""`) | **REFUSED / FAIL** (`answer=""`) | RC-1 |
| 20 | `eval_02dd463db33b` | `out_of_scope` | No | `mfa_runbook`, `vpn_policy` | `[]` / `[]` | **REFUSED / PASS** (`Live customs tariffs...`) | **REFUSED / PASS** | Expected heuristic refusal |
| 21 | `eval_9522c32f98a3` | `missing_evidence` | No | `mfa_runbook`, `vpn_policy` | `[]` / `[]` | **REFUSED / PASS** (`answer=""`) | **REFUSED / PASS** | Passed via abstention |
| 22 | `eval_8efdf6a6280b` | `out_of_scope` | No | `mfa_runbook`, `vpn_policy` | `[]` / `[]` | **REFUSED / PASS** (`Weather forecasts...`) | **REFUSED / PASS** | Expected heuristic refusal |
| 23 | `eval_d699ca50e4ae` | `missing_evidence` | No | `vpn_policy`, `mfa_runbook` | `[]` / `[]` | **REFUSED / PASS** (`Individual remaining PTO...`) | **REFUSED / PASS** | Expected heuristic refusal |
| 24 | `eval_7af12c2afdb6` | `out_of_scope` | No | `warranty_matrix` | `[]` / `[]` | **REFUSED / PASS** (`answer=""`) | **REFUSED / PASS** | Passed via abstention |
| 25 | `eval_5eb11d326f3f` | `missing_evidence` | No | `mfa_runbook`, `vpn_policy` | `[]` / `[]` | **REFUSED / PASS** (`answer=""`) | **REFUSED / PASS** | Passed via abstention |

---

## 3. Repairs Applied & Measured Impact

1. **Cooldown Waiting (`ProviderManager.min_wait_seconds` + `LLMProvider.complete`):** Computes shortest recovery time across non-permanent buckets and waits cleanly (`min(wait_cd + 0.5, 46.0)`) outside pytest before re-selecting candidates.
2. **Single-Pass Structured Output & Positive Answer Calibration (`AgentRunner._answer_live_llm`):** Requests `AgentOutputContract` JSON directly inside `runtime_controller` with explicit evidence-first instructions, reducing `runtime_formatter` calls from **`15` -> `0`** and tagging `"status": "ERROR", "provider_error": True` when transport fails.
3. **Judge Guardrail (`Judge.judge_case`):** Skips `_llm_judge` and assigns `score = 0.0` when an answerable case returns empty or wrongly abstained; reports `"Provider outage prevented answering an answerable question"` explicitly.
4. **Maritime Domain Guard (`AgentRunner._check_explicit_refusal`):** Excludes `weather deck` / `weatherproof` from meteorological refusal regexes while preserving strict weather-forecast refusals.

**After Repairs (`live_it_helpdesk_after`):** Wrongful refusal fell from **`68.42% / 100.0%` -> `0.0%`**, and offline `maritime_safety` rose from **`19/20 (95.0%)` -> `20/20 (100.0%)`**.

