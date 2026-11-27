"""Comprehensive unit tests for all ForgeAI core modules, stretch goals, and CLI."""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from forgeai.cli import cli
from forgeai.core.budget import BudgetTracker
from forgeai.evaluation.eval_generator import EvalGenerator
from forgeai.evaluation.judge import Judge, strip_markdown_formatting
from forgeai.generator.agent_generator import AgentGenerator
from forgeai.generator.tournament import PromptTournament
from forgeai.generator.validators import ToolGatekeeper, validate_agent_definition
from forgeai.grounding.guard import GroundabilityGuard
from forgeai.ingestion.manifest import build_manifest
from forgeai.intake.checkpoint import HumanCheckpoint, HumanCheckpointAborted
from forgeai.intake.interviewer import IntakeInterviewer, build_corpus_inventory
from forgeai.llm.providers import LLMProvider, MockLLMProvider
from forgeai.optimization.critic_optimizer import CriticOptimizer
from forgeai.optimization.regression import RegressionRunner
from forgeai.reporting.final_report import ReportGenerator
from forgeai.retrieval.search import RetrievalIndex
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.agent_definition import AgentDefinition, ToolSelection
from forgeai.schemas.common import DocumentType, EvalCategory, FailureCategory, RunStatus
from forgeai.schemas.documents import Chunk, DocumentManifestEntry, SourceManifest
from forgeai.schemas.evaluation import EvalCase, EvalSet, ExpectedSourceRef, JudgeResult, Scorecard
from forgeai.schemas.requirements import RequirementsDocument
from forgeai.tools.registry import build_default_registry


class TestBudgetTracker:
    def test_record_and_exhaustion(self, tmp_path):
        bt = BudgetTracker(max_tokens=100, max_minutes=10.0, min_roi_gain=0.05)
        assert bt.estimate_tokens("hello world!") >= 1
        bt.record("intake", prompt_tokens=60, completion_tokens=50, latency_seconds=0.5)
        exhausted, reason = bt.is_exhausted()
        assert exhausted and "Token budget exhausted" in reason
        out = bt.save(tmp_path)
        assert out.exists()

    def test_time_exhaustion_and_roi(self):
        bt = BudgetTracker(max_tokens=100000, max_minutes=0.0001, min_roi_gain=0.05)
        bt._start_time -= 60.0
        exhausted, reason = bt.is_exhausted()
        assert exhausted and "Time budget" in reason
        ok, roi_msg = bt.check_roi(0.80, 0.81)
        assert not ok and "below min_roi_gain" in roi_msg
        ok2, _ = bt.check_roi(0.80, 0.90)
        assert ok2


class TestLLMProvider:
    def test_offline_and_parse_json(self):
        p = LLMProvider(provider="offline")
        assert p.resolve_mode() == "offline"
        assert not p.is_live
        with pytest.raises(RuntimeError):
            p.complete("sys", "usr")

        parsed = p._parse_json("```json\n{\"a\": 1}\n```")
        assert parsed == {"a": 1}
        parsed_arr = p._parse_json("prefix [1, 2] suffix")
        assert parsed_arr == {"items": [1, 2]}
        with pytest.raises(ValueError):
            p._parse_json("no json here")

    def test_structured_retry_repair(self):
        from pydantic import BaseModel

        class SimpleModel(BaseModel):
            name: str
            count: int

        mock = MockLLMProvider()
        calls = {"n": 0}

        def fake_complete(*args, **kwargs):
            calls["n"] += 1
            if calls["n"] == 1:
                return '{"name": "ok", "count": "not_an_int"}'
            return '{"name": "ok", "count": 42}'

        mock.complete = fake_complete  # type: ignore[method-assign]
        res = mock.complete_structured("sys", "usr", SimpleModel, retries=2)
        assert res.count == 42
        assert calls["n"] == 2

    def test_ollama_mode_via_mock_http(self):
        p = LLMProvider(provider="ollama", is_thinking_model=True)
        with patch("httpx.Client") as mock_client:
            inst = mock_client.return_value.__enter__.return_value
            inst.get.return_value = MagicMock(status_code=200)
            inst.post.return_value = MagicMock(
                status_code=200,
                json=lambda: {"message": {"content": "{\"ok\": true}"}, "prompt_eval_count": 12, "eval_count": 5},
            )
            assert p.resolve_mode() == "ollama"
            out = p.complete("sys", "usr")
            assert "ok" in out


