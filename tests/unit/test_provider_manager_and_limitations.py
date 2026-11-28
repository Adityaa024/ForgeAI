"""Comprehensive unit & integration tests for Part 2-7 ProviderManager, API quotas, OCR, embeddings & limitations."""
from __future__ import annotations

import json
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import fitz
import pytest
from fastapi.testclient import TestClient

from forgeai.config import ForgeAIConfig
from forgeai.evaluation.eval_generator import EvalGenerator
from forgeai.evaluation.judge import Judge, decompose_atomic_facts
from forgeai.generator.validators import ToolGatekeeper
from forgeai.ingestion.loaders import load_pdf
from forgeai.llm.manager import (
    ErrorCategory,
    ProviderManager,
    ProviderStatus,
    classify_provider_error,
    get_global_provider_manager,
    parse_retry_seconds,
)
from forgeai.llm.providers import LLMProvider
from forgeai.optimization.critic_optimizer import CriticOptimizer
from forgeai.orchestrator import _CORPUS_CACHE, _load_or_build_corpus, run_factory
from forgeai.retrieval.search import RetrievalIndex
from forgeai.schemas.common import DocumentType, EvalCategory
from forgeai.schemas.documents import Chunk, DocumentManifestEntry, SourceManifest
from forgeai.schemas.evaluation import EvalCase, EvalSet, JudgeResult
from forgeai.schemas.requirements import RequirementsDocument
from forgeai.tools.registry import build_default_registry
from forgeai.web import server


def _fake_resp(text: str = '{"ok": true}', pt: int = 12, ct: int = 8, headers: dict | None = None):
    msg = SimpleNamespace(content=text)
    choice = SimpleNamespace(message=msg)
    usage = SimpleNamespace(prompt_tokens=pt, completion_tokens=ct)
    return SimpleNamespace(choices=[choice], usage=usage, _headers=headers)


class _ErrWithStatus(Exception):
    def __init__(self, msg: str, status_code: int | None = None, headers: dict | None = None):
        super().__init__(msg)
        self.status_code = status_code
        self.response = SimpleNamespace(headers=headers or {}) if headers is not None else None


class TestErrorTaxonomyAndRetryParsing:
    def test_classify_all_provider_errors(self):
        assert parse_retry_seconds("err", {"Retry-After": "12"}) == 12.0
        assert parse_retry_seconds("try in 4.5s") == 4.5
        assert parse_retry_seconds("try again in 250ms") == 0.25
        assert parse_retry_seconds("plain error", {"Retry-After": "abc"}) is None

        c_rpm, d_rpm = classify_provider_error(_ErrWithStatus("429 rate limit retry in 9s", 429))
        assert c_rpm == ErrorCategory.RATE_LIMIT_RPM and d_rpm == 9.0
        # Real Gemini FreeTier RPM & Groq OTPM strings contain billing help URLs and must NOT misclassify as spend
        c_gem_rpm, _ = classify_provider_error(
            _ErrWithStatus("429 You exceeded your current quota, check your plan and billing details. GenerateRequestsPerMinutePerProjectPerModel-FreeTier", 429)
        )
        assert c_gem_rpm == ErrorCategory.RATE_LIMIT_RPM
        c_groq_otpm, _ = classify_provider_error(
            _ErrWithStatus("429 rate_limit_exceeded on output tokens per minute (OTPM). Upgrade at https://console.groq.com/settings/billing", 429)
        )
        assert c_groq_otpm == ErrorCategory.RATE_LIMIT_TPM

        c_rpd, _ = classify_provider_error(_ErrWithStatus("GenerateRequestsPerDay exceeded", 429))
        assert c_rpd == ErrorCategory.RATE_LIMIT_RPD

        c_tpm, _ = classify_provider_error(_ErrWithStatus("rate_limit_exceeded tokens per minute OTPM", 429))
        assert c_tpm == ErrorCategory.RATE_LIMIT_TPM

        c_spend, _ = classify_provider_error(_ErrWithStatus("billing insufficient_quota spend exceeded", 429))
        assert c_spend == ErrorCategory.RATE_LIMIT_SPEND

        c_503, d_503 = classify_provider_error(_ErrWithStatus("Error code: 503 UNAVAILABLE high demand"))
        assert c_503 == ErrorCategory.CAPACITY_503 and d_503 == 2.0

        c_auth, _ = classify_provider_error(_ErrWithStatus("invalid_api_key unauthorized", 401))
        assert c_auth == ErrorCategory.AUTH_401_403

        c_bad, _ = classify_provider_error(_ErrWithStatus("Error code: 400 tool_use_failed"))
        assert c_bad == ErrorCategory.BAD_REQUEST_400_422

        c_to, _ = classify_provider_error(TimeoutError("Request timed out"))
        assert c_to == ErrorCategory.TIMEOUT_NETWORK

        c_unk, _ = classify_provider_error(RuntimeError("unexpected glitch"))
        assert c_unk == ErrorCategory.UNKNOWN


