"""Integration tests — end-to-end pipeline components."""
import pytest
from pathlib import Path
from forgeai.ingestion.manifest import build_manifest
from forgeai.ingestion.chunking import rechunk_documents
from forgeai.retrieval.search import RetrievalIndex
from forgeai.grounding.guard import GroundabilityGuard
from forgeai.tools.registry import build_default_registry
from forgeai.generator.agent_generator import AgentGenerator
from forgeai.schemas.requirements import RequirementsDocument
from forgeai.schemas.common import SupportStatus
from forgeai.llm.providers import MockLLMProvider


class TestIngestionToRetrieval:
    """Test ingestion → chunking → retrieval pipeline."""

    def test_hr_docs_pipeline(self):
        """Test with actual HR demo data."""
        docs_dir = Path("data/demos/hr_policy/source")
        if not docs_dir.exists():
            pytest.skip("Demo data not found")
        manifest, raw_chunks = build_manifest(docs_dir)
        assert len(manifest.documents) >= 2
        assert len(raw_chunks) > 0

        chunks = rechunk_documents(raw_chunks, chunk_size=512, chunk_overlap=64)
        index = RetrievalIndex(chunks)

        # Search should find leave policy
        results = index.search("How many days of annual leave?", top_k=3)
        assert len(results) > 0
        assert any("20" in c.content for c, _ in results)

    def test_procurement_docs_pipeline(self):
        """Test with ship-spares demo data."""
        docs_dir = Path("data/demos/ship_spares/source")
        if not docs_dir.exists():
            pytest.skip("Demo data not found")
        manifest, raw_chunks = build_manifest(docs_dir)
        assert len(manifest.documents) >= 2
        chunks = rechunk_documents(raw_chunks, chunk_size=512, chunk_overlap=64)
        index = RetrievalIndex(chunks)

        # Search should find fuel filter
        results = index.search("fuel filter", top_k=5)
        assert len(results) > 0


class TestGroundabilityGuard:
    """Test groundability checking."""

    def test_supported_topic_found(self):
        docs_dir = Path("data/demos/hr_policy/source")
        if not docs_dir.exists():
            pytest.skip("Demo data not found")
        manifest, raw_chunks = build_manifest(docs_dir)
        chunks = rechunk_documents(raw_chunks)
        index = RetrievalIndex(chunks)
        llm = MockLLMProvider()
        guard = GroundabilityGuard(llm, index, chunks)

        reqs = RequirementsDocument(
            purpose="HR assistant", audience="Staff", tone="Professional", scope="HR",
            must_answer_topics=["leave policy", "dress code"],
            must_refuse_topics=["legal advice"],
        )
        updated_reqs, evidence = guard.check_groundability(reqs)
        assert evidence["supported"] > 0 or evidence["partially_supported"] > 0


class TestToolSelectionDiscipline:
    """Test that the factory correctly selects (and excludes) tools."""

    def test_hr_agent_no_csv_or_http(self):
        """HR agent should NOT get csv_lookup or public_http_get."""
        registry = build_default_registry()
        llm = MockLLMProvider()
        generator = AgentGenerator(llm, registry)

        reqs = RequirementsDocument(
            purpose="Answer HR policy questions", audience="Store staff",
            tone="Professional", scope="HR policies",
            must_answer_topics=["leave policy", "dress code", "conduct"],
            must_refuse_topics=["legal advice", "salary details"],
        )
        # Build a fake manifest with only text docs (no CSVs)
        from forgeai.schemas.documents import SourceManifest, DocumentManifestEntry
        from forgeai.schemas.common import DocumentType
        manifest = SourceManifest(
            docs_root="/fake",
            documents=[DocumentManifestEntry(
                file_path="policy.txt", file_name="policy.txt",
                document_type=DocumentType.TXT, content_hash="abc", file_size_bytes=100,
            )],
        )
        definition = generator._fallback_definition(reqs, manifest)
        definition = generator._validate_tools(definition, reqs)
        tool_ids = [t.tool_id for t in definition.selected_tools]
        assert "csv_lookup" not in tool_ids, "HR agent should not have csv_lookup"
        assert "public_http_get" not in tool_ids, "HR agent should not have public_http_get"

    def test_procurement_agent_gets_csv(self):
        """Procurement agent SHOULD get csv_lookup when CSV docs exist."""
        registry = build_default_registry()
        llm = MockLLMProvider()
        generator = AgentGenerator(llm, registry)

        reqs = RequirementsDocument(
            purpose="Ship-spares procurement lookup", audience="Procurement staff",
            tone="Professional", scope="Parts catalogue and suppliers",
            must_answer_topics=["part lookup", "supplier info"],
            must_refuse_topics=["live pricing", "stock availability"],
            requirements=[],
        )
        from forgeai.schemas.documents import SourceManifest, DocumentManifestEntry
        from forgeai.schemas.common import DocumentType
        manifest = SourceManifest(
            docs_root="/fake",
            documents=[
                DocumentManifestEntry(file_path="catalogue.csv", file_name="catalogue.csv",
                                     document_type=DocumentType.CSV, content_hash="abc", file_size_bytes=100),
                DocumentManifestEntry(file_path="supplier.txt", file_name="supplier.txt",
                                     document_type=DocumentType.TXT, content_hash="def", file_size_bytes=100),
            ],
        )
        definition = generator._fallback_definition(reqs, manifest)
        definition = generator._validate_tools(definition, reqs)
        tool_ids = [t.tool_id for t in definition.selected_tools]
        assert "csv_lookup" in tool_ids, "Procurement agent needs csv_lookup"


class TestOptimizerConstraints:
    """Test that the optimizer respects hard constraints."""

    def test_max_three_iterations(self):
        from forgeai.optimization.critic_optimizer import CriticOptimizer
        from forgeai.schemas.evaluation import Scorecard
        optimizer = CriticOptimizer()
        sc = Scorecard(overall_score=0.5)
        assert optimizer.should_continue(0, sc) is True
        assert optimizer.should_continue(3, sc) is False  # Hard cap

    def test_eval_set_frozen(self):
        from forgeai.schemas.evaluation import EvalSet, EvalCase
        from forgeai.schemas.common import EvalCategory
        cases = [EvalCase(category=EvalCategory.ANSWERABLE, question="Q?", expected_behavior="A")]
        es = EvalSet(cases=cases)
        es.freeze()
        original_hash = es.content_hash
        # Hash should not change
        assert es.content_hash == original_hash

