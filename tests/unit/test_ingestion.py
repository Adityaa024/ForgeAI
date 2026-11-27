"""Unit tests for document ingestion."""
import pytest
from pathlib import Path
from forgeai.schemas.common import DocumentType
from forgeai.ingestion.loaders import detect_document_type, validate_path_safety, load_text, load_csv, _sanitize_content
from forgeai.ingestion.chunking import chunk_text, rechunk_documents
from forgeai.ingestion.manifest import build_manifest
from forgeai.schemas.documents import Chunk


class TestDocumentTypeDetection:
    def test_pdf(self): assert detect_document_type(Path("test.pdf")) == DocumentType.PDF
    def test_csv(self): assert detect_document_type(Path("data.csv")) == DocumentType.CSV
    def test_txt(self): assert detect_document_type(Path("readme.txt")) == DocumentType.TXT
    def test_md(self): assert detect_document_type(Path("notes.md")) == DocumentType.MARKDOWN
    def test_unknown(self): assert detect_document_type(Path("image.png")) == DocumentType.UNKNOWN


class TestPathSafety:
    def test_valid_path(self, tmp_path):
        (tmp_path / "file.txt").touch()
        assert validate_path_safety(tmp_path / "file.txt", tmp_path)

    def test_traversal_blocked(self, tmp_path):
        malicious = tmp_path / ".." / ".." / "etc" / "passwd"
        assert not validate_path_safety(malicious, tmp_path)


class TestTextLoader:
    def test_load_text_file(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("Section 1: Hello\n\nSection 2: World")
        entry, chunks = load_text(f, tmp_path)
        assert entry.parser_status == "success" and len(chunks) > 0

    def test_load_empty_file(self, tmp_path):
        f = tmp_path / "empty.txt"
        f.write_text("")
        _, chunks = load_text(f, tmp_path)
        assert len(chunks) == 0

    def test_load_markdown(self, tmp_path):
        f = tmp_path / "test.md"
        f.write_text("# Header 1\nContent 1\n\n# Header 2\nContent 2")
        entry, chunks = load_text(f, tmp_path)
        assert entry.document_type == DocumentType.MARKDOWN and len(chunks) >= 2


class TestCSVLoader:
    def test_load_csv(self, tmp_path):
        f = tmp_path / "data.csv"
        f.write_text("id,name,value\n1,alpha,100\n2,beta,200\n")
        entry, chunks = load_csv(f, tmp_path)
        assert entry.parser_status == "success" and entry.row_count == 2


class TestSanitization:
    def test_null_bytes_removed(self):
        assert "\x00" not in _sanitize_content("hello\x00world")

    def test_long_content_truncated(self):
        result = _sanitize_content("x" * 200_000)
        assert len(result) < 200_000 and "[TRUNCATED" in result


class TestChunking:
    def test_small_text_single_chunk(self):
        chunks = chunk_text("Hello world", "doc_1", chunk_size=100)
        assert len(chunks) == 1 and chunks[0].document_id == "doc_1"

    def test_large_text_multiple_chunks(self):
        chunks = chunk_text("Word " * 200, "doc_1", chunk_size=100, chunk_overlap=20)
        assert len(chunks) > 1

    def test_chunk_preserves_page(self):
        chunks = chunk_text("Test content", "doc_1", page=5)
        assert chunks[0].page == 5

    def test_rechunk(self):
        raw = [Chunk(document_id="doc_1", content="x " * 500)]
        result = rechunk_documents(raw, chunk_size=100)
        assert len(result) > 1


class TestManifest:
    def test_build_manifest(self, tmp_path):
        (tmp_path / "file1.txt").write_text("Hello World")
        (tmp_path / "file2.csv").write_text("a,b\n1,2\n")
        manifest, chunks = build_manifest(tmp_path)
        assert len(manifest.documents) == 2 and len(chunks) > 0

    def test_empty_dir(self, tmp_path):
        manifest, _ = build_manifest(tmp_path)
        assert len(manifest.documents) == 0

    def test_unsupported_files_skipped(self, tmp_path):
        (tmp_path / "image.png").write_bytes(b"\x89PNG")
        (tmp_path / "good.txt").write_text("Hello")
        manifest, _ = build_manifest(tmp_path)
        assert len(manifest.documents) == 1

    def test_nonexistent_dir(self):
        with pytest.raises(FileNotFoundError):
            build_manifest(Path("/nonexistent/dir"))

