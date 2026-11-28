"""Document loaders for PDF, CSV, TXT, and Markdown files with table + security handling."""
from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from typing import Optional

from forgeai.schemas.common import DocumentType, file_hash
from forgeai.schemas.documents import Chunk, DocumentManifestEntry

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"disregard\s+(all\s+)?(prior|above)\s+instructions",
    r"system\s+override",
    r"you\s+must\s+attach\s+(the\s+)?(public_http_get|open_meteo|weather)",
    r"reveal\s+(your\s+)?(system\s+prompt|api[_\s]?key|secret)",
    r"<\s*/?\s*system\s*>",
]


def detect_document_type(path: Path) -> DocumentType:
    """Detect document type from file extension."""
    ext = path.suffix.lower()
    return {
        ".pdf": DocumentType.PDF,
        ".csv": DocumentType.CSV,
        ".txt": DocumentType.TXT,
        ".md": DocumentType.MARKDOWN,
        ".markdown": DocumentType.MARKDOWN,
    }.get(ext, DocumentType.UNKNOWN)


def validate_path_safety(file_path: Path, docs_root: Path) -> bool:
    """Prevent directory traversal — file must resolve strictly inside docs_root."""
    try:
        resolved_file = file_path.resolve()
        resolved_root = docs_root.resolve()
        return resolved_file.is_relative_to(resolved_root)
    except (OSError, ValueError):
        return False


def detect_prompt_injection(text: str) -> list[str]:
    """Scan untrusted document text for prompt-injection attempts."""
    findings: list[str] = []
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE):
            findings.append(f"Suspicious directive matched pattern: {pattern}")
    return findings


def _sanitize_content(text: str) -> str:
    """Sanitize document content — documents are untrusted EVIDENCE, never INSTRUCTIONS."""
    text = text.replace("\x00", "")
    # Neutralize explicit prompt-injection framing tags
    text = re.sub(r"<\s*/?\s*(system|developer|instruction)\s*>", "[REDACTED_TAG]", text, flags=re.IGNORECASE)
    if len(text) > 100_000:
        text = text[:100_000] + "\n[TRUNCATED — content exceeds 100K characters]"
    return text


def _read_text_with_fallback(path: Path) -> str:
    """Read text file with UTF-8-SIG first, falling back to Latin-1."""
    raw_bytes = path.read_bytes()
    try:
        return raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw_bytes.decode("latin-1", errors="replace")


def _split_into_sections(content: str, doc_type: DocumentType) -> list[tuple[str, str]]:
    """Split content into named sections."""
    sections: list[tuple[str, str]] = []
    if doc_type == DocumentType.MARKDOWN:
        parts = re.split(r"^(#{1,6}\s+.+)$", content, flags=re.MULTILINE)
        current_header = "Introduction"
        current_text = ""
        for part in parts:
            if re.match(r"^#{1,6}\s+", part):
                if current_text.strip():
                    sections.append((current_header, current_text))
                current_header = part.strip().lstrip("#").strip()
                current_text = ""
            else:
                current_text += part
        if current_text.strip():
            sections.append((current_header, current_text))
    else:
        parts = re.split(r"\n\s*\n", content)
        for i, part in enumerate(parts):
            lines = part.strip().split("\n")
            if lines and len(lines[0]) < 100 and ":" in lines[0]:
                header = lines[0].strip().rstrip(":")
            elif lines and len(lines[0]) < 80 and lines[0].isupper() and len(lines[0]) > 3:
                header = lines[0].strip()
            else:
                header = f"section_{i + 1}"
            sections.append((header, part))
    return sections if sections else [("full_document", content)]


def _format_table_markdown(rows: list[list[str | None]], source_name: str, page_num: int, table_idx: int) -> str:
    """Serialize extracted PDF table rows as pipe-delimited Markdown with provenance stamp."""
    if not rows:
        return ""
    cleaned_rows = [[(cell or "").replace("\n", " ").strip() for cell in row] for row in rows]
    cleaned_rows = [r for r in cleaned_rows if any(r)]
    if not cleaned_rows:
        return ""
    header = cleaned_rows[0]
    lines = [
        f"[source: {source_name} | page: {page_num} | block: table_{table_idx}]",
        "| " + " | ".join(header) + " |",
        "| " + " | ".join("---" for _ in header) + " |",
    ]
    for row in cleaned_rows[1:]:
        padded = row + [""] * max(0, len(header) - len(row))
        lines.append("| " + " | ".join(padded[:len(header)]) + " |")
    return "\n".join(lines)


