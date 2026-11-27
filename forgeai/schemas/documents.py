"""Document and ingestion schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator

from .common import DocumentType, content_hash, generate_id, utc_now


class DocumentManifestEntry(BaseModel):
    """Metadata for one ingested source document."""
    document_id: str = Field(default_factory=lambda: generate_id("doc"))
    file_path: str = Field(description="Relative path from docs root")
    file_name: str
    document_type: DocumentType
    content_hash: str = Field(description="SHA-256 of raw file bytes")
    file_size_bytes: int
    parser_status: str = Field(default="success", description="success, warning, error, skipped")
    warnings: list[str] = Field(default_factory=list)
    injection_warnings: list[str] = Field(default_factory=list)
    page_count: Optional[int] = None
    row_count: Optional[int] = None
    section_count: Optional[int] = None
    csv_headers: list[str] = Field(default_factory=list)
    ingestion_time: datetime = Field(default_factory=utc_now)


class Chunk(BaseModel):
    """A provenance-preserving text chunk."""
    chunk_id: str = Field(default_factory=lambda: generate_id("chk"))
    document_id: str
    content: str
    content_hash: str = Field(default="")
    page: Optional[int] = None
    row: Optional[int] = None
    section: Optional[str] = None
    start_char: Optional[int] = None
    end_char: Optional[int] = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("section", mode="before")
    @classmethod
    def empty_str_to_none(cls, v: Any) -> Any:
        return None if isinstance(v, str) and not v.strip() else v

    def model_post_init(self, __context: Any) -> None:
        if not self.content_hash:
            self.content_hash = content_hash(self.content)


class SourceManifest(BaseModel):
    """Complete manifest of ingested source documents."""
    manifest_id: str = Field(default_factory=lambda: generate_id("manifest"))
    docs_root: str
    documents: list[DocumentManifestEntry] = Field(default_factory=list)
    total_chunks: int = 0
    created_at: datetime = Field(default_factory=utc_now)
    warnings: list[str] = Field(default_factory=list)
