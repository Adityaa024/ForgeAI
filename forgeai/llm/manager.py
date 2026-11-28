"""Intelligent Multi-Provider Manager — project/org quota tracking, error taxonomy, circuit breakers & cache."""
from __future__ import annotations

import hashlib
import os
import random
import re
import threading
import time
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional


class ErrorCategory(str, Enum):
    RATE_LIMIT_RPM = "rate_limit_rpm"
    RATE_LIMIT_TPM = "rate_limit_tpm"
    RATE_LIMIT_RPD = "rate_limit_rpd"
    RATE_LIMIT_SPEND = "rate_limit_spend"
    CAPACITY_503 = "capacity_503"
    AUTH_401_403 = "auth_401_403"
    BAD_REQUEST_400_422 = "bad_request_400_422"
    TIMEOUT_NETWORK = "timeout_network"
    UNKNOWN = "unknown"


class ProviderStatus(str, Enum):
    HEALTHY = "Healthy"
    LIMITED = "Limited"
    COOLDOWN = "Cooldown"
    UNAVAILABLE = "Unavailable"


def parse_retry_seconds(err_s: str, headers: dict[str, str] | None = None) -> float | None:
    """Extract retry delay in seconds from HTTP headers or provider error text."""
    if headers:
        low_hdrs = {k.lower(): str(v) for k, v in headers.items()}
        for hk in ("retry-after", "x-ratelimit-reset-tokens", "x-ratelimit-reset-requests"):
            val = low_hdrs.get(hk, "")
            m_hdr = re.search(r"(\d+(?:\.\d+)?)\s*s", val, re.I) or re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", val)
            if m_hdr:
                return float(m_hdr.group(1))
    m_txt = re.search(r"(?:re)?try(?:\s+again)?\s*(?:in|after|delay['\":\s]+)\s*(\d+(?:\.\d+)?)\s*s", err_s, re.I)
    if m_txt:
        return float(m_txt.group(1))
    m_ms = re.search(r"(\d+(?:\.\d+)?)\s*ms", err_s, re.I)
    if m_ms:
        return round(float(m_ms.group(1)) / 1000.0, 3)
    return None


def classify_provider_error(err: Exception, headers: dict[str, str] | None = None) -> tuple[ErrorCategory, float | None]:
    """Classify provider failure into explicit retry/circuit categories."""
    err_s = str(err)
    low = err_s.lower()
    status = getattr(err, "status_code", None)
    if status is None:
        m_code = re.search(r"error code:\s*(\d{3})", low)
        if m_code:
            status = int(m_code.group(1))

    retry_s = parse_retry_seconds(err_s, headers)

    if status in (401, 403) or "invalid_api_key" in low or "permission_denied" in low or "unauthorized" in low:
        return ErrorCategory.AUTH_401_403, None

    if status in (400, 422) or "invalid_request_error" in low or "tool_use_failed" in low:
        return ErrorCategory.BAD_REQUEST_400_422, None

    if status == 429 or "429" in low or "rate limit" in low or "resource_exhausted" in low or "rate_limit_exceeded" in low:
        if "generaterequestsperday" in low or "requests per day" in low or "rpd" in low:
            return ErrorCategory.RATE_LIMIT_RPD, retry_s or 3600.0
        if "tokens per minute" in low or "otpm" in low or "tpm" in low or "'type': 'tokens'" in low:
            return ErrorCategory.RATE_LIMIT_TPM, retry_s or 15.0
        if "requests per minute" in low or "generaterequestsperminute" in low or "rpm" in low or "'type': 'requests'" in low:
            return ErrorCategory.RATE_LIMIT_RPM, retry_s or 15.0
        if "spend" in low or "insufficient_quota" in low or "credit balance" in low or ("billing" in low and ("exceeded" in low or "limit reached" in low)):
            return ErrorCategory.RATE_LIMIT_SPEND, retry_s
        return ErrorCategory.RATE_LIMIT_RPM, retry_s or 15.0

    if status == 503 or "503" in low or "unavailable" in low or "high demand" in low or "overloaded" in low:
        return ErrorCategory.CAPACITY_503, retry_s or 2.0

    if isinstance(err, TimeoutError) or "timed out" in low or "timeout" in low or "connection" in low:
        return ErrorCategory.TIMEOUT_NETWORK, retry_s or 1.5

    return ErrorCategory.UNKNOWN, retry_s


