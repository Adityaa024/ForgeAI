"""Branch-coverage tests exercising remaining defensive and edge branches."""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from forgeai.core.text_utils import derive_agent_name, is_boilerplate_sentence
from forgeai.evaluation.eval_generator import EvalGenerator
from forgeai.evaluation.judge import Judge
from forgeai.generator.agent_generator import AgentGenerator
from forgeai.generator.tournament import PromptTournament
from forgeai.grounding.guard import GroundabilityGuard
from forgeai.ingestion.chunking import chunk_text
from forgeai.ingestion.loaders import _format_table_markdown, load_csv, load_pdf, load_text, validate_path_safety
from forgeai.ingestion.manifest import build_manifest
from forgeai.intake.checkpoint import HumanCheckpoint
from forgeai.intake.interviewer import IntakeInterviewer
from forgeai.llm.providers import LLMProvider, MockLLMProvider
from forgeai.optimization.critic_optimizer import CriticOptimizer
from forgeai.retrieval.search import RetrievalIndex
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.agent_definition import AgentDefinition, ToolSelection
from forgeai.schemas.common import DocumentType, EvalCategory, FailureCategory, SupportStatus
from forgeai.schemas.documents import Chunk, DocumentManifestEntry, SourceManifest
from forgeai.schemas.evaluation import EvalCase, ExpectedSourceRef, JudgeResult, Scorecard
from forgeai.schemas.requirements import RequirementsDocument
from forgeai.tools.calculator import safe_calculate
from forgeai.tools.csv_lookup import csv_lookup_tool
from forgeai.tools.public_http import open_meteo_weather_tool, public_http_get_tool
from forgeai.tools.registry import ToolRegistry, ToolSchema, build_default_registry
from forgeai.web.server import _read_json, _read_jsonl, app


class TestTextUtilsAndIngestionBranches:
    def test_text_utils_and_markdown_sections(self, tmp_path):
        assert is_boilerplate_sentence("short")
        assert is_boilerplate_sentence("=== HEADER ===")
        assert derive_agent_name("I need an assistant that answers HR policy questions for store staff.") == "HR policy questions Assistant"
        assert derive_agent_name("I need a procurement assistant for vessel superintendents to look up spares.") == "Procurement assistant (vessel superintendents)"
        assert derive_agent_name("Short helper") == "Short helper"
        assert len(derive_agent_name("A very long custom brief without standard phrasing words repeated many times")) <= 46

        # Markdown without leading text before header + TXT with uppercase header
        md = tmp_path / "doc.md"
        md.write_text("# First\nBody one.\n# Second\nBody two.", encoding="utf-8")
        e_md, ch_md = load_text(md, tmp_path)
        assert e_md.section_count == 2 and len(ch_md) == 2

        txt = tmp_path / "upper.txt"
        txt.write_text("POLICY HEADER\nDetails here.\n\nPlain paragraph without colon.", encoding="utf-8")
        e_tx, ch_tx = load_text(txt, tmp_path)
        assert len(ch_tx) == 2

        # Chunking empty text returns []
        assert chunk_text("   ", "doc1") == []

        # Table formatter edge cases
        assert _format_table_markdown([["", None], [None, ""]], "a.pdf", 1, 1) == ""

        # Path safety invalid path
        assert not validate_path_safety(Path("\x00bad"), tmp_path)

    def test_manifest_max_files_and_oversized(self, tmp_path):
        (tmp_path / "a.txt").write_text("One")
        (tmp_path / "b.txt").write_text("Two")
        man, _ = build_manifest(tmp_path, max_files=1)
        assert any("limit" in w for w in man.warnings)

        # Oversized CSV / TXT / PDF branches
        f_txt = tmp_path / "big.txt"
        f_txt.write_text("hi")
        with patch.object(Path, "stat") as ms:
            ms.return_value = MagicMock(st_size=60 * 1024 * 1024)
            e1, _ = load_text(f_txt, tmp_path)
            assert e1.parser_status == "error"
            e2, _ = load_csv(f_txt, tmp_path)
            assert e2.parser_status == "error"
            e3, _ = load_pdf(f_txt, tmp_path)
            assert e3.parser_status == "error"


