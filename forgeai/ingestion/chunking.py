"""Document-aware chunking with provenance preservation."""
from __future__ import annotations

from forgeai.schemas.documents import Chunk


def chunk_text(
    text: str,
    document_id: str,
    chunk_size: int = 512,
    chunk_overlap: int = 64,
    page: int | None = None,
    row: int | None = None,
    section: str | None = None,
    metadata: dict | None = None,
) -> list[Chunk]:
    """Split text into overlapping chunks while preserving provenance."""
    if not text or not text.strip():
        return []
    metadata = metadata or {}
    if len(text) <= chunk_size:
        return [Chunk(
            document_id=document_id, content=text, page=page, row=row,
            section=section, start_char=0, end_char=len(text), metadata=metadata,
        )]
    chunks: list[Chunk] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            search_start = end - chunk_size // 5
            best_break = -1
            for sep in ["\n\n", ".\n", ". ", "\n"]:
                pos = text.rfind(sep, search_start, end)
                if pos > best_break:
                    best_break = pos + len(sep)
            if best_break > search_start:
                end = best_break
        chunk_content = text[start:end].strip()
        if chunk_content:
            chunks.append(Chunk(
                document_id=document_id, content=chunk_content, page=page,
                row=row, section=section, start_char=start, end_char=end,
                metadata=metadata,
            ))
        start = end - chunk_overlap if end < len(text) else len(text)
    return chunks


def rechunk_documents(
    raw_chunks: list[Chunk],
    chunk_size: int = 512,
    chunk_overlap: int = 64,
) -> list[Chunk]:
    """Re-chunk a list of raw chunks to consistent size, preserving provenance."""
    result: list[Chunk] = []
    for raw in raw_chunks:
        if len(raw.content) <= chunk_size:
            result.append(raw)
        else:
            sub = chunk_text(
                raw.content, raw.document_id, chunk_size, chunk_overlap,
                raw.page, raw.row, raw.section, raw.metadata,
            )
            result.extend(sub)
    return result