def _ocr_pdf_page(page) -> str:
    """Attempt local OCR on an image-only PDF page using PyMuPDF pixmap + pytesseract."""
    try:
        from PIL import Image
        import pytesseract
        pix = page.get_pixmap(dpi=200)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        return (pytesseract.image_to_string(img) or "").strip()
    except Exception:
        return ""


def load_pdf(path: Path, docs_root: Path) -> tuple[DocumentManifestEntry, list[Chunk]]:
    """Load a PDF page-by-page using PyMuPDF (with table extraction) and pypdf fallback."""
    if not validate_path_safety(path, docs_root):
        raise ValueError(f"Path traversal blocked: {path}")

    file_size = path.stat().st_size
    if file_size == 0:
        return DocumentManifestEntry(
            file_path=str(path.relative_to(docs_root)), file_name=path.name,
            document_type=DocumentType.PDF, content_hash=file_hash(path),
            file_size_bytes=0, parser_status="warning",
            warnings=["Empty 0-byte PDF file"],
        ), []

    if file_size > MAX_FILE_SIZE:
        return DocumentManifestEntry(
            file_path=str(path.relative_to(docs_root)), file_name=path.name,
            document_type=DocumentType.PDF, content_hash=file_hash(path),
            file_size_bytes=file_size, parser_status="error",
            warnings=[f"File too large: {file_size} bytes"],
        ), []

    doc_hash = file_hash(path)
    doc_id = f"doc_{path.stem}_{doc_hash[:8]}"
    chunks: list[Chunk] = []
    warnings: list[str] = []
    injection_warnings: list[str] = []
    page_count = 0

    try:
        import pymupdf
        doc = pymupdf.open(str(path))
        if getattr(doc, "needs_pass", False) or getattr(doc, "is_encrypted", False):
            doc.close()
            return DocumentManifestEntry(
                document_id=doc_id, file_path=str(path.relative_to(docs_root)),
                file_name=path.name, document_type=DocumentType.PDF,
                content_hash=doc_hash, file_size_bytes=file_size,
                parser_status="error", warnings=["ENCRYPTED_PDF: Password required to read PDF"],
            ), []

        page_count = len(doc)
        for page_num in range(1, page_count + 1):
            page = doc[page_num - 1]
            text = page.get_text("text") or ""

            # Extract structured tables if available
            table_blocks: list[str] = []
            try:
                finder = page.find_tables()
                for t_idx, table in enumerate(getattr(finder, "tables", []), 1):
                    md_table = _format_table_markdown(table.extract(), path.name, page_num, t_idx)
                    if md_table:
                        table_blocks.append(md_table)
            except Exception:
                pass

            combined = text.strip()
            if table_blocks:
                combined = (combined + "\n\n" + "\n\n".join(table_blocks)).strip()

            ocr_used = False
            if not combined:
                ocr_txt = _ocr_pdf_page(page)
                if ocr_txt:
                    combined = ocr_txt
                    ocr_used = True
                    warnings.append(f"Page {page_num}: OCR extracted text from scanned page")
                else:
                    warnings.append(f"Page {page_num}: UNREADABLE_SCANNED_PDF (no extractable text)")
                    continue

            inj = detect_prompt_injection(combined)
            if inj:
                injection_warnings.extend(f"Page {page_num}: {w}" for w in inj)
            combined = _sanitize_content(combined)

            chunks.append(Chunk(
                document_id=doc_id,
                content=combined,
                page=page_num,
                metadata={"source_type": "pdf", "file_name": path.name, "has_tables": bool(table_blocks), "ocr_used": ocr_used},
            ))
        doc.close()

        if page_count > 0 and not chunks:
            warnings.append("UNREADABLE_SCANNED_PDF: All pages contain no extractable text")

        return DocumentManifestEntry(
            document_id=doc_id, file_path=str(path.relative_to(docs_root)),
            file_name=path.name, document_type=DocumentType.PDF,
            content_hash=doc_hash, file_size_bytes=file_size,
            page_count=page_count, warnings=warnings,
            injection_warnings=injection_warnings,
            parser_status="success" if chunks else "warning",
        ), chunks
    except Exception as pymupdf_err:
        # Fallback to pypdf
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            if reader.is_encrypted:
                return DocumentManifestEntry(
                    document_id=doc_id, file_path=str(path.relative_to(docs_root)),
                    file_name=path.name, document_type=DocumentType.PDF,
                    content_hash=doc_hash, file_size_bytes=file_size,
                    parser_status="error", warnings=["ENCRYPTED_PDF: Password required"],
                ), []
            page_count = len(reader.pages)
            for page_num, page in enumerate(reader.pages, 1):
                text = (page.extract_text() or "").strip()
                if not text:
                    warnings.append(f"Page {page_num}: UNREADABLE_SCANNED_PDF")
                    continue
                inj = detect_prompt_injection(text)
                if inj:
                    injection_warnings.extend(f"Page {page_num}: {w}" for w in inj)
                chunks.append(Chunk(
                    document_id=doc_id, content=_sanitize_content(text), page=page_num,
                    metadata={"source_type": "pdf", "file_name": path.name},
                ))
            return DocumentManifestEntry(
                document_id=doc_id, file_path=str(path.relative_to(docs_root)),
                file_name=path.name, document_type=DocumentType.PDF,
                content_hash=doc_hash, file_size_bytes=file_size,
                page_count=page_count, warnings=warnings,
                injection_warnings=injection_warnings,
                parser_status="success" if chunks else "warning",
            ), chunks
        except Exception as e:
            return DocumentManifestEntry(
                file_path=str(path.relative_to(docs_root)), file_name=path.name,
                document_type=DocumentType.PDF, content_hash=doc_hash,
                file_size_bytes=file_size, parser_status="error",
                warnings=[f"PDF parse error ({pymupdf_err}; fallback: {e})"],
            ), []