class TestQuotaBucketsCircuitBreakersAndRouting:
    def test_same_project_gemini_shares_quota_while_separate_projects_isolate(self):
        # Two Gemini keys in the SAME GCP project -> Key A failure prevents duplicate Key B call
        eps_same = [
            {"name": "gemini_a", "provider": "gemini", "project_alias": "shared_proj", "api_key": "k1", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/", "model": "gemini-3.1-flash-lite-preview"},
            {"name": "gemini_b", "provider": "gemini", "project_alias": "shared_proj", "api_key": "k2", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/", "model": "gemini-3.1-flash-lite-preview"},
            {"name": "groq_org", "provider": "groq", "project_alias": "org_1", "api_key": "gk1", "base_url": "https://api.groq.com/openai/v1", "model": "qwen/qwen3.8-27b"},
        ]
        llm_same = LLMProvider(
            provider="gemini", api_key="k1", model="gemini-3.1-flash-lite-preview",
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            primary_project_alias="shared_proj", fallback_endpoints=eps_same[1:], max_retries=1,
        )
        called_aliases = []

        def fake_get_client(ep):
            alias = ep["name"]
            mock_c = MagicMock()
            def create_fn(**kwargs):
                called_aliases.append(alias)
                if alias == "primary":
                    raise _ErrWithStatus("429 GenerateRequestsPerDay", 429)
                return _fake_resp("GROQ_OK", headers={"x-ratelimit-remaining-requests": "900", "x-ratelimit-remaining-tokens": "7000", "x-ratelimit-limit-tokens": "8000"})
            mock_c.chat.completions.create.side_effect = create_fn
            return mock_c

        with patch.object(llm_same, "_get_client_for", side_effect=fake_get_client):
            out = llm_same.complete("sys", "usr")
        assert out == "GROQ_OK"
        # gemini_b shared 'shared_proj' with primary, so it MUST NOT be retried!
        assert called_aliases == ["primary", "groq_org"]
        snap = llm_same.manager.snapshot("live", "gemini-3.1-flash-lite-preview")
        assert snap["active_fallback_provider"] == "groq_org"
        assert any(p["quota_source"] == "measured" for p in snap["providers"])

        # Two Gemini keys in SEPARATE GCP projects -> routes seamlessly from A to B
        eps_sep = [
            {"name": "gemini_b", "provider": "gemini", "project_alias": "proj_b", "api_key": "k2", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/", "model": "gemini-3.1-flash-lite-preview"},
        ]
        llm_sep = LLMProvider(
            provider="gemini", api_key="k1", model="gemini-3.1-flash-lite-preview",
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            primary_project_alias="proj_a", fallback_endpoints=eps_sep, max_retries=1,
        )
        sep_calls = []

        def sep_client(ep):
            alias = ep["name"]
            mc = MagicMock()
            def cf(**kw):
                sep_calls.append(alias)
                if alias == "primary":
                    raise _ErrWithStatus("429 rpm", 429)
                return _fake_resp("PROJ_B_OK")
            mc.chat.completions.create.side_effect = cf
            return mc

        with patch.object(llm_sep, "_get_client_for", side_effect=sep_client):
            assert llm_sep.complete("s", "u") == "PROJ_B_OK"
        assert sep_calls == ["primary", "gemini_b"]

    def test_groq_org_shared_limit_503_401_400_recovery_and_all_exhausted(self):
        mgr = ProviderManager([
            {"name": "g1", "provider": "groq", "project_alias": "org_shared", "model": "qwen/qwen3.8-27b", "base_url": "https://api.groq.com/openai/v1"},
            {"name": "g2", "provider": "groq", "project_alias": "org_shared", "model": "qwen/qwen3.8-27b", "base_url": "https://api.groq.com/openai/v1"},
            {"name": "alt", "provider": "openai", "project_alias": "p_alt", "model": "gpt-4o-mini", "base_url": "https://api.openai.com/v1"},
        ], max_concurrency=2)
        t0 = 1000.0
        # Measured zero remaining on g1 trips shared org bucket for g2 too
        mgr.record_success({"name": "g1"}, "qwen/qwen3.8-27b", 10, 5, 20.0, headers={"x-ratelimit-remaining-requests": "0", "x-ratelimit-remaining-tokens": "bad", "x-ratelimit-limit-tokens": "bad"}, now=t0)
        assert not mgr.is_endpoint_eligible({"name": "g2"}, "qwen/qwen3.8-27b", now=t0)

        # 503 three times opens circuit briefly, then recheck_health recovers after cooldown
        for i in range(3):
            mgr.record_failure({"name": "alt"}, "gpt-4o-mini", _ErrWithStatus("503 overloaded", 503), now=t0 + i)
        assert mgr._states["alt"].status == ProviderStatus.COOLDOWN
        mgr.recheck_health(now=t0 + 100.0)
        assert mgr._states["alt"].status == ProviderStatus.HEALTHY

        # 400 and unknown error short cooldown, 401 permanent Unavailable
        mgr.record_failure({"name": "alt"}, "gpt-4o-mini", _ErrWithStatus("400 bad request", 400), now=t0 + 105)
        assert mgr._states["alt"].status == ProviderStatus.COOLDOWN
        mgr.recheck_health(now=t0 + 120)
        mgr.record_failure({"name": "alt"}, "gpt-4o-mini", RuntimeError("weird"), now=t0 + 125)
        mgr.recheck_health(now=t0 + 140)
        mgr.record_failure({"name": "alt"}, "gpt-4o-mini", _ErrWithStatus("401 unauthorized", 401), now=t0 + 145)
        assert mgr._states["alt"].status == ProviderStatus.UNAVAILABLE

        # Auth failure breaks immediately without wasting retries; offline fallback NEVER substitutes silently
        llm_auth = LLMProvider(provider="openai", api_key="k_bad", max_retries=5)
        with patch.object(llm_auth, "_get_client_for") as gc:
            gc.return_value.chat.completions.create.side_effect = _ErrWithStatus("401 unauthorized", 401)
            with pytest.raises(RuntimeError, match="failed after 5 retries"):
                llm_auth.complete("s", "u")
        assert gc.return_value.chat.completions.create.call_count == 1

        # Offline transparency check
        llm_off = LLMProvider(provider="offline")
        assert llm_off.resolve_mode() == "offline" and not llm_off.is_live
        assert llm_off.manager.snapshot("offline")["is_live"] is False

    def test_cache_compression_bucket_pruning_and_jitter(self):
        mgr = ProviderManager([{"name": "primary", "provider": "gemini", "project_alias": "p1", "model": "m1"}])
        assert "compressed" in mgr.compress_prompt("A\n\n\n\n" + ("x" * 10000), max_chars=500)
        assert mgr.max_output_tokens_for({"base_url": "https://api.groq.com/openai/v1"}, "qwen/qwen3.8-27b", 4096) == 900
        assert mgr.max_output_tokens_for({"base_url": "https://api.openai.com/v1"}, "gpt-4o-mini", 2048) == 2048
        assert 0.5 <= mgr.jittered_backoff(0) <= 30.0

        # Deterministic response cache + eviction
        for idx in range(515):
            mgr.cache_set(f"k_{idx}", f"v_{idx}")
        assert len(mgr._cache) == 512
        assert mgr.cache_get("k_514") == "v_514"
        assert mgr.cache_get("missing") is None

        # Bucket day rollover + RPM/TPM window expiry + headroom check
        b = mgr._get_or_create_bucket("gemini", "p1", "m1")
        b.rpm_limit = 1
        b.tpm_limit = 100
        b.rpd_limit = 2
        b.record_usage(10.0, 90)
        assert b.has_headroom(11.0, est_tokens=50) is False  # RPM hit
        b.rpm_limit = 10
        assert b.has_headroom(11.0, est_tokens=50) is False  # TPM hit
        assert b.has_headroom(80.0, est_tokens=50) is True   # 60s window pruned
        b.day_key = "1999-01-01"
        b._prune(80.0)
        assert b.rpd_count == 0
        b.record_usage(80.0, 100, headers={"x-ratelimit-limit-tokens": "8000"})
        assert b.tpm_limit == 8000
        b.rpd_count = 0
        # RPD exhausted -> has_headroom False & not recoverable -> complete breaks cleanly without retrying
        b.rpd_count = b.rpd_limit
        assert b.has_headroom(80.0) is False
        b.rpd_count = 0
        b.exhausted_until = time.monotonic() + 3600.0
        assert not mgr.has_recoverable_endpoint(lambda ep, m, s: "m1", "m1", "gen")

        # Cooldown, LIMITED, UNAVAILABLE transitions + _infer_provider all branches + select_candidates bucket skip
        mgr_r = ProviderManager([
            {"name": "p_unavail", "base_url": "https://api.groq.com/openai/v1", "model": "m1"},
            {"name": "p_lim", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/", "model": "m1"},
            {"name": "p_oa", "base_url": "https://api.openai.com/v1", "model": "m1"},
        ])
        assert mgr_r._states["p_oa"].provider == "openai"
        mgr_r.record_failure({"name": "p_unavail"}, "m1", _ErrWithStatus("401", 401), now=100.0)
        assert not mgr_r.is_endpoint_eligible({"name": "p_unavail"}, "m1", now=100.0)
        mgr_r.record_failure({"name": "p_lim"}, "m1", _ErrWithStatus("429 rpm", 429), now=100.0)
        assert mgr_r._states["p_lim"].status == ProviderStatus.LIMITED
        assert mgr_r.select_candidates(lambda e, m, s: "m1", "m1", "gen", now=101.0) == [({"name": "p_oa", "base_url": "https://api.openai.com/v1", "model": "m1"}, "m1")]
        # Also force bucket exhaustion on p_oa while state stays HEALTHY to cover select_candidates line 368
        mgr_r._get_or_create_bucket("openai", "gcp_project_default", "m1").cooldown_until = 105.0
        assert mgr_r.select_candidates(lambda e, m, s: "m1", "m1", "gen", now=101.0) == []
        mgr_r.recheck_health(now=200.0)
        assert mgr_r._states["p_lim"].status == ProviderStatus.HEALTHY
        assert mgr_r.has_recoverable_endpoint(lambda e, m, s: "m1", "m1", "gen", now=200.0)

        # Temperature > 0 skips cache + outside-pytest sleep/retry branch + cache hit on second identical temp=0 call
        llm_rt = LLMProvider(provider="openai", api_key="k1", max_retries=2)
        llm_rt.resolve_mode()
        with patch.object(llm_rt, "_get_client_for") as gc_rt, \
             patch("forgeai.llm.providers.os.getenv", return_value=None), \
             patch("forgeai.llm.providers.time.sleep") as mock_sleep:
            gc_rt.return_value.chat.completions.create.side_effect = _ErrWithStatus("503 unavailable", 503)
            with pytest.raises(RuntimeError):
                llm_rt.complete("sys", "usr_nocache", temperature=0.2)
            assert mock_sleep.called
            llm_rt.manager.recheck_health(now=time.monotonic() + 100.0)
            # Non-retryable UNKNOWN error outside pytest exercises False branch of (RPM/TPM/503/TIMEOUT) backoff
            gc_rt.return_value.chat.completions.create.side_effect = RuntimeError("unknown glitch")
            with pytest.raises(RuntimeError):
                llm_rt.complete("sys", "usr_unk", temperature=0.1)
            llm_rt.manager.recheck_health(now=time.monotonic() + 100.0)
            gc_rt.return_value.chat.completions.create.side_effect = [_fake_resp("CACHED_OK"), _fake_resp("TEMP_OK")]
            assert llm_rt.complete("sys", "usr_cached", temperature=0.0) == "CACHED_OK"
            assert llm_rt.complete("sys", "usr_cached", temperature=0.0) == "CACHED_OK"
            assert llm_rt.complete("sys", "usr_temp_ok", temperature=0.2) == "TEMP_OK"
            assert gc_rt.return_value.chat.completions.create.call_count == 4
            # RPD/permanent bucket exhaustion breaks loop immediately (providers.py:229)
            for b_rt in llm_rt.manager._buckets.values():
                b_rt.exhausted_until = time.monotonic() + 3600.0
            with pytest.raises(RuntimeError, match="failed after 2 retries"):
                llm_rt.complete("sys", "usr_rpd_exhausted", temperature=0.1)
            assert CriticOptimizer.classify_failures([JudgeResult(case_id="c1", overall_pass=True)]) == {}


class TestProductLimitationRemediations:
    def test_hybrid_local_embeddings_ocr_and_atomic_facts(self, tmp_path):
        # 1. Local semantic embeddings (<4 docs & >=4 docs SVD & empty vocab fallback)
        idx_small = RetrievalIndex([Chunk(document_id="d1", content="MFA enrollment with hardware YubiKey")])
        assert idx_small.search("multi-factor", top_k=1)[0][0].document_id == "d1"
        idx_small.close()

        chunks4 = [
            Chunk(document_id="d1", content="WireGuard VPN disconnects idle remote sessions after 45 minutes"),
            Chunk(document_id="d2", content="Hazardous flammable Class 3 cargo stowage separation rules"),
            Chunk(document_id="d3", content="Annual paid time off and parental leave handbook"),
            Chunk(document_id="d4", content="Supplier purchase orders require dual approval"),
        ]
        idx_svd = RetrievalIndex(chunks4)
        hits = idx_svd.search("disconnects remote session", top_k=2)
        assert hits and hits[0][0].document_id == "d1"
        idx_svd.close()

        idx_punct = RetrievalIndex([Chunk(document_id="d0", content="   ")])
        assert idx_punct._semantic_scores("query") == []
        idx_punct.close()

        # 2. Atomic fact decomposition in EvalGenerator & Judge (including short clauses < 24 and < 28)
        parts = decompose_atomic_facts([
            "Minimum password length is 14 characters long today; passwords never expire unless compromised on host",
            "Must follow this exact short ten word sentence rule right now; ok",
        ])
        assert len(parts) == 3
        sents = EvalGenerator._all_factual_sentences(
            "Exact len is 22 chars. "
            "Passwords require at least 14 characters minimum length; accounts lock after 5 consecutive failed attempts. "
            "Long policy sentence written here with plenty of extra words; ok."
        )
        assert len(sents) >= 2

        # 3. Scanned PDF OCR retaining page citation + fallback when OCR fails
        scan_pdf = tmp_path / "scanned.pdf"
        doc = fitz.open()
        doc.new_page()  # Blank/image page with 0 extractable text
        doc.save(str(scan_pdf))
        doc.close()

        with patch("pytesseract.image_to_string", return_value="Scanned policy page text: Max claim is $500 USD."):
            entry, ocr_chunks = load_pdf(scan_pdf, tmp_path)
            assert entry.parser_status == "success"
            assert ocr_chunks and ocr_chunks[0].page == 1 and ocr_chunks[0].metadata["ocr_used"] is True
            assert any("OCR extracted" in w for w in entry.warnings)

        with patch("pytesseract.image_to_string", side_effect=RuntimeError("tesseract binary missing")):
            entry_no_ocr, no_chunks = load_pdf(scan_pdf, tmp_path)
            assert entry_no_ocr.parser_status == "warning" and no_chunks == []
            assert any("UNREADABLE_SCANNED_PDF" in w for w in entry_no_ocr.warnings)

        # 4. Maritime weather deck must NOT attach public_http_get
        gk = ToolGatekeeper(build_default_registry())
        reqs_mar = RequirementsDocument(
            purpose="Maritime hazardous cargo guide", audience="Officers", tone="Formal",
            scope="Inspect weather deck lashings and IMDG Class 3",
            must_answer_topics=["Weather deck lashing inspection interval"],
        )
        man_mar = SourceManifest(
            docs_root=str(tmp_path),
            documents=[DocumentManifestEntry(file_path="h.md", file_name="h.md", document_type=DocumentType.MARKDOWN, content_hash="abc", file_size_bytes=50)],
        )
        acc, rej = gk.enforce([], reqs_mar, man_mar)
        assert "public_http_get" not in [t.tool_id for t in acc]

        # 5. Corpus cache + concurrent eval execution + provider health UI API (zero secret leak)
        _CORPUS_CACHE.clear()
        for i in range(33):
            d_sub = tmp_path / f"sub_{i}"
            d_sub.mkdir()
            (d_sub / "a.txt").write_text("Policy rule text alpha beta gamma delta.", encoding="utf-8")
            _, _, idx_c = _load_or_build_corpus(d_sub, 256, 32)
            idx_c.close()
        # Hit cache cleanly
        _, _, idx_hit = _load_or_build_corpus(tmp_path / "sub_32", 256, 32)
        idx_hit.close()

        brief_p = tmp_path / "b.txt"
        brief_p.write_text("Answer sub_0 rules.", encoding="utf-8")
        cfg_live = ForgeAIConfig()
        cfg_live.llm.provider = "openai"
        cfg_live.llm.api_key = "sk-live-mock"
        cfg_live.llm.fallback_endpoints = [
            {"name": "bk", "provider": "openai", "project_alias": "p2", "api_key": "sk-bk-mock", "base_url": "https://api.openai.com/v1", "model": "gpt-4o-mini"}
        ]
        es2 = EvalSet(cases=[
            EvalCase(category=EvalCategory.ANSWERABLE, question="Rule 1?", expected_behavior="A"),
            EvalCase(category=EvalCategory.OUT_OF_SCOPE, question="Rule 2?", expected_behavior="R", should_refuse=True),
        ])
        es2.freeze()
        (tmp_path / "run_conc" / "evaluation").mkdir(parents=True, exist_ok=True)
        with patch("forgeai.llm.providers.LLMProvider._get_client_for") as gc_live, \
             patch("forgeai.orchestrator.EvalGenerator.generate", return_value=es2):
            gc_live.return_value.chat.completions.create.return_value = _fake_resp('{"status":"ANSWERED","answer":"Policy rule text [doc_a].","citations":[{"document_id":"doc_a"}],"abstained":false,"confidence":"HIGH"}')
            rm_conc = run_factory(brief_p, tmp_path / "sub_0", tmp_path / "run_conc", interactive=False, max_iterations=0, config=cfg_live, use_tournament=False)
        assert rm_conc.config_snapshot["provider_telemetry"]["providers"]

        client = TestClient(server.app)
        with patch("forgeai.web.server.get_global_provider_manager", return_value=None):
            assert client.get("/api/providers/health?recheck=false").status_code == 200
        rh = client.get("/api/providers/health?recheck=true")
        assert rh.status_code == 200
        body_txt = rh.text
        assert "AQ.Ab8" not in body_txt and "gsk_" not in body_txt and "sk-live-mock" not in body_txt
        assert "providers" in rh.json()
