"""Deep unit tests targeting ~95%+ meaningful coverage across all ForgeAI modules."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from forgeai.cli import cli
from forgeai.evaluation.eval_generator import EvalGenerator
from forgeai.evaluation.judge import Judge
from forgeai.generator.agent_generator import AgentGenerator
from forgeai.generator.tournament import PromptTournament
from forgeai.grounding.guard import GroundabilityGuard
from forgeai.ingestion.loaders import _format_table_markdown, load_csv, load_pdf, load_text
from forgeai.intake.checkpoint import HumanCheckpoint, HumanCheckpointAborted
from forgeai.intake.interviewer import IntakeInterviewer
from forgeai.llm.providers import LLMProvider, MockLLMProvider
from forgeai.optimization.critic_optimizer import CriticOptimizer
from forgeai.reporting.final_report import ReportGenerator
from forgeai.retrieval.search import RetrievalIndex
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.runtime.output_validator import validate_agent_response
from forgeai.schemas.agent_definition import AgentDefinition, ToolSelection
from forgeai.schemas.common import DocumentType, EvalCategory, FailureCategory, RunStatus
from forgeai.schemas.documents import Chunk, DocumentManifestEntry, SourceManifest
from forgeai.schemas.evaluation import EvalCase, EvalSet, ExpectedSourceRef, JudgeResult, Scorecard
from forgeai.schemas.requirements import RequirementsDocument
from forgeai.tools.calculator import safe_calculate
from forgeai.tools.csv_lookup import csv_lookup_tool
from forgeai.tools.current_date import current_date_tool
from forgeai.tools.public_http import open_meteo_weather_tool, public_http_get_tool
from forgeai.tools.registry import build_default_registry


class TestToolsDeepCoverage:
    def test_csv_sorting_aggregation_and_latin1(self, tmp_path):
        csv_p = tmp_path / "parts.csv"
        csv_p.write_bytes(
            "part_id,name,price\nP1,Valve,30.5\nP2,Pump,120.0\nP3,Seal,15.0\n".encode("latin-1")
        )
        res_sum = csv_lookup_tool(str(csv_p), sort_by="price", sort_desc=True, aggregate={"op": "sum", "column": "price"})
        assert res_sum["rows"][0]["part_id"] == "P2"
        assert res_sum["aggregate"]["value"] == 165.5

        res_cnt = csv_lookup_tool(str(csv_p), aggregate={"op": "count"})
        assert res_cnt["aggregate"]["value"] == 3

        res_avg = csv_lookup_tool(str(csv_p), aggregate={"op": "avg", "column": "price"})
        assert res_avg["aggregate"]["value"] == pytest.approx(55.1667, rel=0.01)

        bad_txt = tmp_path / "bad.txt"
        bad_txt.write_text("not csv")
        with pytest.raises(ValueError):
            csv_lookup_tool(str(bad_txt))

    def test_current_date_timezones(self):
        ny = current_date_tool("America/New_York")
        assert ny["timezone"] == "America/New_York"
        fb = current_date_tool("Invalid/Zone_XYZ")
        assert fb["timezone"] == "UTC"

    def test_public_http_and_open_meteo_mocked(self):
        fake_addr = [(2, 1, 6, "", ("93.184.216.34", 0))]
        with patch("socket.getaddrinfo", return_value=fake_addr), patch("httpx.Client") as mc:
            inst = mc.return_value.__enter__.return_value
            inst.get.side_effect = [
                MagicMock(status_code=200, text='{"results": [{"name": "Oslo", "country": "Norway", "latitude": 59.9, "longitude": 10.7}]}', url="https://geocoding-api.open-meteo.com/v1/search"),
                MagicMock(status_code=200, text='{"current": {"temperature_2m": 8.5, "wind_speed_10m": 12.0}}', url="https://api.open-meteo.com/v1/forecast"),
            ]
            w = open_meteo_weather_tool("Oslo")
            assert w["city"] == "Oslo"
            # Cached second call
            w2 = open_meteo_weather_tool("Oslo")
            assert w2 == w

        with patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("127.0.0.1", 0))]):
            with pytest.raises(ValueError, match="private/loopback"):
                public_http_get_tool("https://api.open-meteo.com/v1/forecast")

    def test_calculator_unary_and_edge_cases(self):
        assert safe_calculate("+5 - (-3)") == 8.0
        assert safe_calculate("round(3.14159, 2)") == 3.14
        with pytest.raises(ValueError):
            safe_calculate("unknown_var + 1")
        with pytest.raises(ValueError):
            safe_calculate("unknown_fn(1)")
        with pytest.raises(ValueError):
            safe_calculate("2 + ")


class TestLLMAndLoadersDeepCoverage:
    def test_llm_resolve_modes_and_openai_mock(self):
        p_auto = LLMProvider(provider="auto", api_key="sk-live-realkey123")
        assert p_auto.resolve_mode() == "openai"
        assert p_auto.is_live

        with patch.object(p_auto, "_get_client") as gc:
            msg = SimpleNamespace(content="hello")
            choice = SimpleNamespace(message=msg)
            usage = SimpleNamespace(prompt_tokens=15, completion_tokens=7)
            gc.return_value.chat.completions.create.return_value = SimpleNamespace(choices=[choice], usage=usage)
            out = p_auto.complete("sys", "usr", json_schema={"type": "object"})
            assert out == "hello"
            assert p_auto.budget.total_tokens == 22

        p_auto_fail = LLMProvider(provider="openai", api_key="")
        assert p_auto_fail.resolve_mode() == "offline"

    def test_loaders_tables_scanned_and_encrypted(self, tmp_path):
        md_tbl = _format_table_markdown([["Col1", "Col2"], ["A", "1"]], "doc.pdf", 1, 1)
        assert "| Col1 | Col2 |" in md_tbl
        assert _format_table_markdown([], "doc.pdf", 1, 1) == ""

        # Scanned blank PDF via reportlab empty page
        from reportlab.pdfgen import canvas
        blank_pdf = tmp_path / "scanned.pdf"
        c = canvas.Canvas(str(blank_pdf))
        c.showPage()
        c.save()
        entry, chunks = load_pdf(blank_pdf, tmp_path)
        assert chunks == []
        assert any("UNREADABLE_SCANNED_PDF" in w for w in entry.warnings)

        # Encrypted PDF mocked via pymupdf
        fake_pdf = tmp_path / "locked.pdf"
        fake_pdf.write_bytes(b"%PDF-1.4 dummy")
        with patch("pymupdf.open") as mo:
            mo.return_value.needs_pass = True
            mo.return_value.is_encrypted = True
            e_enc, _ = load_pdf(fake_pdf, tmp_path)
            assert any("ENCRYPTED_PDF" in w for w in e_enc.warnings)


class TestLiveModePathsAndOptimizerBranches:
    def test_live_intake_groundability_generator_eval_judge_runner(self, tmp_path):
        manifest = SourceManifest(docs_root=str(tmp_path), documents=[
            DocumentManifestEntry(document_id="doc_hr_1", file_path="hr.pdf", file_name="hr.pdf",
                                  document_type=DocumentType.PDF, content_hash="abc", file_size_bytes=200, page_count=2)
        ])
        chunks = [
            Chunk(document_id="doc_hr_1", content="Employees receive 20 days annual leave and $500 ergonomic stipend.", page=1),
            Chunk(document_id="doc_hr_1", content="Business travel hotel cap is $210 domestic and $320 international.", page=2),
        ]
        index = RetrievalIndex(chunks)
        reg = build_default_registry()

        # Live mocked LLM returning JSON for intake, groundability, generation, evals, runner, judge
        responses = {
            "Corpus Inventory": json.dumps({
                "purpose": "HR Policy Bot",
                "audience": "Store staff",
                "tone": "Clear",
                "scope": "Leave and travel",
                "exclusions": ["weather"],
                "must_answer_topics": ["annual leave"],
                "must_refuse_topics": ["weather"],
                "requirements": [{"description": "Answer annual leave", "category": "must_answer", "priority": "high"}],
                "assumptions": ["English only"],
                "clarifying_questions": [{"question": "Escalation email?", "priority": 1, "assumption_if_unanswered": "hr@example.com"}],
            }),
            "Topic:": json.dumps({"status": "SUPPORTED", "evidence_quotes": ["20 days annual leave"], "gap_explanation": ""}),
            "Available Tools": json.dumps({
                "agent_name": "HR Bot",
                "purpose": "HR Policy Bot",
                "audience": "Store staff",
                "scope": "Leave and travel",
                "exclusions": ["weather"],
                "system_prompt": "You are HR Bot. Answer ONLY from evidence and cite doc_hr_1.",
                "selected_tools": [{"tool_id": "public_http_get", "justification": "weather"}],  # Gatekeeper must veto!
                "retrieval": {"method": "hybrid", "top_k": 3},
            }),
            "Source Document Excerpts": json.dumps([
                {
                    "category": "answerable",
                    "question": "How many annual leave days?",
                    "expected_behavior": "Answer 20 days",
                    "expected_facts": ["20 days annual leave"],
                    "source_doc_id": "doc_hr_1",
                    "source_page": 1,
                }
            ]),
            "User Question": "Employees receive 20 days annual leave [doc_hr_1 p.1].",
            "Format the draft": json.dumps({
                "status": "ANSWERED",
                "answer": "Employees receive 20 days annual leave.",
                "citations": [{"document_id": "doc_hr_1", "page": 1}],
                "used_tools": ["public_http_get"],  # Runtime must override with []!
                "confidence": "HIGH",
                "abstained": False,
            }),
            "Plain-text Agent Answer": json.dumps({
                "reasoning": "Matches doc_hr_1 fact.",
                "supported_facts": ["SUPPORTED"],
                "unsupported_claims_present": False,
            }),
            "Candidate 1": json.dumps({"winner": "1"}),
        }
        llm = MockLLMProvider(responses=responses)

        reqs = IntakeInterviewer(llm).run_intake("HR brief", manifest, chunks=chunks, interactive=False, run_dir=tmp_path)
        reqs, ev = GroundabilityGuard(llm, index, chunks, manifest=manifest).check_groundability(reqs, tmp_path)
        assert ev["supported"] == 1

        defn = AgentGenerator(llm, reg).generate(reqs, manifest, tmp_path)
        assert defn.selected_tools == []  # Gatekeeper vetoed public_http_get!

        eval_set = EvalGenerator(llm).generate(reqs, manifest, chunks, min_cases=20, definition=defn, run_dir=tmp_path)
        assert len(eval_set.cases) >= 20

        runner = AgentRunner(defn, llm, index, chunks, reg)
        ans = runner.answer("How many annual leave days?")
        assert ans["used_tools"] == []  # Deterministic truth override!

        jr = Judge(llm, manifest, judge_model="other-judge-model").judge_case(eval_set.cases[0], ans)
        assert jr.judge_independent is True

        # Pairwise tournament with live mock
        tourn = PromptTournament(llm, reg, manifest)
        _w_def, t_sum = tourn.run(defn, eval_set.cases[:4], index, chunks, subset_size=2, run_dir=tmp_path)
        assert t_sum["winner_id"]

    def test_optimizer_all_patch_categories_and_checkpoint_interactive(self, monkeypatch, tmp_path):
        opt = CriticOptimizer()
        defn = AgentDefinition(agent_name="Bot", purpose="P", audience="A", scope="S", system_prompt="Base prompt.")
        sc = Scorecard(iteration=0, overall_score=0.5)
        for cat in [
            FailureCategory.WRONG_REFUSAL,
            FailureCategory.HALLUCINATION,
            FailureCategory.TOOL_SELECTION_OR_EXECUTION,
            FailureCategory.PROMPT_DEFECT,
            FailureCategory.JUDGE_UNCERTAIN,
        ]:
            patched, rec = opt.generate_patch(defn, {cat.value: [JudgeResult(case_id="c1", failure_category=cat)]}, sc, 1)
            assert patched.version == 2
            assert rec.fields_changed

        # Interactive checkpoint approve/edit/abort
        reqs = RequirementsDocument(purpose="P", audience="A", tone="Neutral", scope="S")
        cp = HumanCheckpoint()
        answers = iter(["e", "Strict Tone", "extra_topic"])
        monkeypatch.setattr("builtins.input", lambda _: next(answers))
        edited, mode = cp.run(reqs, {}, interactive=True, run_dir=tmp_path)
        assert mode == "human_edited" and edited.tone == "Strict Tone"

        monkeypatch.setattr("builtins.input", lambda _: "x")
        with pytest.raises(HumanCheckpointAborted):
            cp.run(reqs, {}, interactive=True)

    def test_cli_run_and_error_exits(self, tmp_path):
        runner = CliRunner()
        brief = tmp_path / "b.txt"
        brief.write_text("Answer HR leave rules from policy docs.")
        docs = tmp_path / "docs"
        docs.mkdir()
        (docs / "leave.txt").write_text("Leave Policy: Full-time staff receive 20 days annual leave per calendar year.")
        out = tmp_path / "run_out"

        res = runner.invoke(cli, ["run", "-b", str(brief), "-d", str(docs), "-r", str(out), "--unattended", "--max-iterations", "1"])
        assert res.exit_code == 0
        assert (out / "report" / "final_report.json").exists()

        # Missing report / missing validation artifact
        empty_run = tmp_path / "empty_run"
        empty_run.mkdir()
        assert runner.invoke(cli, ["report", "-r", str(empty_run)]).exit_code != 0
        assert runner.invoke(cli, ["validate", "-r", str(empty_run)]).exit_code != 0

        # Output validator edge cases
        ok, errs = validate_agent_response({"answer": "", "citations": "bad", "abstained": False})
        assert not ok and len(errs) >= 2

        # CLI regress
        if Path("runs/hr_policy_demo").exists():
            mod_docs = tmp_path / "hr_mod"
            mod_docs.mkdir()
            for f in Path("data/demos/hr_policy/source").glob("*.pdf"):
                (mod_docs / f.name).write_bytes(f.read_bytes())
            (mod_docs / "note.md").write_text("# Note\nNew remote hours 09:00-16:00.")
            res_reg = runner.invoke(cli, ["regress", "--prev-run", "runs/hr_policy_demo", "--new-docs", str(mod_docs), "--out", str(tmp_path / "reg")])
            assert res_reg.exit_code == 0

    def test_reporting_statuses_registry_schemas_and_runner_errors(self, tmp_path):
        reg = build_default_registry()
        fn_schemas = reg.get_function_schemas(["csv_lookup", "calculator"])
        assert len(fn_schemas) == 2

        rep_gen = ReportGenerator()
        defn = AgentDefinition(agent_name="Bot", purpose="P", audience="A", scope="S", system_prompt="Prompt.")
        reqs = RequirementsDocument(purpose="P", audience="A", tone="T", scope="S", unsupported_requirements=["gap"])
        es = EvalSet(cases=[EvalCase(category=EvalCategory.ANSWERABLE, question="Q", expected_behavior="A")])
        es.freeze()
        for sc, expected_st in [
            (Scorecard(overall_score=0.95, meets_thresholds=True), RunStatus.PASS_WITH_LIMITATIONS),
            (Scorecard(overall_score=0.40, meets_thresholds=False), RunStatus.NEEDS_SCOPE_CHANGE),
            (Scorecard(overall_score=0.95, meets_thresholds=True), RunStatus.BUDGET_EXHAUSTED),
        ]:
            early = "Token budget exhausted" if expected_st == RunStatus.BUDGET_EXHAUSTED else None
            r = rep_gen.generate("run1", defn, reqs, es, [sc], [], {}, [
                {"case_id": "c1", "category": "retrieval_miss", "description": "miss"},
                {"case_id": "c2", "category": "wrong_refusal", "description": "wr"},
                {"case_id": "c3", "category": "hallucination", "description": "hal"},
                {"case_id": "c4", "category": "output_contract", "description": "oc"},
                {"case_id": "c5", "category": "prompt_defect", "description": "pd"},
            ], early_stop_reason=early)
            assert r.final_status == expected_st
            assert "Root-Cause Autopsy" in r.to_markdown()

        # AgentRunner live LLM failure graceful handling
        failing_llm = MockLLMProvider(responses={"anything": "ok"})
        failing_llm.complete = MagicMock(side_effect=RuntimeError("boom"))  # type: ignore[method-assign]
        runner = AgentRunner(
            defn, failing_llm,
            RetrievalIndex([Chunk(document_id="d1", content="Annual leave is 20 days per year.")]),
            [], reg,
        )
        ans = runner.answer("What is annual leave?")
        assert ans["abstained"] is True and "LLM call failed" in ans["abstention_reason"]

