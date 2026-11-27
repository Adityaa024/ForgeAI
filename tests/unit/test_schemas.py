"""Unit tests for all Pydantic schemas."""
import json
import pytest
from forgeai.schemas.common import (
    generate_id, content_hash, SupportStatus, FailureCategory, RunStatus, EvalCategory, DocumentType
)
from forgeai.schemas.documents import DocumentManifestEntry, Chunk, SourceManifest
from forgeai.schemas.requirements import ClarifyingQuestion, Requirement, RequirementsDocument
from forgeai.schemas.agent_definition import AgentDefinition, ToolSelection, OutputContract
from forgeai.schemas.evaluation import EvalCase, JudgeResult, Scorecard, EvalSet, DeterministicCheck
from forgeai.schemas.report import FinalReport, RunManifest


class TestCommon:
    def test_generate_id_with_prefix(self):
        id_ = generate_id("test")
        assert id_.startswith("test_")
        assert len(id_) > 5

    def test_generate_id_without_prefix(self):
        id_ = generate_id()
        assert len(id_) == 12

    def test_content_hash_deterministic(self):
        h1 = content_hash("hello world")
        h2 = content_hash("hello world")
        assert h1 == h2 and len(h1) == 64

    def test_content_hash_different(self):
        assert content_hash("hello") != content_hash("world")

    def test_enums(self):
        assert SupportStatus.SUPPORTED.value == "supported"
        assert FailureCategory.RETRIEVAL_MISS.value == "retrieval_miss"
        assert RunStatus.PASS.value == "pass"
        assert EvalCategory.ANSWERABLE.value == "answerable"
        assert DocumentType.PDF.value == "pdf"


class TestDocumentSchemas:
    def test_document_manifest_entry(self):
        entry = DocumentManifestEntry(
            file_path="docs/policy.pdf", file_name="policy.pdf",
            document_type=DocumentType.PDF, content_hash="abc123",
            file_size_bytes=1024, page_count=5,
        )
        assert entry.document_id.startswith("doc_")
        assert entry.parser_status == "success"

    def test_chunk_auto_hash(self):
        chunk = Chunk(document_id="doc_123", content="Hello world")
        assert chunk.content_hash != ""

    def test_manifest_entry_roundtrip(self):
        entry = DocumentManifestEntry(
            file_path="test.pdf", file_name="test.pdf",
            document_type=DocumentType.PDF, content_hash="hash123", file_size_bytes=500,
        )
        restored = DocumentManifestEntry.model_validate_json(entry.model_dump_json())
        assert restored.file_path == entry.file_path


class TestRequirementsSchemas:
    def test_requirements_document_to_markdown(self):
        doc = RequirementsDocument(
            purpose="HR policy assistant", audience="Store staff",
            tone="Professional, friendly", scope="HR policies only",
            must_answer_topics=["Leave policy", "Dress code"],
            must_refuse_topics=["Legal advice", "Salary details"],
        )
        md = doc.to_markdown()
        assert "HR policy assistant" in md
        assert "Leave policy" in md

    def test_requirements_roundtrip(self):
        doc = RequirementsDocument(purpose="Test", audience="Testers", tone="Neutral", scope="Testing")
        restored = RequirementsDocument.model_validate_json(doc.model_dump_json())
        assert restored.purpose == "Test"


class TestAgentDefinition:
    def test_basic_definition(self):
        defn = AgentDefinition(
            agent_name="HR Bot", purpose="Answer HR questions",
            audience="Store staff", scope="HR policies",
            system_prompt="You are an HR assistant...",
        )
        assert defn.schema_version == "1.0"
        assert defn.output_contract.require_citations_on_answer is True

    def test_definition_roundtrip(self):
        defn = AgentDefinition(
            agent_name="Test", purpose="Test", audience="Testers",
            scope="Testing", system_prompt="Test prompt",
        )
        restored = AgentDefinition.model_validate_json(defn.model_dump_json())
        assert restored.agent_name == "Test"


class TestEvaluationSchemas:
    def test_eval_case(self):
        case = EvalCase(
            category=EvalCategory.ANSWERABLE,
            question="What is the leave policy?",
            expected_behavior="Answer with leave details",
            expected_facts=["20 days annual leave"],
        )
        assert case.case_id.startswith("eval_")
        assert not case.should_refuse

    def test_eval_set_freeze(self):
        es = EvalSet(cases=[EvalCase(
            category=EvalCategory.ANSWERABLE, question="Test?", expected_behavior="Answer",
        )])
        assert not es.frozen
        es.freeze()
        assert es.frozen and len(es.content_hash) == 64

    def test_eval_set_hash_deterministic(self):
        cases = [EvalCase(case_id="fixed", category=EvalCategory.ANSWERABLE,
                         question="Test?", expected_behavior="Answer")]
        es1 = EvalSet(cases=cases); es1.freeze()
        es2 = EvalSet(cases=cases); es2.freeze()
        assert es1.content_hash == es2.content_hash

    def test_scorecard(self):
        sc = Scorecard(iteration=0, total_cases=20, total_passed=16, total_failed=4, overall_score=0.80)
        assert sc.overall_score == 0.80


class TestReportSchemas:
    def test_final_report_to_markdown(self):
        report = FinalReport(
            run_id="run_123", agent_name="HR Bot",
            final_status=RunStatus.PASS_WITH_LIMITATIONS, overall_score=0.78,
            remaining_failures=[{"category": "retrieval_miss", "description": "Could not find clause"}],
            failure_explanations="Small corpus limits coverage.",
            known_limitations=["Judge uses same model as agent"],
        )
        md = report.to_markdown()
        assert "HR Bot" in md and "78.0%" in md

    def test_run_manifest(self):
        rm = RunManifest()
        assert rm.final_status == RunStatus.IN_PROGRESS