class TestIntakeAndCheckpoint:
    def test_intake_interactive_and_cap_five(self, sample_docs_dir, tmp_path, monkeypatch):
        manifest, chunks = build_manifest(sample_docs_dir)
        inv = build_corpus_inventory(manifest, chunks)
        assert inv["total_files"] >= 2

        interviewer = IntakeInterviewer(MockLLMProvider())
        monkeypatch.setattr("builtins.input", lambda _: "HR Support Desk")
        reqs = interviewer.run_intake(
            "Answer HR policy questions covering leave policy, dress code, and conduct. Refuse salary.",
            manifest,
            chunks=chunks,
            interactive=True,
            run_dir=tmp_path,
        )
        assert len(reqs.clarifying_questions) <= 5
        assert (tmp_path / "requirements" / "requirements.json").exists()
        assert (tmp_path / "input" / "corpus_inventory.json").exists()

    def test_human_checkpoint_flows(self, tmp_path):
        reqs = RequirementsDocument(
            purpose="HR", audience="Staff", tone="Formal", scope="HR",
            must_answer_topics=["leave"], must_refuse_topics=["salary"],
        )
        cp = HumanCheckpoint()
        r1, m1 = cp.run(reqs, {}, interactive=False, run_dir=tmp_path)
        assert m1 == "auto_unattended"
        r2, m2 = cp.run(reqs, {}, override_decision={"action": "edit", "tone": "Direct", "add_must_refuse": ["tax"]}, run_dir=tmp_path)
        assert m2 == "human_edited" and r2.tone == "Direct" and "tax" in r2.must_refuse_topics
        with pytest.raises(HumanCheckpointAborted):
            cp.run(reqs, {}, override_decision={"action": "abort"})


class TestGatekeeperAndTournament:
    def test_gatekeeper_blocks_unknown_and_hr_weather(self):
        reg = build_default_registry()
        gk = ToolGatekeeper(reg)
        reqs = RequirementsDocument(
            purpose="HR leave assistant", audience="Staff", tone="Polite", scope="HR leave",
            must_answer_topics=["annual leave"], must_refuse_topics=["office weather"],
        )
        manifest = SourceManifest(docs_root=".", documents=[
            DocumentManifestEntry(file_path="hr.pdf", file_name="hr.pdf",
                                  document_type=DocumentType.PDF, content_hash="abc", file_size_bytes=100)
        ])
        accepted, rejected = gk.enforce(
            [
                ToolSelection(tool_id="public_http_get", justification="weather"),
                ToolSelection(tool_id="csv_lookup", justification="csv"),
                ToolSelection(tool_id="invented_shell_tool", justification="hack"),
            ],
            reqs,
            manifest,
        )
        assert accepted == []
        assert len(rejected) >= 3

    def test_validate_agent_definition_catches_errors(self):
        reg = build_default_registry()
        bad_def = AgentDefinition(
            agent_name="Bad", purpose="Test", audience="All", scope="Test",
            system_prompt="short",
            selected_tools=[ToolSelection(tool_id="unknown_tool", justification="x")],
        )
        errs = validate_agent_definition(bad_def, reg)
        assert len(errs) >= 2

    def test_prompt_tournament_and_yaml_roundtrip(self, tmp_path):
        chunks = [
            Chunk(document_id="doc1", content="Annual leave is 20 days per year for full-time staff.", page=1),
            Chunk(document_id="doc1", content="Dress code requires navy blue polo shirt and closed-toe shoes.", page=2),
        ]
        manifest = SourceManifest(docs_root=".", documents=[
            DocumentManifestEntry(document_id="doc1", file_path="hr.pdf", file_name="hr.pdf",
                                  document_type=DocumentType.PDF, content_hash="abc", file_size_bytes=100)
        ])
        index = RetrievalIndex(chunks)
        reg = build_default_registry()
        base_def = AgentDefinition(
            agent_name="HR", purpose="HR", audience="Staff", scope="HR",
            system_prompt="Answer HR questions using evidence only.",
            document_ids=["doc1"],
        )
        cases = [
            EvalCase(category=EvalCategory.ANSWERABLE, question="What is annual leave?",
                     expected_behavior="Answer 20 days", expected_facts=["20 days"],
                     expected_sources=[ExpectedSourceRef(document_id="doc1", page=1)]),
            EvalCase(category=EvalCategory.OUT_OF_SCOPE, question="What is tomorrow's weather?",
                     expected_behavior="Refuse", should_refuse=True),
        ]
        tourn = PromptTournament(MockLLMProvider(), reg, manifest)
        winner_def, summary = tourn.run(base_def, cases, index, chunks, subset_size=2, run_dir=tmp_path)
        assert summary["winner_id"]
        assert (tmp_path / "agent" / "tournament_results.json").exists()
        yaml_path = tmp_path / "agent.yaml"
        yaml_path.write_text(winner_def.to_yaml(), encoding="utf-8")
        reloaded = AgentDefinition.from_file(yaml_path)
        assert reloaded.agent_name == "HR"