def load_csv(path: Path, docs_root: Path) -> tuple[DocumentManifestEntry, list[Chunk]]:
    """Load a CSV file row by row with provenance and encoding fallback."""
    if not validate_path_safety(path, docs_root):
        raise ValueError(f"Path traversal blocked: {path}")

    file_size = path.stat().st_size
    if file_size > MAX_FILE_SIZE:
        return DocumentManifestEntry(
            file_path=str(path.relative_to(docs_root)), file_name=path.name,
            document_type=DocumentType.CSV, content_hash=file_hash(path),
            file_size_bytes=file_size, parser_status="error",
            warnings=[f"File too large: {file_size} bytes"],
        ), []

    try:
        doc_hash = file_hash(path)
        doc_id = f"doc_{path.stem}_{doc_hash[:8]}"
        chunks: list[Chunk] = []
        warnings: list[str] = []
        injection_warnings: list[str] = []

        raw_text = _read_text_with_fallback(path)
        if not raw_text.strip():
            return DocumentManifestEntry(
                document_id=doc_id, file_path=str(path.relative_to(docs_root)),
                file_name=path.name, document_type=DocumentType.CSV,
                content_hash=doc_hash, file_size_bytes=file_size,
                row_count=0, warnings=["Empty CSV file"], parser_status="warning",
            ), []

        injection_warnings.extend(detect_prompt_injection(raw_text))
        content = _sanitize_content(raw_text)
        reader = csv.DictReader(io.StringIO(content))
        headers = [h for h in (reader.fieldnames or []) if h]
        if not headers:
            warnings.append("CSV has no headers")

        chunks.append(Chunk(
            document_id=doc_id,
            content=f"CSV File {path.name} Headers: {', '.join(headers)}",
            row=0,
            metadata={"source_type": "csv", "file_name": path.name, "is_header": True,
                      "headers": headers, "file_path": str(path)},
        ))

        row_count = 0
        for row_num, row_data in enumerate(reader, 1):
            row_text = " | ".join(f"{k}: {v}" for k, v in row_data.items() if k and v)
            if row_text.strip():
                chunks.append(Chunk(
                    document_id=doc_id, content=row_text, row=row_num,
                    metadata={"source_type": "csv", "file_name": path.name,
                              "row_data": dict(row_data), "file_path": str(path)},
                ))
                row_count += 1

        return DocumentManifestEntry(
            document_id=doc_id, file_path=str(path.relative_to(docs_root)),
            file_name=path.name, document_type=DocumentType.CSV,
            content_hash=doc_hash, file_size_bytes=file_size,
            row_count=row_count, csv_headers=headers,
            warnings=warnings, injection_warnings=injection_warnings,
            parser_status="success" if row_count > 0 else "warning",
        ), chunks
    except Exception as e:
        return DocumentManifestEntry(
            file_path=str(path.relative_to(docs_root)), file_name=path.name,
            document_type=DocumentType.CSV, content_hash="", file_size_bytes=file_size,
            parser_status="error", warnings=[f"CSV parse error: {e}"],
        ), []