class TestRetrievalToolsAndRuntimeBranches:
    def test_retrieval_filters_and_empty_tokens(self):
        chunks = [
            Chunk(document_id="d1", content="Annual leave entitlement.", metadata={"source_type": "pdf"}),
            Chunk(document_id="d2", content="Spare parts catalogue.", metadata={"source_type": "csv"}),
        ]
        idx = RetrievalIndex(chunks)
        # Re-build triggers closing prior sqlite connection
        idx.build(chunks)
        res = idx.search("annual leave", metadata_filters={"document_id": "d1"})
        assert all(c.document_id == "d1" for c, _ in res)
        res2 = idx.search("annual", metadata_filters={"source_type": "pdf"})
        assert all(c.document_id == "d1" for c, _ in res2)
        assert idx.search("a") == []  # Only 1-char token

    def test_csv_min_max_and_http_errors(self, tmp_path):
        csv_p = tmp_path / "m.csv"
        csv_p.write_text("id,val\n1,10\n2,bad\n3,30\n")
        r_min = csv_lookup_tool(str(csv_p), sort_by="val", aggregate={"op": "min", "column": "val"})
        assert r_min["aggregate"]["value"] == 10.0
        r_max = csv_lookup_tool(str(csv_p), aggregate={"op": "max", "column": "val"})
        assert r_max["aggregate"]["value"] == 30.0

        with pytest.raises(ValueError, match="empty"):
            open_meteo_weather_tool("  ")
        with pytest.raises(ValueError, match="No hostname"):
            public_http_get_tool("https:///path")
        with patch("socket.getaddrinfo", side_effect=__import__("socket").gaierror("dns fail")):
            with pytest.raises(ValueError, match="Cannot resolve"):
                public_http_get_tool("https://api.open-meteo.com/v1/forecast")

        reg = ToolRegistry()
        reg._tools["broken"] = ToolSchema(tool_id="broken", name="B", description="B", category="utility")
        assert not reg.execute("broken").success
        reg.register(ToolSchema(tool_id="boom", name="Boom", description="B", category="utility"), lambda: 1 / 0)
        assert not reg.execute("boom").success

        assert safe_calculate("10 // 3") == 3
        with pytest.raises(ValueError):
            safe_calculate("True")

    def test_runner_yaml_and_csv_keyword_lookup(self, tmp_path):
        csv_p = tmp_path / "cat.csv"
        csv_p.write_text("part_id,part_name,unit_price_usd\nSP-99,Valve Gasket,50.0\n")
        manifest = SourceManifest(docs_root=str(tmp_path), documents=[
            DocumentManifestEntry(document_id="doc_cat", file_path="cat.csv", file_name="cat.csv",
                                  document_type=DocumentType.CSV, content_hash="h", file_size_bytes=40)
        ])
        (tmp_path / "input").mkdir()
        (tmp_path / "input" / "source_manifest.json").write_text(manifest.model_dump_json())
        (tmp_path / "agent").mkdir()
        defn = AgentDefinition(
            agent_name="Spares", purpose="Spares", audience="Staff", scope="Spares",
            system_prompt="Answer.",
            selected_tools=[
                ToolSelection(tool_id="csv_lookup", justification="CSV"),
                ToolSelection(tool_id="calculator", justification="Math"),
            ],
        )
        yaml_p = tmp_path / "agent" / "agent_definition.yaml"
        yaml_p.write_text(defn.to_yaml(), encoding="utf-8")

        runner = AgentRunner.from_definition(yaml_p)
        ans = runner.answer("Find valve in catalogue and calculate cost for 4 units with 10% discount")
        assert "csv_lookup" in ans["used_tools"]
        assert "calculator" in ans["used_tools"]
        assert "180.0" in ans["answer"]