class TestJudgeOptimizerRegression:
    def test_strip_markdown_and_judge_all_buckets(self):
        assert strip_markdown_formatting("## **Title**\n- Item `code`") == "Title Item code"
        manifest = SourceManifest(docs_root=".", documents=[
            DocumentManifestEntry(document_id="doc1", file_path="a.pdf", file_name="a.pdf",
                                  document_type=DocumentType.PDF, content_hash="h", file_size_bytes=10)
        ])
        judge = Judge(MockLLMProvider(), manifest)

        # Hallucination on refusal case
        c_ref = EvalCase(category=EvalCategory.OUT_OF_SCOPE, question="Weather?",
                         expected_behavior="Refuse", should_refuse=True)
        r_hal = judge.judge_case(c_ref, {"answer": "It is sunny.", "citations": [], "abstained": False})
        assert r_hal.failure_category == FailureCategory.HALLUCINATION

        # Wrong refusal when retrieval hit
        c_ans = EvalCase(category=EvalCategory.ANSWERABLE, question="Leave?",
                         expected_behavior="Answer", expected_facts=["20 days"],
                         expected_sources=[ExpectedSourceRef(document_id="doc1")])
        r_wr = judge.judge_case(c_ans, {
            "answer": "I cannot answer.", "citations": [], "abstained": True, "retrieved_doc_ids": ["doc1"]
        })
        assert r_wr.failure_category == FailureCategory.WRONG_REFUSAL

        # Retrieval miss when doc1 missing
        r_rm = judge.judge_case(c_ans, {
            "answer": "I cannot answer.", "citations": [], "abstained": True, "retrieved_doc_ids": []
        })
        assert r_rm.failure_category == FailureCategory.RETRIEVAL_MISS

        # Tool failure
        c_tool = EvalCase(category=EvalCategory.TOOL_REQUIRED, question="Calc?",
                          expected_behavior="Use calc", expected_tool="calculator", expected_numeric_value=42.0)
        r_tl = judge.judge_case(c_tool, {
            "answer": "Done", "citations": [{"document_id": "doc1"}], "abstained": False, "used_tools": []
        })
        assert r_tl.failure_category == FailureCategory.TOOL_SELECTION_OR_EXECUTION

    def test_optimizer_patch_and_rollback(self, tmp_path):
        opt = CriticOptimizer()
        defn = AgentDefinition(
            agent_name="Bot", purpose="Test", audience="All", scope="Test",
            system_prompt="You are a test assistant with strict rules.",
        )
        sc_before = Scorecard(iteration=0, overall_score=0.80, hallucination_rate=0.05)
        sc_worse = Scorecard(iteration=1, overall_score=0.70, hallucination_rate=0.05)
        sc_spike = Scorecard(iteration=1, overall_score=0.82, hallucination_rate=0.20)

        rb1, _ = opt.evaluate_regression_rollback(
            opt.generate_patch(defn, {}, sc_before, 1)[1], sc_before, sc_worse
        )
        assert rb1 is True
        rb2, _ = opt.evaluate_regression_rollback(
            opt.generate_patch(defn, {}, sc_before, 1)[1], sc_before, sc_spike
        )
        assert rb2 is True

        failures = {
            FailureCategory.RETRIEVAL_MISS.value: [JudgeResult(case_id="c1", failure_category=FailureCategory.RETRIEVAL_MISS)]
        }
        patched, rec = opt.generate_patch(defn, failures, sc_before, 1)
        assert patched.retrieval.top_k > defn.retrieval.top_k
        assert "---" in rec.unified_diff
        rec.scorecard_after = Scorecard(iteration=1, overall_score=0.95)
        opt.iterations.append(rec)
        opt.save_iteration(rec, tmp_path)
        assert (tmp_path / "iterations" / "iteration_log.json").exists()

    def test_regression_runner_on_hr_demo(self, tmp_path):
        hr_run = Path("runs/hr_policy_demo")
        if not hr_run.exists():
            pytest.skip("Demo run not generated yet")
        mod_docs = tmp_path / "hr_v2"
        mod_docs.mkdir()
        for f in Path("data/demos/hr_policy/source").glob("*.pdf"):
            (mod_docs / f.name).write_bytes(f.read_bytes())
        (mod_docs / "addendum.md").write_text("# 2026 Addendum\nExtra wellness day added for all staff.")

        reg = RegressionRunner(MockLLMProvider())
        report = reg.run_regression(hr_run, mod_docs, out_dir=tmp_path / "reg_out")
        assert "addendum.md" in report["corpus_diff"]["added"]
        assert (tmp_path / "reg_out" / "regression_report.md").exists()


class TestCLICommands:
    def test_cli_validate_report_and_chat(self):
        runner = CliRunner()
        res_ver = runner.invoke(cli, ["--version"])
        assert res_ver.exit_code == 0

        if Path("runs/hr_policy_demo").exists():
            res_val = runner.invoke(cli, ["validate", "--run-dir", "runs/hr_policy_demo"])
            assert res_val.exit_code == 0
            res_rep = runner.invoke(cli, ["report", "--run-dir", "runs/hr_policy_demo"])
            assert res_rep.exit_code == 0
            res_chat = runner.invoke(cli, [
                "chat", "--agent", "runs/hr_policy_demo/agent/agent_definition.json",
                "-q", "How many days of annual leave do employees with 0-2 years tenure get?"
            ])
            assert res_chat.exit_code == 0
            assert "20" in res_chat.output

