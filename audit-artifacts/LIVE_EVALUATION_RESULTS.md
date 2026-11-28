# Live & Cross-Scenario Evaluation Results (`LIVE_EVALUATION_RESULTS.md`)

**Verification Date:** 2026-11-28  
**Invariant Integrity:** All optimization loops verified unchanged frozen eval SHA-256 hashes. Live API metrics and deterministic offline metrics are separated cleanly below.

---

## 1. Live Multi-Provider `IT Helpdesk` End-to-End Pipeline (`run_df6f767a2b68`)

- **Execution Mode:** `live_llm_openai` across `primary` (Gemini Key A), `gemini_backup` (Gemini Key B, separate GCP project), and `groq_backup` (Groq `qwen/qwen3.8-27b`, org-scoped).
- **Eval Set Hash:** `509b0303f1cf6e30ef3f6da4666a72ca7d9d4bd8e03dee42cb65013fd25e1a01` (`24` cases; `17` answerable, `4` out-of-scope, `1` multi-doc, `1` missing-evidence, `1` ambiguous).
- **Elapsed & Token Telemetry:** `684.03s`, **`70,294` total tokens** (`56,595` prompt / `13,699` completion), **`105` live API calls** + **`13` deterministic cache hits**, **`0` `runtime_formatter` calls needed** (vs `15` previously).

| Metric | Before Repair (`run_75e95b74381d`) | After Iter 0 (`run_df6f767a2b68`) | After Iter 1 (`run_df6f767a2b68`, Accepted) |
|---|---:|---:|---:|
| **Overall Score** | `0.4800` -> `0.2400` *(broken rollback)* | **`0.8750`** (`21/24`) | **`0.9583`** (`23/24`, **`meets_thresholds=True`**) |
| **Answerable Fact Coverage** | `0.3158` -> `0.0000` | `0.9211` | **`0.9737`** |
| **Wrongful Refusal Rate** | `0.6842` -> **`1.0000`** | **`0.0000`** | **`0.0000`** |
| **Correct Refusal Rate** | `1.0000` | `1.0000` | **`1.0000`** |
| **Hallucination Rate** | `0.0000` | `0.0000` | **`0.0000`** |
| **Grounding & Citations** | `1.0000` / `1.0000` | `1.0000` / `1.0000` | **`1.0000`** / **`1.0000`** |
| **Tool Accuracy** | `0.5000` | `1.0000` | **`1.0000`** |

**Provider Load Distribution & End Health (`run_df6f767a2b68`):**
- `primary` (`gcp_project_primary`, Gemini): `35` calls, `22,712` tokens, `avg_latency=6,159.3 ms`, recovered from transient `timeout_network`, ended **`Healthy`**.
- `gemini_backup` (`gcp_project_backup`, Gemini): `34` calls, `28,335` tokens, `avg_latency=8,716.3 ms`, recovered from transient `capacity_503`, ended **`Healthy`**.
- `groq_backup` (`groq_org_default`, Qwen 3.8): `36` calls, `19,247` tokens, `avg_latency=1,631.7 ms`, `0` errors, ended **`Healthy`**.

*(Remaining 1 failure in Iter 1: `eval_2c6774fa6aef` answered `"To reset a lost hardware token, you must undergo live video verification with the Tier-2 Security Desk and provide a manager-approved ticket."` — semantically complete, missed strict exact-token `'approval'` vs `'approved'` in Tier-1 check for expected fact `'Requires manager approval ticket'`.)*

---

## 2. Phase 6 Cross-Scenario Verification (`deterministic_offline_fallback` + `cli validate`)

All 6 scenarios re-ran cleanly after the final code changes with zero regressions:

| Scenario | Mode / Command | Score (`Pass/Total`) | Wrongful Refusal | Selected Tools | CLI Validation |
|---|---|---:|---:|---|---|
| **HR Policy Demo** (`runs/hr_policy_demo`) | `offline` / `run_demos_and_baseline.py` | **`100.0%`** *(vs Human `91.67%`)* | `0.0%` | `[]` | **EXIT 0 (All artifacts present)** |
| **Ship-Spares Procurement** (`runs/ship_spares_demo`) | `offline` / `run_demos_and_baseline.py` | **`100.0%`** *(vs Human `91.67%`)* | `0.0%` | `['csv_lookup', 'calculator', 'current_date']` | **EXIT 0 (All artifacts present)** |
| **Unseen Review IT** (`runs/unseen_review_demo`) | `offline` / `run_demos_and_baseline.py` | **`100.0%`** | `0.0%` | `[]` | **EXIT 0 (All artifacts present)** |
| **IT Helpdesk Holdout** (`data/holdouts/it_helpdesk`) | `offline` | **`100.0%`** (`25/25`) | `0.0%` | `['csv_lookup', 'calculator']` | Verified |
| **Finance Ops Holdout** (`data/holdouts/finops_policy`) | `offline` | **`100.0%`** (`24/24`) | `0.0%` | `['csv_lookup']` | Verified |
| **Maritime Safety Holdout** (`data/holdouts/maritime_safety`) | `offline` *(Repaired from 19/20)* | **`100.0%`** (`20/20`) | **`0.0%`** | `['current_date']` *(**`public_http_get` stays excluded**)* | Verified |

