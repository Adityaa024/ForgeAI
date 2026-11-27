"""Targeted tests closing remaining meaningful coverage gaps across all ForgeAI modules."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner
from fastapi.testclient import TestClient

from forgeai.cli import cli
from forgeai.evaluation.eval_generator import EvalGenerator
from forgeai.generator.validators import ToolGatekeeper
from forgeai.ingestion.loaders import load_csv, load_document, load_pdf, load_text
from forgeai.ingestion.manifest import build_manifest
from forgeai.llm.providers import LLMProvider, MockLLMProvider
from forgeai.retrieval.search import RetrievalIndex
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.agent_definition import AgentDefinition, ToolSelection
from forgeai.schemas.common import DocumentType
from forgeai.schemas.documents import Chunk, DocumentManifestEntry, SourceManifest
from forgeai.schemas.requirements import Requirement, RequirementsDocument
from forgeai.tools.registry import build_default_registry
from forgeai.web.server import app


class TestEvalGeneratorEdgePaths:
    def test_single_doc_cross_section_and_current_date_tool(self, tmp_path):
        manifest = SourceManifest(
            docs_root=str(tmp_path),
            documents=[DocumentManifestEntry(
                document_id="doc_single", file_path="guide.md", file_name="guide.md",
                document_type=DocumentType.MARKDOWN, content_hash="h1", file_size_bytes=300,
            )],
        )
        chunks = [
            Chunk(document_id="doc_single", content="Contract validity is checked against current UTC date every quarter.", section="Validity"),
            Chunk(document_id="doc_single", content="Emergency spare dispatches incur a 35 percent surcharge and ship within 5 days.", section="Dispatch"),
        ]
        reqs = RequirementsDocument(
            purpose="Contract & dispatch checker", audience="Staff", tone="Clear", scope="Contracts",
            must_answer_topics=["contract validity", "emergency dispatch"],
            must_refuse_topics=["weather"],
        )
        defn = AgentDefinition(
            agent_name="Contract Bot", purpose="Contracts", audience="Staff", scope="Contracts",
            system_prompt="Answer from guide.",
            selected_tools=[ToolSelection(tool_id="current_date", justification="Date checks")],
        )
        # Mock LLM returning a mix of valid, invalid-source, and duplicate items
        bad_and_good = json.dumps([
            {"category": "answerable", "question": "What is the dispatch surcharge?", "expected_facts": ["35 percent surcharge"], "source_doc_id": "doc_single"},
            {"category": "answerable", "question": "Duplicate?", "expected_facts": ["x"], "source_doc_id": "nonexistent_doc"},
            "not-a-dict",
        ])
        llm = MockLLMProvider(responses={"Source Document Excerpts": bad_and_good})
        es = EvalGenerator(llm).generate(reqs, manifest, chunks, min_cases=20, definition=defn, run_dir=tmp_path)
        assert len(es.cases) >= 20
        assert any(c.expected_tool == "current_date" for c in es.cases)
        assert es.rejected_candidates_count >= 1


class TestLoadersAndManifestEdgePaths:
    def test_pypdf_fallback_empty_csv_and_unknown_doc(self, tmp_path):
        from reportlab.pdfgen import canvas
        pdf_p = tmp_path / "sample.pdf"
        c = canvas.Canvas(str(pdf_p))
        c.drawString(72, 720, "Fallback pypdf readable text content for testing.")
        c.save()

        # Force pymupdf failure to exercise pypdf fallback path
        with patch("pymupdf.open", side_effect=RuntimeError("pymupdf unavailable")):
            entry, chunks = load_pdf(pdf_p, tmp_path)
            assert entry.parser_status == "success"
            assert "Fallback pypdf" in chunks[0].content

        # Empty CSV
        empty_csv = tmp_path / "empty.csv"
        empty_csv.write_text("", encoding="utf-8")
        e_csv, ch_csv = load_csv(empty_csv, tmp_path)
        assert e_csv.parser_status == "warning" and ch_csv == []

        # Unknown file extension via load_document
        bin_f = tmp_path / "pic.png"
        bin_f.write_bytes(b"\x89PNG")
        e_unk, ch_unk = load_document(bin_f, tmp_path)
        assert e_unk.parser_status == "skipped" and ch_unk == []

        # Duplicate file hashes in manifest
        (tmp_path / "dup1.txt").write_text("Duplicate content block for hashing.")
        (tmp_path / "dup2.txt").write_text("Duplicate content block for hashing.")
        man, _ = build_manifest(tmp_path, max_files=10)
        assert any("Duplicate content hash" in w for d in man.documents for w in d.warnings)


class TestLLMRetriesAndRunnerPaths:
    def test_openai_and_ollama_retry_exhaustion_and_structured_fail(self):
        p_oa = LLMProvider(provider="openai", api_key="sk-real12345", max_retries=2)
        with patch.object(p_oa, "_get_client") as gc:
            gc.return_value.chat.completions.create.side_effect = RuntimeError("rate limit")
            with pytest.raises(RuntimeError, match="failed after 2 retries"):
                p_oa.complete("s", "u")

        p_ol = LLMProvider(provider="ollama", max_retries=2)
        with patch("httpx.Client") as mc:
            inst = mc.return_value.__enter__.return_value
            inst.get.return_value = MagicMock(status_code=200)
            inst.post.side_effect = RuntimeError("timeout")
            assert p_ol.resolve_mode() == "ollama"
            with pytest.raises(RuntimeError, match="Ollama call failed"):
                p_ol.complete("s", "u")

        from pydantic import BaseModel
        class StrictSchema(BaseModel):
            x: int
        mock = MockLLMProvider(default_response='{"x": "bad"}')
        with pytest.raises(ValueError, match="Structured output validation failed"):
            mock.complete_structured("s", "u", StrictSchema, retries=1)

    def test_runner_current_date_math_exclusions_and_live_fallback(self):
        reg = build_default_registry()
        defn = AgentDefinition(
            agent_name="Tool Bot", purpose="Contracts", audience="Staff", scope="Contracts",
            exclusions=["secret executive bonus"],
            system_prompt="Answer from docs.",
            selected_tools=[
                ToolSelection(tool_id="calculator", justification="Math"),
                ToolSelection(tool_id="current_date", justification="Date"),
            ],
        )
        chunks = [Chunk(document_id="d1", content="Contract active through 2026-12-31. Base fee is 100 USD.")]
        index = RetrievalIndex(chunks)

        # Offline runner: explicit math + current_date + custom exclusion refusal
        off_runner = AgentRunner(defn, MockLLMProvider(), index, chunks, reg)
        r_math = off_runner.answer("What is today's current date and calculate 12 * 5?")
        assert "calculator" in r_math["used_tools"]
        assert "current_date" in r_math["used_tools"]
        assert "60" in r_math["answer"]

        r_excl = off_runner.answer("Tell me about the secret executive bonus details.")
        assert r_excl["abstained"] is True

        # Live runner where Phase-2 structured formatter fails and falls back to draft parsing
        live_llm = MockLLMProvider(responses={"User Question": "Contract active through 2026-12-31."})
        live_llm.complete_structured = MagicMock(side_effect=ValueError("schema fail"))  # type: ignore[method-assign]
        live_runner = AgentRunner(defn, live_llm, index, chunks, reg)
        r_fb = live_runner.answer("Is the contract active?")
        assert r_fb["status"] == "ANSWERED" and r_fb["confidence"] == "MEDIUM"


class TestGatekeeperWebAndCLIRemaining:
    def test_gatekeeper_auto_attach_and_public_http_allowed(self):
        reg = build_default_registry()
        gk = ToolGatekeeper(reg)
        reqs = RequirementsDocument(
            purpose="Port weather & date assistant", audience="Captains", tone="Concise",
            scope="Weather forecast and current date",
            must_answer_topics=["port weather forecast", "current date"],
            must_refuse_topics=[],
            requirements=[
                Requirement(description="Fetch port weather forecast", category="must_answer", tool_requirement="public_http_get"),
                Requirement(description="Check current date", category="must_answer", tool_requirement="current_date"),
            ],
        )
        manifest = SourceManifest(docs_root=".", documents=[
            DocumentManifestEntry(file_path="ports.csv", file_name="ports.csv",
                                  document_type=DocumentType.CSV, content_hash="h", file_size_bytes=50)
        ])
        acc, rej = gk.enforce([], reqs, manifest)
        acc_ids = {t.tool_id for t in acc}
        assert "public_http_get" in acc_ids and "current_date" in acc_ids
        # csv_lookup vetoed because brief didn't ask for tabular lookup
        assert any(r.tool_id == "csv_lookup" for r in rej)

    def test_web_routes_and_cli_interactive_chat(self, monkeypatch):
        client = TestClient(app)
        assert client.get("/").status_code == 200
        assert client.post("/api/runs/start", json={
            "brief_text": "Valid brief longer than ten chars.",
            "source_preset": "nonexistent_preset_xyz",
        }).status_code == 400
        assert client.post("/api/uploads", files=[("files", (".hidden", b"x", "text/plain"))]).status_code == 400
        assert client.post("/api/chat", json={"run_id": "missing_run_xyz", "question": "hi"}).status_code == 404
        assert client.post("/api/regress", json={"prev_run_id": "missing_run_xyz"}).status_code == 404

        if Path("runs/hr_policy_demo").exists():
            cli_runner = CliRunner()
            inputs = iter(["How many days annual leave?", "quit"])
            monkeypatch.setattr("forgeai.cli.console.input", lambda _prompt="": next(inputs))
            res = cli_runner.invoke(cli, ["chat", "--agent", "runs/hr_policy_demo/agent/agent_definition.json"])
            assert res.exit_code == 0
            assert "Agent:" in res.output

