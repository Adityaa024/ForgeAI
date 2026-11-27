"""Source manifest builder — inventories all documents in a folder."""
from __future__ import annotations

import os
from pathlib import Path

from forgeai.ingestion.loaders import load_document, validate_path_safety
from forgeai.schemas.documents import Chunk, SourceManifest

SUPPORTED_EXTENSIONS = {".pdf", ".csv", ".txt", ".md", ".markdown"}


def build_manifest(
    docs_dir: Path,
    max_files: int = 100,
) -> tuple[SourceManifest, list[Chunk]]:
    """Build a complete source manifest and extract all chunks from a docs folder."""
    docs_dir = Path(docs_dir).resolve()
    if not docs_dir.exists():
        raise FileNotFoundError(f"Documents directory not found: {docs_dir}")
    if not docs_dir.is_dir():
        raise ValueError(f"Not a directory: {docs_dir}")

    manifest = SourceManifest(docs_root=str(docs_dir))
    all_chunks: list[Chunk] = []
    seen_hashes: dict[str, str] = {}
    file_count = 0

    for root, _dirs, files in os.walk(docs_dir):
        for fname in sorted(files):
            if file_count >= max_files:
                manifest.warnings.append(f"Stopped at {max_files} files (limit)")
                break
            fpath = Path(root) / fname
            if fname.startswith("."):
                continue
            if fpath.suffix.lower() not in SUPPORTED_EXTENSIONS:
                manifest.warnings.append(f"Skipped unsupported: {fname}")
                continue
            if not validate_path_safety(fpath, docs_dir):
                manifest.warnings.append(f"Path traversal blocked: {fname}")
                continue
            entry, chunks = load_document(fpath, docs_dir)
            if entry.content_hash and entry.content_hash in seen_hashes:
                entry.warnings.append(f"Duplicate content hash of {seen_hashes[entry.content_hash]}")
            elif entry.content_hash:
                seen_hashes[entry.content_hash] = entry.file_path
            manifest.documents.append(entry)
            all_chunks.extend(chunks)
            file_count += 1

    manifest.total_chunks = len(all_chunks)
    if not manifest.documents:
        manifest.warnings.append("No supported documents found in directory")
    return manifest, all_chunks
