# Model Behaviour Comparison on Identical Frozen Eval Set (`MODEL_BEHAVIOUR_COMPARISON.md`)

**Benchmark:** `data/holdouts/it_helpdesk` corpus  
**Evaluation Set:** Identical frozen 25-case set (`frozen_eval_hash = 435e0f8c238606caf9a473c0f5c220d22534c97723d17909267e1be196d27e7e`, Tier-1 deterministic judge for zero cross-judge variance)  
**Rule Check:** Live API credentials vs. deterministic offline fallback are labeled strictly separately.

---

## 1. Quantitative Comparison Across All Credentials & Models (25 Identical Frozen Cases)

| Credential / Execution Mode | Model | Mode | Score (`Pass/Total`) | Fact Coverage | Wrongful Refusal | Correct Refusal | Hallucination | Citation Validity | Tool Accuracy | Provider Errors | Tokens Used | Elapsed (Avg Latency) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **`gemini_primary`** (`gcp_project_primary`) | `gemini-3.1-flash-lite-preview` | **Live API** | **`0.9200`** (`23/25`) | `0.9211` | **`0.0000`** | `1.0000` | **`0.0000`** | `1.0000` | `1.0000` | **`0`** | `21,287` (`18,439` in / `2,848` out) | `300.12s` (`8,894.8 ms`) |
| **`gemini_backup`** (`gcp_project_backup`) | `gemini-3.1-flash-lite-preview` | **Live API** | **`0.9200`** (`23/25`) | `0.9211` | **`0.0000`** | `1.0000` | **`0.0000`** | `1.0000` | `1.0000` | **`0`** | `21,287` (`18,439` in / `2,848` out) | `167.24s` (`6,860.4 ms`) |
| **`groq_backup`** (`groq_org_default`) | `qwen/qwen3.8-27b` | **Live API** | **`0.8400`** (`21/25`) | `0.8421` | **`0.0000`** | `1.0000` | **`0.0000`** | `1.0000` | `1.0000` | **`0`** | `20,818` (`17,858` in / `2,960` out) | **`127.20s` (`1,729.2 ms`)** |
| **`deterministic_offline_fallback`** | Extractive synthesizer | **Deterministic Offline** | `1.0000` (`25/25`) | `1.0000` | `0.0000` | `1.0000` | `0.0000` | `1.0000` | `1.0000` | `0` | `0` | `0.09s` (`n/a`) |

---

## 2. Case-by-Case Behavioural Differences (Observed Only in Live Outputs)

1. **Both Gemini Projects (`gemini_primary` & `gemini_backup` — `23/25`):**
   - Survived real transient `503 UNAVAILABLE` and socket timeouts with `0` unrecovered errors and identical deterministic accuracy (`92.00%`).
   - Failed only **2** cases (`eval_2abb29741968` & `eval_cb2ba6dfe97e`), both tagged `PROMPT_DEFECT`:
     - On `eval_2abb29741968` (multi-document VPN + `MON-U27` display), the response answered VPN thoroughly and started `"F..."` or truncated/omitted the `MON-U27` second half.
     - On `eval_cb2ba6dfe97e` (`10 units LAP-AIR13 with 5% discount`), the model answered `"$11,210.00"` (passing `tool_contract`!), while Tier-1 lexical token match expected exact string `'11210.0'` vs `'11210.00'`.
2. **Groq (`groq_backup` / `qwen/qwen3.8-27b` — `21/25`):**
   - **4x faster token generation** (`1,729.2 ms` avg latency vs `6,860–8,895 ms` on Gemini), surviving live `429 OTPM` limits cleanly with `0` final errors (`20,818` tokens).
   - Omitted secondary CSV fields on concise answers (`eval_942fdffd4e82`, `eval_4e898784f9a7`: returned `model_name` `"ThinkPad X14 Fleet"` / `"UltraLite 13 Air"` concisely instead of repeating full CSV `warranty_years`/`lead_time_days` expected facts), plus the same two cases (`eval_2abb29741968`, `eval_cb2ba6dfe97e`).
3. **Pooled Multi-Provider Run (`primary` + `gemini_backup` + `groq_backup` + Critic-Optimizer):**
   - Combining all three endpoints distributed `105` calls cleanly (`35` / `34` / `36` calls) + `13` cache hits, enabling `live_it_helpdesk_after` to reach **`95.83% (23/24)`** in Iteration 1 with `0.0%` wrongful refusal and `0.0%` hallucination.

