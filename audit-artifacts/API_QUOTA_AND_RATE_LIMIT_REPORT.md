# API Quota and Rate Limit Report (`API_QUOTA_AND_RATE_LIMIT_REPORT.md`)

**Objective:** Empirically measure true provider quotas, HTTP headers, shared vs. isolated project limits, and real runtime failure/recovery behavior across all three active credentials.

---

## 1. Empirical Quota Matrix (Observed Live Probe & Headers)

| Credential Alias | Provider | Scope ID | Model | Observed Real Quotas / Headers | Measured vs. Estimated Basis |
|---|---|---|---|---|---|
| `primary` (Gemini Key A) | Google Gemini (OpenAI-compat) | `gcp_project_primary` | `gemini-3.1-flash-lite-preview` | `15` RPM Free Tier (`GenerateRequestsPerMinutePerProjectPerModel-FreeTier`); empirical concurrent burst yielded `7 OK / 10 ERR` on `429` (`task-1617`); transient `503 UNAVAILABLE` spikes observed under load (`task-1842`) | **RPM cap measured** via 429 error payload; TPM (`250,000`) & RPD (`500`) tracked internally as estimated when headers omitted |
| `gemini_backup` (Gemini Key B) | Google Gemini (OpenAI-compat) | `gcp_project_backup` | `gemini-3.1-flash-lite-preview` | Immediate request **after** saturating Key A returned `HTTP 200 OK` (`task-1617`), proving separate GCP project quota isolation (`15` RPM independent bucket) | **Project independence empirically confirmed**; `17` live requests served with `9,704` tokens (`task-1842`) |
| `groq_backup` (Groq Key A) | Groq Cloud | `groq_org_default` | `qwen/qwen3.8-27b` | HTTP response headers observed (`task-1610`): `x-ratelimit-limit-requests=1000`, `x-ratelimit-limit-tokens=8000`, `x-ratelimit-remaining-requests=999`, `x-ratelimit-remaining-tokens=7919–7978`; `429` OTPM cap of `1,000` output tokens/min measured in `task-1842` (`Limit 1000, Used 793, Requested 900, retry 41.58s`) | **RPD/TPM limits & remaining counts header-measured** on raw probes/errors; token ledger estimates remaining between standard SDK calls (`quota_source` toggles transparently) |

---

## 2. Same-Project vs. Separate-Project Behavior

- **Same GCP Project Scenario (verified in `tests/unit/test_provider_manager_and_limitations.py`):** When two Gemini API keys share the same `project_alias` and model, `ProviderManager._get_or_create_bucket(provider, project_alias, model)` maps both keys to **one shared `QuotaBucket`**. Saturating RPM or catching `429 RPM` on Key A marks the shared project bucket exhausted for Key B as well, immediately routing traffic to another GCP project or Groq instead of wasting failing calls.
- **Separate GCP Project Scenario (verified both empirically in `task-1617` and live pipeline `task-1842`):** Key A (`gcp_project_primary`) and Key B (`gcp_project_backup`) maintain **independent `QuotaBucket` counters**. Saturating `primary` cleanly fails over to `gemini_backup` (`2.8–3.1s` avg latency) before tapping Groq `qwen/qwen3.8-27b` (`1,000` OTPM ceiling).
- **Groq Organization Scenario:** All Groq keys under the same `GROQ_ORG_ID` map to one org-scoped `QuotaBucket`, respecting `x-ratelimit-*` headers whenever provided and pre-clamping output tokens (`<= 900`) to prevent OTPM starvation.

---

## 3. Observed Error Taxonomy in Live Execution

During live holdout execution (`task-1826` and `task-1842`), the following real API responses were captured and classified by `classify_provider_error()`:

| Observed Live Error | Initial Issue Found & Fixed | Final Category & Handling |
|---|---|---|
| Gemini `429 RESOURCE_EXHAUSTED` with `GenerateRequestsPerMinutePerProjectPerModel-FreeTier` + `"plan and billing details"` link + `retryDelay: '33s'` | Initial boolean precedence caused `"billing" in low and "exceeded" in low` to tag it `rate_limit_spend` | Fixed priority in `forgeai/llm/manager.py` -> **`rate_limit_rpm`**, parsed `retry_delay_s = 33.6s`, moved bucket into temporary RPM cooldown (`Limited`) |
| Groq `429 rate_limit_exceeded` on `output tokens per minute (OTPM)` (`Limit 1000, Used 793`) + `"console.groq.com/settings/billing"` URL | Same `"billing"` URL triggered `rate_limit_spend` | Fixed priority -> **`rate_limit_tpm`**, parsed `retry_delay_s = 42.0s`, marked `groq_backup` `Limited` while healthy Gemini keys finished the run |
| Gemini `503 UNAVAILABLE` (`This model is currently experiencing high demand`) | Transient capacity spikes | Classified as **`capacity_503`** (`2.0s` cooldown, 3-strike circuit breaker) |
| Client socket timeout (`Request timed out`) | Network stall | Classified as **`timeout_network`**, cleanly retried on healthy backup endpoint |