@dataclass
class QuotaBucket:
    """Shared quota accounting bucket (GCP project-scoped for Gemini, org-scoped for Groq)."""
    bucket_key: str
    provider: str
    scope_alias: str
    model: str
    rpm_limit: int = 15
    tpm_limit: int = 100_000
    rpd_limit: int = 1000
    rpm_timestamps: deque[float] = field(default_factory=deque)
    tpm_entries: deque[tuple[float, int]] = field(default_factory=deque)
    rpd_count: int = 0
    day_key: str = field(default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    cooldown_until: float = 0.0
    exhausted_until: float = 0.0
    blocked_reason: Optional[str] = None
    measured_remaining_requests: Optional[int] = None
    measured_remaining_tokens: Optional[int] = None
    quota_source: str = "estimated"

    def _prune(self, now: float) -> None:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if self.day_key != today:
            self.day_key = today
            self.rpd_count = 0
            self.exhausted_until = 0.0
        cutoff = now - 60.0
        while self.rpm_timestamps and self.rpm_timestamps[0] < cutoff:
            self.rpm_timestamps.popleft()
        while self.tpm_entries and self.tpm_entries[0][0] < cutoff:
            self.tpm_entries.popleft()

    def current_rpm(self, now: float) -> int:
        self._prune(now)
        return len(self.rpm_timestamps)

    def current_tpm(self, now: float) -> int:
        self._prune(now)
        return sum(t for _, t in self.tpm_entries)

    def has_headroom(self, now: float, est_tokens: int = 0) -> bool:
        self._prune(now)
        if now < self.exhausted_until or now < self.cooldown_until:
            return False
        if self.measured_remaining_requests is not None and self.measured_remaining_requests <= 0:
            return False
        if len(self.rpm_timestamps) >= self.rpm_limit:
            return False
        if self.rpd_count >= self.rpd_limit:
            return False
        if est_tokens and (self.current_tpm(now) + est_tokens) > self.tpm_limit * 1.25 and self.tpm_entries:
            return False
        return True

    @staticmethod
    def _parse_int_header(low: dict[str, str], key: str) -> Optional[int]:
        if key not in low:
            return None
        try:
            return int(float(low[key]))
        except ValueError:
            return None

    def record_usage(self, now: float, total_tokens: int, headers: dict[str, str] | None = None) -> None:
        self._prune(now)
        self.rpm_timestamps.append(now)
        self.tpm_entries.append((now, max(1, total_tokens)))
        self.rpd_count += 1
        self.blocked_reason = None
        if headers:
            low = {k.lower(): str(v) for k, v in headers.items()}
            rem_req = self._parse_int_header(low, "x-ratelimit-remaining-requests")
            if rem_req is not None:
                self.measured_remaining_requests = rem_req
                self.quota_source = "measured"
            rem_tok = self._parse_int_header(low, "x-ratelimit-remaining-tokens")
            if rem_tok is not None:
                self.measured_remaining_tokens = rem_tok
                self.quota_source = "measured"
            lim_tok = self._parse_int_header(low, "x-ratelimit-limit-tokens")
            if lim_tok is not None:
                self.tpm_limit = lim_tok


@dataclass
class ProviderEndpointState:
    """Health & telemetry for one configured credential alias (never holds raw key in snapshots)."""
    name: str
    provider: str
    project_alias: str
    model: str
    judge_model: str
    weight: int = 1
    status: ProviderStatus = ProviderStatus.HEALTHY
    consecutive_failures: int = 0
    cooldown_until: float = 0.0
    circuit_open_until: float = 0.0
    last_error: Optional[str] = None
    last_error_category: Optional[str] = None
    last_retry_delay_s: Optional[float] = None
    total_requests: int = 0
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_latency_ms: float = 0.0
    quota_source: str = "estimated"


class ProviderManager:
    """Thread-safe intelligent orchestrator across multi-provider / multi-project LLM endpoints."""

    def __init__(self, endpoints: list[dict[str, Any]], max_concurrency: int = 4):
        self._lock = threading.RLock()
        self._endpoints = [dict(ep) for ep in endpoints]
        self._base_concurrency = max(1, max_concurrency)
        self._sem = threading.Semaphore(self._base_concurrency)
        self._states: dict[str, ProviderEndpointState] = {}
        self._buckets: dict[str, QuotaBucket] = {}
        self._cache: OrderedDict[str, str] = OrderedDict()
        self._cache_hits = 0
        self._cache_misses = 0
        self._active_fallback: Optional[str] = None

        for ep in self._endpoints:
            alias = str(ep.get("name", "primary"))
            prov = str(ep.get("provider") or self._infer_provider(ep.get("base_url", "")))
            proj = str(ep.get("project_alias") or ("groq_org_default" if prov == "groq" else "gcp_project_default"))
            mdl = str(ep.get("model", "default"))
            jmdl = str(ep.get("judge_model", mdl))
            self._states[alias] = ProviderEndpointState(
                name=alias,
                provider=prov,
                project_alias=proj,
                model=mdl,
                judge_model=jmdl,
                weight=int(ep.get("weight", 2 if "gemini" in prov else 1)),
            )
            self._get_or_create_bucket(prov, proj, mdl)

    @staticmethod
    def _infer_provider(base_url: str) -> str:
        b = base_url.lower()
        if "groq.com" in b:
            return "groq"
        if "generativelanguage.googleapis.com" in b:
            return "gemini"
        return "openai"

    def _get_or_create_bucket(self, provider: str, project_alias: str, model: str) -> QuotaBucket:
        key = f"{provider}:{project_alias}:{model}"
        if key not in self._buckets:
            default_rpm = 30 if provider == "groq" else 15
            default_tpm = 8000 if provider == "groq" else 250_000
            default_rpd = 1000 if provider == "groq" else 500
            self._buckets[key] = QuotaBucket(
                bucket_key=key,
                provider=provider,
                scope_alias=project_alias,
                model=model,
                rpm_limit=default_rpm,
                tpm_limit=default_tpm,
                rpd_limit=default_rpd,
            )
        return self._buckets[key]

    @staticmethod
    def estimate_tokens(text: str) -> int:
        return max(1, len(text) // 4 + 1)

    @staticmethod
    def compress_prompt(text: str, max_chars: int = 7500) -> str:
        """Compress bloated prompt sections safely without dropping head/tail context."""
        cleaned = re.sub(r"\n{3,}", "\n\n", text).strip()
        if len(cleaned) <= max_chars:
            return cleaned
        head = cleaned[: int(max_chars * 0.65)]
        tail = cleaned[-int(max_chars * 0.30):]
        return f"{head}\n\n[... middle evidence compressed to fit token budget ...]\n\n{tail}"

    @staticmethod
    def max_output_tokens_for(ep: dict[str, Any], call_model: str, requested_max: int) -> int:
        base_low = str(ep.get("base_url", "")).lower()
        if "groq.com" in base_low and "qwen" in call_model.lower():
            return min(requested_max, 900)
        return requested_max

    def make_cache_key(self, stage: str, model: str, system_prompt: str, user_prompt: str, json_schema: Any) -> str:
        raw = f"{stage}|{model}|{system_prompt}|{user_prompt}|{bool(json_schema)}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def cache_get(self, key: str) -> str | None:
        with self._lock:
            val = self._cache.get(key)
            if val is not None:
                self._cache.move_to_end(key)
                self._cache_hits += 1
                return val
            self._cache_misses += 1
            return None

    def cache_set(self, key: str, value: str) -> None:
        with self._lock:
            self._cache[key] = value
            self._cache.move_to_end(key)
            if len(self._cache) > 512:
                self._cache.popitem(last=False)

    def acquire_slot(self) -> None:
        self._sem.acquire()

    def release_slot(self) -> None:
        self._sem.release()

    def recheck_health(self, now: float | None = None) -> None:
        """Transition expired Cooldown / Circuit endpoints cleanly back to Healthy."""
        now = time.monotonic() if now is None else now
        with self._lock:
            for st in self._states.values():
                if st.status == ProviderStatus.COOLDOWN and now >= max(st.cooldown_until, st.circuit_open_until):
                    st.status = ProviderStatus.HEALTHY
                    st.consecutive_failures = 0
                    st.cooldown_until = 0.0
                    st.circuit_open_until = 0.0
                if st.status == ProviderStatus.LIMITED and now >= st.cooldown_until:
                    st.status = ProviderStatus.HEALTHY
                    st.cooldown_until = 0.0
            for bucket in self._buckets.values():
                bucket._prune(now)
                if bucket.cooldown_until and now >= bucket.cooldown_until:
                    bucket.cooldown_until = 0.0
                    bucket.blocked_reason = None

    def is_endpoint_eligible(self, ep: dict[str, Any], call_model: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            alias = str(ep.get("name", "primary"))
            st = self._states[alias]
            if st.status == ProviderStatus.UNAVAILABLE or now < st.circuit_open_until or now < st.cooldown_until:
                return False
            bucket = self._get_or_create_bucket(st.provider, st.project_alias, call_model)
            return bucket.has_headroom(now)

    def has_recoverable_endpoint(self, resolve_model_fn: Any, requested_model: str, stage: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            for ep in self._endpoints:
                alias = str(ep.get("name", "primary"))
                st = self._states[alias]
                if st.status == ProviderStatus.UNAVAILABLE:
                    continue
                cm = resolve_model_fn(ep, requested_model, stage)
                bucket = self._get_or_create_bucket(st.provider, st.project_alias, cm)
                if now >= bucket.exhausted_until:
                    return True
            return False

    def min_wait_seconds(self, resolve_model_fn: Any, requested_model: str, stage: str, now: float | None = None) -> float:
        """Compute shortest seconds until at least one recoverable endpoint leaves cooldown/window limit."""
        now = time.monotonic() if now is None else now
        with self._lock:
            waits: list[float] = []
            for ep in self._endpoints:
                alias = str(ep.get("name", "primary"))
                st = self._states[alias]
                if st.status == ProviderStatus.UNAVAILABLE:
                    continue
                cm = resolve_model_fn(ep, requested_model, stage)
                bucket = self._get_or_create_bucket(st.provider, st.project_alias, cm)
                if now < bucket.exhausted_until:
                    continue
                bucket._prune(now)
                rpm_wait = (bucket.rpm_timestamps[0] + 60.0) if len(bucket.rpm_timestamps) >= bucket.rpm_limit else 0.0
                ready_at = max(st.cooldown_until, st.circuit_open_until, bucket.cooldown_until, rpm_wait)
                waits.append(max(1.0, ready_at - now))
            return min(min(waits), 46.0) if waits else 0.0

    def current_concurrency_limit(self) -> int:
        with self._lock:
            healthy = sum(1 for s in self._states.values() if s.status == ProviderStatus.HEALTHY)
            return max(1, min(self._base_concurrency, healthy))

    def select_candidates(
        self,
        resolve_model_fn: Any,
        requested_model: str,
        stage: str,
        est_tokens: int = 0,
        now: float | None = None,
    ) -> list[tuple[dict[str, Any], str]]:
        """Return weighted, project/org-quota-aware candidate endpoints sorted by readiness."""
        now = time.monotonic() if now is None else now
        self.recheck_health(now)
        with self._lock:
            scored: list[tuple[tuple[Any, ...], dict[str, Any], str]] = []
            for idx, ep in enumerate(self._endpoints):
                alias = str(ep.get("name", f"ep_{idx}"))
                st = self._states[alias]
                if st.status == ProviderStatus.UNAVAILABLE:
                    continue
                if now < st.circuit_open_until or now < st.cooldown_until:
                    continue
                call_model = resolve_model_fn(ep, requested_model, stage)
                bucket = self._get_or_create_bucket(st.provider, st.project_alias, call_model)
                if not bucket.has_headroom(now, est_tokens=est_tokens):
                    continue
                load_ratio = bucket.current_rpm(now) / max(1, bucket.rpm_limit)
                rank = (
                    0 if st.status == ProviderStatus.HEALTHY else 1,
                    round(load_ratio / max(1, st.weight), 4),
                    idx,
                )
                scored.append((rank, ep, call_model))
            scored.sort(key=lambda item: item[0])
            return [(ep, cm) for _, ep, cm in scored]

    def record_success(
        self,
        ep: dict[str, Any],
        call_model: str,
        prompt_tokens: int,
        completion_tokens: int,
        latency_ms: float,
        headers: dict[str, str] | None = None,
        now: float | None = None,
    ) -> None:
        now = time.monotonic() if now is None else now
        with self._lock:
            alias = str(ep.get("name", "primary"))
            st = self._states[alias]
            st.status = ProviderStatus.HEALTHY
            st.consecutive_failures = 0
            st.last_error = None
            st.last_retry_delay_s = None
            st.total_requests += 1
            st.total_prompt_tokens += prompt_tokens
            st.total_completion_tokens += completion_tokens
            st.total_latency_ms += latency_ms
            bucket = self._get_or_create_bucket(st.provider, st.project_alias, call_model)
            bucket.record_usage(now, prompt_tokens + completion_tokens, headers=headers)
            st.quota_source = bucket.quota_source
            if alias != "primary":
                self._active_fallback = alias

    def record_failure(
        self,
        ep: dict[str, Any],
        call_model: str,
        err: Exception,
        headers: dict[str, str] | None = None,
        now: float | None = None,
    ) -> tuple[ErrorCategory, float | None]:
        now = time.monotonic() if now is None else now
        cat, retry_s = classify_provider_error(err, headers=headers)
        with self._lock:
            alias = str(ep.get("name", "primary"))
            st = self._states[alias]
            st.consecutive_failures += 1
            st.last_error = str(err)[:220]
            st.last_error_category = cat.value
            st.last_retry_delay_s = retry_s

            bucket = self._get_or_create_bucket(st.provider, st.project_alias, call_model)
            if cat == ErrorCategory.AUTH_401_403:
                st.status = ProviderStatus.UNAVAILABLE
                st.circuit_open_until = float("inf")
            elif cat in (ErrorCategory.RATE_LIMIT_RPD, ErrorCategory.RATE_LIMIT_SPEND):
                st.status = ProviderStatus.LIMITED
                wait = min(retry_s or 3600.0, 86400.0)
                st.cooldown_until = now + wait
                bucket.exhausted_until = now + wait
                bucket.blocked_reason = cat.value
            elif cat in (ErrorCategory.RATE_LIMIT_RPM, ErrorCategory.RATE_LIMIT_TPM):
                st.status = ProviderStatus.LIMITED
                wait = min(retry_s or 15.0, 120.0)
                st.cooldown_until = now + wait
                bucket.cooldown_until = now + wait
                bucket.blocked_reason = cat.value
            elif cat in (ErrorCategory.CAPACITY_503, ErrorCategory.TIMEOUT_NETWORK):
                st.status = ProviderStatus.COOLDOWN
                wait = min((retry_s or 2.0) * (2 ** min(st.consecutive_failures - 1, 3)), 30.0)
                st.cooldown_until = now + wait
                if st.consecutive_failures >= 3:
                    st.circuit_open_until = now + 30.0
            elif cat == ErrorCategory.BAD_REQUEST_400_422:
                # Bad request is model/payload specific; short cooldown prevents repeat thrashing without disabling healthy sibling providers
                st.status = ProviderStatus.COOLDOWN
                st.cooldown_until = now + 5.0
            else:
                st.status = ProviderStatus.COOLDOWN
                st.cooldown_until = now + 5.0

            return cat, retry_s

    @staticmethod
    def jittered_backoff(round_idx: int, min_wait_s: float = 0.5, max_wait_s: float = 30.0) -> float:
        base = min(max_wait_s, max(min_wait_s, 1.5 * (2 ** round_idx)))
        return min(max_wait_s, base + random.uniform(0.05, 0.45))

    def snapshot(self, execution_mode: str = "live", active_model: str = "") -> dict[str, Any]:
        """Return safe UI/API monitoring payload (zero secrets)."""
        now = time.monotonic()
        self.recheck_health(now)
        with self._lock:
            providers_out = []
            for ep in self._endpoints:
                alias = str(ep.get("name", "primary"))
                st = self._states[alias]
                mdl = st.model or active_model
                bucket = self._get_or_create_bucket(st.provider, st.project_alias, mdl)
                avg_lat = round(st.total_latency_ms / st.total_requests, 1) if st.total_requests else 0.0
                providers_out.append({
                    "provider": st.provider,
                    "credential_alias": st.name,
                    "project_alias": st.project_alias,
                    "model": st.model,
                    "judge_model": st.judge_model,
                    "status": st.status.value,
                    "rpm_used": bucket.current_rpm(now),
                    "rpm_limit": bucket.rpm_limit,
                    "tpm_used": bucket.current_tpm(now),
                    "tpm_limit": bucket.tpm_limit,
                    "rpd_used": bucket.rpd_count,
                    "rpd_limit": bucket.rpd_limit,
                    "prompt_tokens": st.total_prompt_tokens,
                    "completion_tokens": st.total_completion_tokens,
                    "total_tokens": st.total_prompt_tokens + st.total_completion_tokens,
                    "quota_source": bucket.quota_source,
                    "measured_remaining_requests": bucket.measured_remaining_requests,
                    "measured_remaining_tokens": bucket.measured_remaining_tokens,
                    "last_error": st.last_error,
                    "last_error_category": st.last_error_category,
                    "retry_delay_s": st.last_retry_delay_s,
                    "avg_latency_ms": avg_lat,
                    "weight": st.weight,
                })
            return {
                "execution_mode": execution_mode,
                "is_live": execution_mode != "offline",
                "active_fallback_provider": self._active_fallback,
                "concurrency_limit": self.current_concurrency_limit(),
                "cache_hits": self._cache_hits,
                "cache_misses": self._cache_misses,
                "providers": providers_out,
            }


_GLOBAL_MANAGER_LOCK = threading.Lock()
_GLOBAL_MANAGER: Optional[ProviderManager] = None


def set_global_provider_manager(mgr: ProviderManager) -> None:
    with _GLOBAL_MANAGER_LOCK:
        global _GLOBAL_MANAGER
        _GLOBAL_MANAGER = mgr


def get_global_provider_manager() -> Optional[ProviderManager]:
    with _GLOBAL_MANAGER_LOCK:
        return _GLOBAL_MANAGER