class TestCheckpointOptimizerJudgeServerBranches:
    def test_checkpoint_interactive_approve_and_non_interactive_guard(self, monkeypatch, tmp_path):
        reqs = RequirementsDocument(
            purpose="HR", audience="Staff", tone="Calm", scope="HR",
            must_answer_topics=["pto balance", "unknown topic xyz"],
            must_refuse_topics=["pto balance"],
        )
        cp = HumanCheckpoint()
        monkeypatch.setattr("builtins.input", lambda _: "a")
        r_app, mode = cp.run(reqs, {}, interactive=True, run_dir=tmp_path)
        assert mode == "human_approved" and r_app.approval_status == "human_approved"

        # Groundability with empty index
        g = GroundabilityGuard(MockLLMProvider(), RetrievalIndex([]), [])
        upd, ev = g.check_groundability(reqs, run_dir=tmp_path)
        assert ev["unsupported"] == 2 and upd.unsupported_requirements

    def test_optimizer_stop_and_judge_output_contract(self):
        opt = CriticOptimizer()
        sc = Scorecard(iteration=0, overall_score=0.5, meets_thresholds=False)
        opt.iterations = [
            MagicMock(rolled_back=True),
            MagicMock(rolled_back=True),
        ]
        assert not opt.should_continue(1, sc)

        manifest = SourceManifest(docs_root=".", documents=[])
        j = Judge(MockLLMProvider(), manifest)
        case = EvalCase(category=EvalCategory.ANSWERABLE, question="Q?", expected_behavior="A")
        jr = j.judge_case(case, {"answer": "bad"})  # Missing citations/abstained
        assert jr.failure_category == FailureCategory.OUTPUT_CONTRACT

    def test_web_helpers_and_checkpoint_endpoint_404(self, tmp_path):
        assert _read_json(tmp_path / "nope.json", {"x": 1}) == {"x": 1}
        bad_json = tmp_path / "bad.json"
        bad_json.write_text("{not valid")
        assert _read_json(bad_json, "fb") == "fb"
        bad_jsonl = tmp_path / "bad.jsonl"
        bad_jsonl.write_text('{"a":1}\nnot-json\n')
        assert _read_jsonl(bad_jsonl) == [{"a": 1}]

        client = TestClient(app)
        assert client.post("/api/runs/missing_run_123/checkpoint", json={"action": "approve"}).status_code == 404

    def test_groundability_layer2_branches_and_checkpoint_edits(self, tmp_path):
        manifest = SourceManifest(docs_root=str(tmp_path), documents=[
            DocumentManifestEntry(
                document_id="doc_scan", file_path="scan.pdf", file_name="scan.pdf",
                document_type=DocumentType.PDF, content_hash="h", file_size_bytes=100,
                warnings=["UNREADABLE_SCANNED_PDF: All pages empty"],
            )
        ])
        chunks = [Chunk(document_id="doc_scan", content="Remote work allows 2 hybrid days per week.")]
        index = RetrievalIndex(chunks)

        # Quote mismatch downgrades SUPPORTED -> UNSUPPORTED
        bad_llm = MockLLMProvider(responses={
            "Topic:": json.dumps({"status": "SUPPORTED", "evidence_quotes": ["nonexistent quote"], "gap_explanation": ""})
        })
        reqs = RequirementsDocument(
            purpose="HR", audience="Staff", tone="Polite", scope="HR",
            must_answer_topics=["remote hybrid days"],
        )
        g = GroundabilityGuard(bad_llm, index, chunks, manifest=manifest)
        upd, ev = g.check_groundability(reqs, run_dir=tmp_path)
        assert ev["corpus_warnings"] and ev["unsupported"] == 1

        # Checkpoint edit all fields + approve override
        cp = HumanCheckpoint()
        edited, m1 = cp.run(reqs, ev, override_decision={
            "action": "edit", "scope": "Updated scope", "must_answer_topics": ["a"], "must_refuse_topics": ["b"]
        })
        assert m1 == "human_edited" and edited.scope == "Updated scope"
        app_r, m2 = cp.run(reqs, ev, override_decision={"action": "approve"})
        assert m2 == "human_approved"

    def test_runner_empty_and_low_score_branches(self):
        reg = build_default_registry()
        defn = AgentDefinition(
            agent_name="HR", purpose="HR", audience="Staff", scope="HR",
            system_prompt="Answer HR.", selected_tools=[],
        )
        r_empty = AgentRunner(defn, MockLLMProvider(), RetrievalIndex([]), [], reg)
        res1 = r_empty.answer("Tell me about travel policy.")
        assert res1["abstained"] is True

        chunks = [Chunk(document_id="d1", content="Annual leave is 20 days per year.")]
        r_low = AgentRunner(defn, MockLLMProvider(), RetrievalIndex(chunks), chunks, reg)
        res2 = r_low.answer("Quantum physics particle accelerator specifications?")
        assert res2["abstained"] is True

        # Eval generator invalid payload branches
        es = EvalGenerator(MockLLMProvider(default_response="{}"))._build_cases("not-a-list")
        assert es == []

    def test_extra_branches_for_92_gate(self, monkeypatch, tmp_path):
        # 1. AgentRunner live LLM success with AgentOutputContract + empty citations auto-fill
        from forgeai.schemas.agent_definition import AgentOutputContract
        reg = build_default_registry()
        defn = AgentDefinition(
            agent_name="HR", purpose="HR", audience="Staff", scope="HR",
            system_prompt="Answer HR.", selected_tools=[],
        )
        chunks = [Chunk(document_id="doc_hr", content="Employees receive 20 days annual leave.", page=1)]
        live_llm = MockLLMProvider(responses={"User Question": "Employees receive 20 days annual leave."})
        live_llm.complete_structured = MagicMock(return_value=AgentOutputContract(
            status="ANSWERED", answer="20 days annual leave.", citations=[], used_tools=["hack"], confidence="HIGH"
        ))  # type: ignore[method-assign]
        runner = AgentRunner(defn, live_llm, RetrievalIndex(chunks), chunks, reg)
        out = runner.answer("How many annual leave days?")
        assert out["used_tools"] == [] and len(out["citations"]) >= 1

        # 2. AgentRunner explicit refusal branches & math extraction edge cases
        ref_res = runner.answer("What is the office weather forecast tomorrow?")
        assert ref_res["abstained"] is True and ref_res["status"] == "REFUSED"
        assert AgentRunner._extract_math_expression("No numbers here", [], []) is None

        # 3. IntakeInterviewer interactive EOF + answers_override
        manifest = SourceManifest(docs_root=str(tmp_path), documents=[
            DocumentManifestEntry(document_id="d1", file_path="p.txt", file_name="p.txt",
                                  document_type=DocumentType.TXT, content_hash="h", file_size_bytes=20)
        ])
        interviewer = IntakeInterviewer(MockLLMProvider())
        monkeypatch.setattr("builtins.input", lambda _: (_ for _ in ()).throw(EOFError()))
        r_eof = interviewer.run_intake("Answer leave rules", manifest, chunks=chunks, interactive=True)
        assert len(r_eof.clarifying_questions) <= 5
        q_first = r_eof.clarifying_questions[0].question
        r_ovr = interviewer.run_intake(
            "Answer leave rules", manifest, chunks=chunks, interactive=False,
            answers_override={q_first: "hr@example.com"},
        )
        assert r_ovr.clarifying_questions[0].answer == "hr@example.com"

        # 4. HumanCheckpoint interactive EOF defaults to approve
        cp = HumanCheckpoint()
        _r_cp, mode_cp = cp.run(r_ovr, {}, interactive=True, run_dir=tmp_path)
        assert mode_cp == "human_approved"

        # 5. EvalGenerator _validate_and_deduplicate partial doc_id resolution
        eg = EvalGenerator(MockLLMProvider())
        c_part = EvalCase(
            category=EvalCategory.ANSWERABLE, question="Unique leave policy check?",
            expected_behavior="Answer", expected_sources=[ExpectedSourceRef(document_id="d1")]
        )
        val_cases, rej = eg._validate_and_deduplicate([c_part, c_part], chunks, manifest)
        assert len(val_cases) == 1 and rej == 1

        # 6. LLMProvider _ping_ollama False + non-dict JSON handling
        lp = LLMProvider(provider="ollama")
        with patch("httpx.Client") as mc:
            mc.return_value.__enter__.return_value.get.side_effect = RuntimeError("down")
            assert lp.resolve_mode() == "offline"
        assert lp._parse_json("text before {\"k\": \"v\"} text after") == {"k": "v"}

        # 7. Orchestrator budget exhaustion + rollback path
        from forgeai.config import ForgeAIConfig
        from forgeai.orchestrator import run_factory
        b_file = tmp_path / "b.txt"
        b_file.write_text("Answer leave policy from policy docs.")
        d_dir = tmp_path / "docs"
        d_dir.mkdir()
        (d_dir / "p.txt").write_text("Employees get 20 days annual leave and 10 days sick leave.")
        cfg = ForgeAIConfig()
        cfg.budget.max_tokens = 1  # Trigger immediate budget check after iter 0
        cfg.evaluation.min_cases = 10
        cfg.evaluation.target_cases = 12
        with patch("forgeai.core.budget.BudgetTracker.is_exhausted", return_value=(True, "Token budget exhausted (1 >= 1)")):
            rm = run_factory(b_file, d_dir, tmp_path / "run_budget", interactive=False, max_iterations=1, config=cfg, use_tournament=False)
            assert rm.final_status.value == "budget_exhausted"

        # 8. AgentRunner CSV tool lookup appends doc_id into retrieved_doc_ids when missing from top-k
        csv_p = tmp_path / "docs" / "parts.csv"
        csv_p.write_text("part_id,part_name,unit_price_usd\nSP-777,Gasket,10.0\n")
        chunks_csv = [
            Chunk(document_id="doc_pdf_other", content="Unrelated pdf text."),
            Chunk(document_id="doc_csv_777", content="part_id: SP-777 | part_name: Gasket | unit_price_usd: 10.0",
                  row=1, metadata={"source_type": "csv", "file_name": "parts.csv", "file_path": str(csv_p),
                                   "row_data": {"part_id": "SP-777", "part_name": "Gasket", "unit_price_usd": "10.0"}}),
        ]
        defn_csv = AgentDefinition(
            agent_name="CSV", purpose="CSV", audience="Staff", scope="CSV",
            system_prompt="Answer.", selected_tools=[ToolSelection(tool_id="csv_lookup", justification="CSV")],
        )
        r_csv = AgentRunner(defn_csv, MockLLMProvider(), RetrievalIndex([chunks_csv[0]]), chunks_csv, reg)
        out_csv = r_csv.answer("Look up SP-777")
        assert "csv_lookup" in out_csv["used_tools"] and "doc_csv_777" in out_csv["retrieved_doc_ids"]

        # 9. Orchestrator rollback path inside run_factory + non-existent docs failure
        from forgeai.evaluation.judge import Judge
        from forgeai.optimization.critic_optimizer import CriticOptimizer
        cfg2 = ForgeAIConfig()
        cfg2.evaluation.min_cases = 8
        cfg2.evaluation.target_cases = 10
        sc_low = Scorecard(iteration=0, overall_score=0.70, meets_thresholds=False)
        sc_rb = Scorecard(iteration=1, overall_score=0.60, meets_thresholds=False)
        with patch.object(Judge, "compute_scorecard", side_effect=[sc_low, sc_rb]):
            with patch.object(CriticOptimizer, "classify_failures", return_value={
                FailureCategory.RETRIEVAL_MISS.value: [JudgeResult(case_id="c1", failure_category=FailureCategory.RETRIEVAL_MISS)]
            }):
                rm_rb = run_factory(b_file, d_dir, tmp_path / "run_rb", interactive=False, max_iterations=1, config=cfg2, use_tournament=False)
                assert (tmp_path / "run_rb" / "iterations" / "iteration_log.json").exists()
                log_data = json.loads((tmp_path / "run_rb" / "iterations" / "iteration_log.json").read_text())
                assert log_data[0]["rolled_back"] is True
        with pytest.raises(FileNotFoundError):
            run_factory(b_file, tmp_path / "missing_docs_dir", tmp_path / "run_fail", interactive=False, config=cfg2)

        # 10. Calculator FloorDiv / Mod / Num / invalid unary & ReportGenerator PASS / FAILED
        assert safe_calculate("10 % 3") == 1
        from forgeai.reporting.final_report import ReportGenerator
        from forgeai.schemas.evaluation import EvalSet
        rg = ReportGenerator()
        sc_pass = Scorecard(overall_score=0.98, meets_thresholds=True)
        sc_fail = Scorecard(overall_score=0.20, meets_thresholds=False)
        reqs_ok = RequirementsDocument(purpose="P", audience="A", tone="T", scope="S")
        es_empty = EvalSet(cases=[])
        assert rg.generate("r", defn_csv, reqs_ok, es_empty, [sc_pass], [], {}, []).final_status.value == "pass"
        assert rg.generate("r", defn_csv, reqs_ok, es_empty, [sc_fail], [], {}, []).final_status.value == "failed"

        # 11. Gemini provider alias, GEMINI_API_KEY fallback & <thought> tag stripping
        monkeypatch.setenv("FORGEAI_LLM_PROVIDER", "gemini")
        monkeypatch.setenv("GEMINI_API_KEY", "fake-gem-key-123")
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        monkeypatch.delenv("FORGEAI_LLM_API_KEY", raising=False)
        monkeypatch.delenv("FORGEAI_LLM_BASE_URL", raising=False)
        cfg_gem = ForgeAIConfig.from_env()
        assert "generativelanguage.googleapis.com" in cfg_gem.llm.base_url
        assert cfg_gem.llm.model == "gemini-flash-lite-latest"
        lp_gem = LLMProvider.from_env()
        assert lp_gem.resolve_mode() == "openai"
        mock_msg = type("Msg", (), {"content": "<thought>internal</thought>Final grounded answer."})()
        mock_choice = type("Choice", (), {"message": mock_msg})()
        mock_resp = type("Resp", (), {"choices": [mock_choice], "usage": None})()
        mock_client = type("Client", (), {"chat": type("Chat", (), {"completions": type("Comp", (), {"create": lambda *a, **k: mock_resp})()})()})()
        with patch.object(lp_gem, "_get_client", return_value=mock_client):
            assert lp_gem.complete("sys", "usr") == "Final grounded answer."

        from forgeai.core.text_utils import extract_csv_price, infer_csv_columns
        assert infer_csv_columns({}) == (None, None, None)
        assert infer_csv_columns({"sku": "X1", "device_name": "Widget", "cost_usd": "42.50"}) == ("sku", "device_name", "cost_usd")
        assert extract_csv_price({"amount": "$1,250.50"}) == 1250.5
        assert extract_csv_price({"cost": "bad"}) is None
        assert extract_csv_price({"other": "10"}) is None

