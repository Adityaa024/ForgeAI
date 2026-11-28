# Provider Routing Architecture (`PROVIDER_ROUTING_ARCHITECTURE.md`)

**Core Modules:** `forgeai/llm/manager.py` (`528` lines), `forgeai/llm/providers.py`, `forgeai/config.py`, `forgeai/core/budget.py`, `forgeai/orchestrator.py`.

---

## 1. Architecture Overview

```mermaid
flowchart TD
    Caller["LLMProvider.complete(stage, temp, max_tokens)"] --> Cache{"temp == 0.0 and LRU Cache Hit?"}
    Cache -- Yes --> ReturnCache["Return Cached Response (0 API calls)"]
    Cache -- No --> Compress["compress_prompt(user_prompt, max_chars=9000)"]
    Compress --> Sem["Acquire Adaptive Concurrency Semaphore"]
    Sem --> Select["ProviderManager.select_candidates()\nFilter Unavailable/Circuit/Cooldown & Check QuotaBucket"]
    Select --> Rank["Sort by (Healthy first, load_ratio / weight, idx)"]
    Rank --> Clamp["max_output_tokens_for(ep, model)\nGroq Qwen <= 900 OTPM Guard"]
    Clamp --> Call["OpenAI-Compat Call + Measure Latency"]
    Call -- HTTP 200 --> RecordOK["record_success()\nUpdate Bucket RPM/TPM/RPD + EWMA Latency\nStore temp=0.0 Cache"]
    Call -- Exception --> Classify["classify_provider_error()\nRPM / TPM / RPD / Spend / 503 / 401 / 400 / Timeout"]
    Classify -- 401/403 Auth --> Unavail["Mark Unavailable (Zero Retry Waste)"]
    Classify -- 400/422 --> Cooldown400["Short Cooldown (No Blind Loop)"]
    Classify -- 429 RPM/TPM --> BucketLimit["Mark Endpoint Limited + Bucket Cooldown\nRespect Retry-After + Failover"]
    Classify -- 503 / Timeout --> Breaker["Increment Failures -> 3-Strike Circuit Breaker\nJittered Exponential Backoff"]
```

---

## 2. Key Reliability & Efficiency Mechanisms Implemented

1. **Project/Org-Aware `QuotaBucket` Pool (`forgeai/llm/manager.py`):**
   - Keys quota counters strictly by `(provider, scope_alias, model)`.
   - Independent GCP projects (`gcp_project_primary`, `gcp_project_backup`) get independent 15 RPM / 250k TPM / 500 RPD windows; same-project keys automatically share one bucket; Groq keys under the same org share org-wide limits (`30` RPM / `8,000` TPM / `1,000` RPD).
   - Header parser `_parse_int_header()` ingests `x-ratelimit-remaining-requests`, `x-ratelimit-remaining-tokens`, and `x-ratelimit-limit-tokens`, toggling `quota_source` from `"estimated"` to `"measured"` whenever HTTP rate-limit headers are available.
2. **Circuit Breakers & Recovery Rechecks:**
   - Endpoints transition cleanly across `Healthy`, `Limited`, `Cooldown`, and `Unavailable`.
   - Three consecutive transient failures open a circuit breaker (`circuit_open_until`), while `recheck_health()` resets expired `Cooldown`, `Limited`, and bucket cooldown states back to `Healthy` (clearing `cooldown_until = 0.0` and `circuit_open_until = 0.0`).
   - Authentication failures (`401/403`) permanently mark an endpoint `Unavailable` for the run and abort immediately if all endpoints fail auth.
3. **API Call Reduction & Thread-Safe Bounded Concurrency:**
   - **Prompt Compression:** `compress_prompt(..., max_chars=9000)` collapses excessive blank lines and preserves 65% head + 30% tail evidence when oversized contexts arrive.
   - **Deterministic LRU Cache:** `OrderedDict` (max 512 entries) keyed by SHA-256 `(stage, model, system_prompt, user_prompt, schema)` for `temperature == 0.0` calls.
   - **Corpus Ingestion Cache (`forgeai/orchestrator.py`):** `_load_or_build_corpus` caches parsed chunks, manifest, and `RetrievalIndex` by `(docs_dir, mtimes, chunk_size, chunk_overlap)` up to 32 entries.
   - **Bounded Concurrent Evaluation:** `Orchestrator` executes eval cases through `ThreadPoolExecutor(max_workers=llm.manager.current_concurrency_limit())`, backed by `threading.RLock()` in both `BudgetTracker` and `RetrievalIndex`.
4. **Honest Live vs. Offline Guarantee:**
   - Live mode (`provider != "offline"`) **never** silently substitutes deterministic offline templates if external APIs fail; exhaustion raises `RuntimeError` cleanly with categorized failover events recorded in `run_manifest.config_snapshot.provider_telemetry`.

