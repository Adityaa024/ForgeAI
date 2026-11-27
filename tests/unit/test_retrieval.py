"""Unit tests for retrieval engine."""
import pytest
from forgeai.retrieval.search import RetrievalIndex
from forgeai.schemas.documents import Chunk


class TestRetrievalIndex:
    @pytest.fixture
    def sample_chunks(self):
        return [
            Chunk(document_id="doc1", content="Annual leave policy entitles employees to 20 days paid leave per year.", page=1),
            Chunk(document_id="doc1", content="Dress code requires navy blue polo shirt and black trousers.", page=2),
            Chunk(document_id="doc1", content="Smoking is only permitted in designated outdoor areas during breaks.", page=3),
            Chunk(document_id="doc2", content="Employee discount of 25 percent on all retail products.", page=1),
            Chunk(document_id="doc2", content="Pension scheme auto-enrollment after 3 months of service.", page=2),
        ]

    def test_build_and_search(self, sample_chunks):
        index = RetrievalIndex(sample_chunks)
        results = index.search("How many days of annual leave?")
        assert len(results) > 0
        # First result should be the leave policy chunk
        assert "leave" in results[0][0].content.lower()

    def test_search_relevance(self, sample_chunks):
        index = RetrievalIndex(sample_chunks)
        results = index.search("What is the dress code?")
        assert len(results) > 0
        assert "dress" in results[0][0].content.lower() or "polo" in results[0][0].content.lower()

    def test_search_empty_index(self):
        index = RetrievalIndex([])
        results = index.search("anything")
        assert len(results) == 0

    def test_search_empty_query(self, sample_chunks):
        index = RetrievalIndex(sample_chunks)
        results = index.search("")
        assert len(results) == 0

    def test_top_k(self, sample_chunks):
        index = RetrievalIndex(sample_chunks)
        results = index.search("policy", top_k=2)
        assert len(results) <= 2

    def test_provenance_preserved(self, sample_chunks):
        index = RetrievalIndex(sample_chunks)
        results = index.search("leave")
        for chunk, score in results:
            assert chunk.document_id.startswith("doc")
            assert chunk.page is not None

