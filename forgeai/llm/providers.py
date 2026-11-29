"""LLM provider abstraction layer — OpenAI-compatible, native Ollama, and offline mode."""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from typing import Any, Optional, Type, TypeVar

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

from forgeai.core.budget import BudgetTracker
from forgeai.llm.manager import (
    ErrorCategory,
    ProviderManager,
    ProviderStatus,
    set_global_provider_manager,
)

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMProvider:
    """Unified LLM provider supporting OpenAI-compatible APIs, native Ollama, and offline fallback."""

    def __init__(
        self,
        provider: str = "auto",
        api_key: str | None = None,
        base_url: str = "https://api.openai.com/v1",
        ollama_base_url: str = "http://localhost:11434",
        model: str = "gpt-4o-mini",
        temperature: float = 0.0,
        max_tokens: int = 4096,
        max_retries: int = 3,
        timeout: int = 60,
        is_thinking_model: bool = False,
        budget: BudgetTracker | None = None,
        fallback_endpoints: list[dict[str, Any]] | None = None,
        primary_project_alias: str = "gcp_project_primary",
        max_wall_seconds: float | None = None,
    ):
        self.provider = provider
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.max_retries = max_retries
        self.timeout = timeout
        self.is_thinking_model = is_thinking_model
        self.max_wall_seconds = max_wall_seconds
        self.budget = budget or BudgetTracker()
        self._client_lock = threading.Lock()
        self._clients_cache: dict[tuple[str, str, int], Any] = {}
        self._api_key = (
            api_key
            or os.getenv("FORGEAI_LLM_API_KEY")
            or os.getenv("OPENAI_API_KEY")
            or os.getenv("GEMINI_API_KEY")
            or ""
        )
        if base_url == "https://api.openai.com/v1" and (
            (provider or "").lower() == "gemini"
            or (os.getenv("GEMINI_API_KEY") and not api_key and not os.getenv("OPENAI_API_KEY"))
        ):
            base_url = "https://generativelanguage.googleapis.com/v1beta/openai/"
        self._base_url = base_url
        self._ollama_base_url = ollama_base_url.rstrip("/")
        self._primary_project_alias = primary_project_alias
        self._fallback_endpoints = [dict(ep) for ep in (fallback_endpoints or []) if self._is_valid_key(ep.get("api_key", ""))]
        self._active_ep_idx = 0
        self.failover_events: list[dict[str, str]] = []
        self._resolved_mode: Optional[str] = None
        self.manager = ProviderManager(self._endpoint_pool())
        if (provider or "").lower() != "mock":
            set_global_provider_manager(self.manager)

    @classmethod
    def from_env(cls, budget: BudgetTracker | None = None) -> "LLMProvider":
        """Create provider from environment variables (and local .env outside pytest)."""
        from forgeai.config import ForgeAIConfig
        cfg = ForgeAIConfig.from_env().llm
        return cls(
            provider=cfg.provider,
            api_key=cfg.api_key,
            base_url=cfg.base_url,
            ollama_base_url=cfg.ollama_base_url,
            model=cfg.model,
            temperature=cfg.temperature,
            max_tokens=cfg.max_tokens,
            max_retries=cfg.max_retries,
            timeout=cfg.timeout,
            is_thinking_model=cfg.is_thinking_model,
            budget=budget,
            fallback_endpoints=cfg.fallback_endpoints,
            primary_project_alias=cfg.primary_project_alias,
        )

    def _endpoint_pool(self) -> list[dict[str, Any]]:
        """Build ordered list of live OpenAI-compatible endpoints (primary + backups)."""
        pool: list[dict[str, Any]] = []
        if self._is_valid_key(self._api_key):
            pool.append({
                "name": "primary",
                "provider": "gemini" if "generativelanguage.googleapis.com" in self._base_url.lower() else (self.provider or "openai"),
                "project_alias": self._primary_project_alias,
                "weight": 2,
                "api_key": self._api_key,
                "base_url": self._base_url,
                "model": self.model,
                "judge_model": self.model,
            })
        seen_keys = {e["api_key"] for e in pool}
        for ep in self._fallback_endpoints:
            k = ep.get("api_key", "")
            if self._is_valid_key(k) and k not in seen_keys:
                pool.append(ep)
                seen_keys.add(k)
        return pool

    def resolve_mode(self) -> str:
        """Determine effective backend mode: 'openai', 'ollama', or 'offline'."""
        if self._resolved_mode is not None:
            return self._resolved_mode

        p = (self.provider or "auto").lower()
        if p == "offline" or p == "mock":
            self._resolved_mode = p
            return self._resolved_mode
        if p == "ollama":
            self._resolved_mode = "ollama" if self._ping_ollama() else "offline"
            return self._resolved_mode
        has_live_ep = bool(self._endpoint_pool())
        if p in ("openai", "openrouter", "gemini", "groq"):
            self._resolved_mode = "openai" if has_live_ep else "offline"
            return self._resolved_mode

        # auto detection
        if has_live_ep:
            self._resolved_mode = "openai"
        elif self._ping_ollama():
            self._resolved_mode = "ollama"
        else:
            self._resolved_mode = "offline"
        return self._resolved_mode

    @property
    def is_live(self) -> bool:
        """True if a live LLM provider is reachable."""
        return self.resolve_mode() in ("openai", "ollama")

    @staticmethod
    def _is_valid_key(key: str) -> bool:
        return bool(key and not key.startswith("your-") and key != "test-key" and key != "mock")

    def _ping_ollama(self) -> bool:
        try:
            with httpx.Client(timeout=1.5) as client:
                r = client.get(f"{self._ollama_base_url}/api/tags")
                return r.status_code == 200
        except Exception:
            return False

    def _get_client(self):
        return self._cached_client(self._api_key, self._base_url)

    def _get_client_for(self, endpoint: dict[str, str]):
        if endpoint["api_key"] == self._api_key and endpoint["base_url"] == self._base_url:
            return self._get_client()
        return self._cached_client(endpoint["api_key"], endpoint["base_url"])

    def _cached_client(self, api_key: str, base_url: str):
        key = (base_url, api_key, int(self.timeout))
        with self._client_lock:
            client = self._clients_cache.get(key)
            if client is None:
                from openai import OpenAI
                client = OpenAI(api_key=api_key, base_url=base_url, timeout=self.timeout, max_retries=0)
                self._clients_cache[key] = client
            return client

    @staticmethod
    def _select_model_for_endpoint(endpoint: dict[str, str], requested_model: str, stage: str) -> str:
        ep_base = endpoint.get("base_url", "").lower()
        req_low = requested_model.lower()
        if "groq.com" in ep_base and ("gemini" in req_low or "gpt-4o" in req_low):
            return endpoint.get("judge_model" if stage == "judge" else "model", "qwen/qwen3.8-27b")
        if "generativelanguage.googleapis.com" in ep_base and "gemini" not in req_low:
            return endpoint.get("judge_model" if stage == "judge" else "model", "gemini-flash-lite-latest")
        return requested_model

    def _wall_exceeded(self, started_at: float) -> bool:
        return self.max_wall_seconds is not None and (time.monotonic() - started_at) >= self.max_wall_seconds

    def _clamp_wait(self, wait_s: float, started_at: float) -> float:
        if self.max_wall_seconds is None:
            return wait_s
        return min(wait_s, max(0.0, self.max_wall_seconds - (time.monotonic() - started_at)))

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
        model: str | None = None,
        stage: str = "llm",
        json_schema: dict[str, Any] | None = None,
        keep_alive: int | str | None = None,
    ) -> str:
        """Get a text completion from OpenAI-compatible (with automatic backup failover) or Ollama backend."""
        mode = self.resolve_mode()
        if mode == "offline":
            raise RuntimeError("No live LLM provider configured; offline deterministic fallback active.")

        t0 = time.monotonic()
        temp = temperature if temperature is not None else self.temperature
        mtok = max_tokens or self.max_tokens
        mdl = model or self.model

        if mode == "ollama":
            text, pt, ct = self._call_ollama(
                system_prompt, user_prompt, mdl, temp, mtok, json_schema=json_schema, keep_alive=keep_alive
            )
            self.budget.record(stage, pt, ct, time.monotonic() - t0, estimated=(pt == 0))
            return text

        user_prompt = self.manager.compress_prompt(user_prompt, max_chars=9000)
        cache_key = self.manager.make_cache_key(stage, mdl, system_prompt, user_prompt, json_schema)
        if temp == 0.0:
            cached = self.manager.cache_get(cache_key)
            if cached is not None:
                return cached

        pool = self._endpoint_pool()
        est_in = self.manager.estimate_tokens(system_prompt + user_prompt)
        last_err: Exception | None = None
        last_cat = ErrorCategory.UNKNOWN
        last_retry: float | None = None
        self.manager.acquire_slot()
        try:
            for round_idx in range(self.max_retries):
                if self._wall_exceeded(t0):
                    break
                candidates = self.manager.select_candidates(self._select_model_for_endpoint, mdl, stage, est_tokens=est_in)
                if not candidates:
                    if not self.manager.has_recoverable_endpoint(self._select_model_for_endpoint, mdl, stage):
                        break
                    if not os.getenv("PYTEST_CURRENT_TEST"):
                        wait_cd = self._clamp_wait(
                            min(self.manager.min_wait_seconds(self._select_model_for_endpoint, mdl, stage) + 0.5, 46.0), t0
                        )
                        if round_idx < self.max_retries - 1 and wait_cd > 0:
                            time.sleep(wait_cd)
                            self.manager.recheck_health()
                            candidates = self.manager.select_candidates(self._select_model_for_endpoint, mdl, stage, est_tokens=est_in)
                        else:
                            candidates = []
                    else:
                        candidates = [(ep, self._select_model_for_endpoint(ep, mdl, stage)) for ep in pool if self.manager._states[str(ep.get("name", "primary"))].status != ProviderStatus.UNAVAILABLE]
                for ep, call_model in candidates:
                    if round_idx == 0 and not self.manager.is_endpoint_eligible(ep, call_model):
                        continue
                    if self._wall_exceeded(t0):
                        break
                    ep_t0 = time.monotonic()
                    ep_name = str(ep.get("name", "primary"))
                    try:
                        client = self._get_client_for(ep)
                        out_max = self.manager.max_output_tokens_for(ep, call_model, mtok)
                        kwargs: dict[str, Any] = {
                            "model": call_model,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": user_prompt},
                            ],
                            "temperature": temp,
                            "max_tokens": out_max,
                        }
                        if json_schema is not None:
                            kwargs["response_format"] = {"type": "json_object"}
                        response = client.chat.completions.create(**kwargs)
                        raw_text = response.choices[0].message.content or ""
                        text = re.sub(r"<thought>[\s\S]*?</thought>", "", raw_text).strip()
                        usage = getattr(response, "usage", None)
                        pt = getattr(usage, "prompt_tokens", 0) or est_in
                        ct = getattr(usage, "completion_tokens", 0) or self.manager.estimate_tokens(text)
                        hdrs = getattr(response, "_headers", None)
                        self.manager.record_success(ep, call_model, pt, ct, (time.monotonic() - ep_t0) * 1000.0, headers=hdrs)
                        self._active_ep_idx = next((i for i, p in enumerate(pool) if p.get("name") == ep_name), 0)
                        self.budget.record(stage, pt, ct, time.monotonic() - t0, estimated=(usage is None))
                        if temp == 0.0:
                            self.manager.cache_set(cache_key, text)
                        return text
                    except Exception as e:
                        last_err = e
                        err_hdrs = dict(getattr(getattr(e, "response", None), "headers", {}) or {})
                        last_cat, last_retry = self.manager.record_failure(ep, call_model, e, headers=err_hdrs)
                        logger.warning(f"LLM endpoint '{ep_name}' failed [{last_cat.value}] (round {round_idx + 1}/{self.max_retries}): {e}")
                        self.failover_events.append({"endpoint": ep_name, "stage": stage, "category": last_cat.value, "error": str(e)[:200]})
                # If all configured credentials failed auth, do not waste retries
                if last_cat == ErrorCategory.AUTH_401_403 and not self.manager.select_candidates(self._select_model_for_endpoint, mdl, stage):
                    break
                if round_idx < self.max_retries - 1 and last_err is not None and not os.getenv("PYTEST_CURRENT_TEST"):
                    if last_cat in (ErrorCategory.RATE_LIMIT_RPM, ErrorCategory.RATE_LIMIT_TPM, ErrorCategory.CAPACITY_503, ErrorCategory.TIMEOUT_NETWORK):
                        wait_s = self._clamp_wait(min((last_retry or self.manager.jittered_backoff(round_idx)) + 0.3, 45.0), t0)
                        if wait_s > 0:
                            time.sleep(wait_s)
                            self.manager.recheck_health()
        finally:
            self.manager.release_slot()
        raise RuntimeError(f"LLM call failed after {self.max_retries} retries across {len(pool)} endpoint(s): {last_err}") from last_err

    def _call_ollama(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float,
        max_tokens: int,
        json_schema: dict[str, Any] | None = None,
        keep_alive: int | str | None = None,
    ) -> tuple[str, int, int]:
        payload: dict[str, Any] = {
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        if json_schema is not None:
            payload["format"] = json_schema
        if self.is_thinking_model:
            payload["think"] = False
        if keep_alive is not None:
            payload["keep_alive"] = keep_alive

        for attempt in range(self.max_retries):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(f"{self._ollama_base_url}/api/chat", json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    content = data.get("message", {}).get("content", "")
                    pt = int(data.get("prompt_eval_count") or BudgetTracker.estimate_tokens(system_prompt + user_prompt))
                    ct = int(data.get("eval_count") or BudgetTracker.estimate_tokens(content))
                    return content, pt, ct
            except Exception as e:
                logger.warning(f"Ollama attempt {attempt + 1}/{self.max_retries} failed: {e}")
                if attempt == self.max_retries - 1:
                    raise RuntimeError(f"Ollama call failed after {self.max_retries} retries: {e}") from e
        raise RuntimeError("Ollama call failed: max_retries exhausted")

    def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
        model: str | None = None,
        stage: str = "llm",
    ) -> dict[str, Any]:
        """Get a JSON completion with bounded repair."""
        full_system = system_prompt + "\n\nIMPORTANT: Respond with valid JSON only. No markdown, no code fences."
        raw = self.complete(full_system, user_prompt, temperature, max_tokens, model, stage=stage)
        return self._parse_json(raw)

    def complete_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[T],
        model: str | None = None,
        stage: str = "llm",
        retries: int = 2,
    ) -> T:
        """Enforce a Pydantic schema with ValidationError retry self-correction."""
        schema = response_model.model_json_schema()
        current_prompt = user_prompt
        last_error: Optional[Exception] = None
        for _ in range(retries + 1):
            raw = self.complete(
                system_prompt + "\nReturn valid JSON matching the requested schema.",
                current_prompt,
                temperature=0.0,
                model=model,
                stage=stage,
                json_schema=schema,
            )
            try:
                parsed_dict = self._parse_json(raw)
                return response_model.model_validate(parsed_dict)
            except (ValidationError, ValueError) as err:
                last_error = err
                current_prompt = (
                    f"{user_prompt}\n\nPrevious output failed validation with error:\n{err}\n"
                    f"Fix the output and return valid JSON only."
                )
        raise ValueError(f"Structured output validation failed: {last_error}")

    def _parse_json(self, raw: str) -> dict[str, Any]:
        """Parse JSON from LLM output with bounded repair."""
        text = raw.strip()
        if text.startswith("```"):
            lines = text.split("\n")[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()

        try:
            parsed = json.loads(text)
            return {"items": parsed} if isinstance(parsed, list) else parsed
        except json.JSONDecodeError:
            pass

        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                pass

        start, end = text.find("["), text.rfind("]")
        if start != -1 and end > start:
            try:
                result = json.loads(text[start:end + 1])
                return {"items": result} if isinstance(result, list) else result
            except json.JSONDecodeError:
                pass

        raise ValueError(f"Could not parse JSON from LLM output: {text[:200]}")


class MockLLMProvider(LLMProvider):
    """Mock LLM provider for deterministic unit/integration testing."""

    def __init__(self, responses: dict[str, str] | None = None, default_response: str = ""):
        super().__init__(provider="mock", api_key="mock", model="mock-model")
        self._responses = responses or {}
        self._default_response = default_response
        self._call_log: list[dict[str, str]] = []

    @property
    def is_live(self) -> bool:
        return bool(self._responses or self._default_response)

    def complete(self, system_prompt: str, user_prompt: str, **kwargs) -> str:
        self._call_log.append({"system": system_prompt, "user": user_prompt})
        for key, response in self._responses.items():
            if key.lower() in user_prompt.lower():
                self.budget.record(kwargs.get("stage", "mock"), 10, 10, 0.001, estimated=True)
                return response
        if self._default_response:
            self.budget.record(kwargs.get("stage", "mock"), 10, 10, 0.001, estimated=True)
            return self._default_response
        raise RuntimeError("No matching mock response configured.")

    def complete_json(self, system_prompt: str, user_prompt: str, **kwargs) -> dict[str, Any]:
        raw = self.complete(system_prompt, user_prompt, **kwargs)
        if raw:
            return self._parse_json(raw)
        return {}
