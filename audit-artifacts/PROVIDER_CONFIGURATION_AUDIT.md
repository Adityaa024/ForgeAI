# Provider Configuration Audit (`PROVIDER_CONFIGURATION_AUDIT.md`)

**Project:** ForgeAI — The Agent That Builds Agents  
**Scope:** Part 1 Configuration Audit of Gemini Key A, Updated Gemini Key B (`GEMINI_BACKUP_KEY`), and Groq Key A across `.env`, `forgeai/config.py`, `forgeai/llm/providers.py`, and `forgeai/llm/manager.py`.  
**Security Policy:** Complete API credentials are never printed, logged, committed, or returned over HTTP.

---

## 1. Ten-Point Credential & Runtime Routing Audit (Observed State & Fixes Applied)

| # | Audit Question | Findings & Empirical Evidence | Remediation / Current State |
|---|---|---|---|
| 1 | **Are both Gemini keys actively loaded?** | **Yes.** `ForgeAIConfig.from_env()` in `forgeai/config.py` loads `FORGEAI_LLM_API_KEY` (`primary`) and `GEMINI_BACKUP_KEY` (`gemini_backup`) when present and non-placeholder. | Active pool exposes `primary`, `gemini_backup`, and `groq_backup`. |
| 2 | **Are backup keys commented out?** | **No.** Both `GEMINI_BACKUP_KEY` and `GROQ_API_KEY` are uncommented in `.env` and loaded into `LLMConfig.fallback_endpoints`. `.env` remains gitignored. | Safe `.env.example` documents `GEMINI_PRIMARY_PROJECT`, `GEMINI_BACKUP_PROJECT`, and `GROQ_ORG_ID` without real secrets. |
| 3 | **Are both Gemini keys from the same Google Cloud project?** | **No — empirically verified SEPARATE Google Cloud projects.** Concurrent stress-probing `Key A` (`primary`) to `429 RPM` (`7 OK / 10 ERR`) did **not** block an immediate subsequent request on updated `Key B` (`gemini_backup`), which returned `HTTP 200 OK` (`task-1617`). | `GEMINI_PRIMARY_PROJECT=gcp_project_primary` and `GEMINI_BACKUP_PROJECT=gcp_project_backup` configure isolated per-project `QuotaBucket` accounting in `ProviderManager`, while still sharing buckets automatically whenever aliases share the same project ID. |
| 4 | **Which Gemini key is used for agent generation?** | Previously `primary` absorbed 100% of calls serially until failing over (`_active_ep_idx` ratchet). | Now `ProviderManager.select_candidates()` ranks healthy credentials by `(status, load_ratio / weight, idx)` so agent generation distributes naturally across `primary` (`weight=2`) and `gemini_backup` (`weight=2`) across separate project buckets. |
| 5 | **Which Gemini key is used for judging?** | Previously judging used `FORGEAI_JUDGE_MODEL` on the single active endpoint. | Judging uses `judge_model` (`gemini-3.1-flash-lite-preview` on Gemini; `qwen/qwen3.8-27b` on Groq when falling back) distributed across healthy endpoints. |
| 6 | **Is Groq used only as fallback or also for primary tasks?** | **Controlled weighted backup (`weight=1`, behind Gemini `weight=2`).** On free-tier Groq, `qwen/qwen3.8-27b` enforces `1,000` OTPM, so heavy primary prompts remain Gemini-first while Groq absorbs overflows smoothly. | Output tokens are automatically clamped to `min(requested, 900)` on Groq Qwen (`ProviderManager.max_output_tokens_for`) to avoid immediate OTPM bursts. |
| 7 | **Does the application distribute requests across available credentials?** | **Before:** Serial failover only after failures. **After:** Active weighted project/org-aware scheduling (`select_candidates`), distributing `19` requests (`11,319` tokens) to `primary`, `17` requests (`9,704` tokens) to `gemini_backup`, and `6` requests (`4,091` tokens) to `groq_backup` during a single live `it_helpdesk` run (`task-1842`). | Verified empirically in `run_manifest.json` telemetry. |
| 8 | **Are provider limits monitored independently?** | **Before:** No independent RPM/TPM/RPD counters or cooldown state existed. **After:** `QuotaBucket` tracks RPM/TPM/RPD per `(provider, scope_alias, model)`, plus endpoint status (`Healthy`, `Limited`, `Cooldown`, `Unavailable`), latency EWMA, and `GET /api/providers/health`. | Surfaced live in Foundry Workbench Tab 1 (`#provider-dashboard-card`). |
| 9 | **Are retries causing duplicate requests?** | **Before:** Blind fixed retry loops retried non-retryable `401`/`400` errors and re-hit rate-limited endpoints without cache deduplication. **After:** `401/403` and all-auth-failed pools break immediately without retrying; deterministic `temperature == 0.0` LRU cache deduplicates identical stage calls; `QuotaBucket` skips exhausted buckets before network I/O. | Live `it_helpdesk` run recorded `4` cache hits saving redundant live API calls. |
| 10 | **Which actual provider errors caused failed runs?** | Empirical probes and live factory execution identified: (a) Gemini `503 UNAVAILABLE` (`high demand`), (b) Gemini `429 GenerateRequestsPerMinutePerProjectPerModel-FreeTier` (`15 RPM`, `retryDelay ~33s`), (c) Groq `429 rate_limit_exceeded` on `output tokens per minute (OTPM)` (`Limit 1000`), and (d) client socket timeouts. *(Fixed an initial `classify_provider_error` precedence bug where Gemini/Groq billing help URLs in 429 payloads misclassified RPM/OTPM into `rate_limit_spend`.)* | Now explicitly classified into `rate_limit_rpm`, `rate_limit_tpm`, `rate_limit_rpd`, `rate_limit_spend`, `capacity_503`, `timeout_network`, `auth_401_403`, and `bad_request_400_422`. |

---

## 2. Configuration Inventory (`forgeai/config.py`)

| Config Field / Env Var | Role | Default / Value | Scope Isolation |
|---|---|---|---|
| `FORGEAI_LLM_API_KEY` | Gemini Key A (`primary`) | Set in `.env` (secret redacted) | `GEMINI_PRIMARY_PROJECT=gcp_project_primary` |
| `GEMINI_BACKUP_KEY` | Gemini Key B (`gemini_backup`) | Set in `.env` (secret redacted) | `GEMINI_BACKUP_PROJECT=gcp_project_backup` |
| `GROQ_API_KEY` | Groq Key A (`groq_backup`) | Set in `.env` (secret redacted) | `GROQ_ORG_ID=groq_org_default` |
| `FORGEAI_LLM_MODEL` / `FORGEAI_JUDGE_MODEL` | Primary & Judge models | `gemini-3.1-flash-lite-preview` | Gemini endpoints |
| `GROQ_MODEL` / `GROQ_JUDGE_MODEL` | Groq fallback & judge model | `qwen/qwen3.8-27b` | Groq org bucket (`8,000` TPM / `1,000` OTPM) |
| `FORGEAI_LLM_PROVIDER` | Mode pin (`auto` vs `offline`) | `auto` (`offline` disables all network calls) | Never silently substitutes offline in live mode |