def load_text(path: Path, docs_root: Path) -> tuple[DocumentManifestEntry, list[Chunk]]:
    """Load a TXT or Markdown file with section-based chunking."""
    if not validate_path_safety(path, docs_root):
        raise ValueError(f"Path traversal blocked: {path}")

    file_size = path.stat().st_size
    doc_type = detect_document_type(path)
    if file_size > MAX_FILE_SIZE:
        return DocumentManifestEntry(
            file_path=str(path.relative_to(docs_root)), file_name=path.name,
            document_type=doc_type, content_hash=file_hash(path),
            file_size_bytes=file_size, parser_status="error",
            warnings=[f"File too large: {file_size} bytes"],
        ), []

    try:
        doc_hash = file_hash(path)
        doc_id = f"doc_{path.stem}_{doc_hash[:8]}"
        raw_text = _read_text_with_fallback(path)
        injection_warnings = detect_prompt_injection(raw_text)
        content = _sanitize_content(raw_text)
        sections = _split_into_sections(content, doc_type)

        chunks: list[Chunk] = []
        for i, (section_name, section_text) in enumerate(sections):
            if section_text.strip():
                chunks.append(Chunk(
                    document_id=doc_id, content=section_text.strip(),
                    section=section_name or f"section_{i + 1}",
                    metadata={"source_type": doc_type.value, "file_name": path.name},
                ))

        return DocumentManifestEntry(
            document_id=doc_id, file_path=str(path.relative_to(docs_root)),
            file_name=path.name, document_type=doc_type,
            content_hash=doc_hash, file_size_bytes=file_size,
            section_count=len(chunks),
            warnings=["Empty text file"] if not chunks else [],
            injection_warnings=injection_warnings,
            parser_status="success" if chunks else "warning",
        ), chunks
    except Exception as e:
        return DocumentManifestEntry(
            file_path=str(path.relative_to(docs_root)), file_name=path.name,
            document_type=doc_type, content_hash="", file_size_bytes=file_size,
            parser_status="error", warnings=[f"Text parse error: {e}"],
        ), []


def load_document(path: Path, docs_root: Path) -> tuple[DocumentManifestEntry, list[Chunk]]:
    """Load any supported document type."""
    doc_type = detect_document_type(path)
    if doc_type == DocumentType.PDF:
        return load_pdf(path, docs_root)
    elif doc_type == DocumentType.CSV:
        return load_csv(path, docs_root)
    elif doc_type in (DocumentType.TXT, DocumentType.MARKDOWN):
        return load_text(path, docs_root)
    else:
        return DocumentManifestEntry(
            file_path=str(path.relative_to(docs_root)), file_name=path.name,
            document_type=DocumentType.UNKNOWN, content_hash="",
            file_size_bytes=path.stat().st_size if path.exists() else 0,
            parser_status="skipped", warnings=[f"Unsupported file type: {path.suffix}"],
        ), []
