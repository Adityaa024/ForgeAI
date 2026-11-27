"""Common schema types used across ForgeAI."""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


def generate_id(prefix: str = "") -> str:
    """Generate a unique ID with optional prefix."""
    uid = uuid4().hex[:12]
    return f"{prefix}_{uid}" if prefix else uid


def utc_now() -> datetime:
    """Get current UTC timestamp."""
    return datetime.now(timezone.utc)


def file_hash(path: Path) -> str:
    """Compute SHA-256 hash of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def content_hash(content: str) -> str:
    """Compute SHA-256 hash of string content."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


class SupportStatus(str, Enum):
    """Support classification for groundability."""
    SUPPORTED = "supported"
    PARTIALLY_SUPPORTED = "partially_supported"
    UNSUPPORTED = "unsupported"
    CONFLICTING = "conflicting"
    NOT_APPLICABLE = "not_applicable"


class FailureCategory(str, Enum):
    """Failure classification for critic-optimizer."""
    RETRIEVAL_MISS = "retrieval_miss"
    PROMPT_DEFECT = "prompt_defect"
    HALLUCINATION = "hallucination"
    WRONG_REFUSAL = "wrong_refusal"
    TOOL_SELECTION_OR_EXECUTION = "tool_selection_or_execution"
    OUTPUT_CONTRACT = "output_contract"
    JUDGE_UNCERTAIN = "judge_uncertain"


class RunStatus(str, Enum):
    """Overall run status."""
    PASS = "pass"
    PASS_WITH_LIMITATIONS = "pass_with_limitations"
    NEEDS_SCOPE_CHANGE = "needs_scope_change"
    BUDGET_EXHAUSTED = "budget_exhausted"
    FAILED = "failed"
    IN_PROGRESS = "in_progress"


class EvalCategory(str, Enum):
    """Evaluation case category."""
    ANSWERABLE = "answerable"
    OUT_OF_SCOPE = "out_of_scope"
    AMBIGUOUS = "ambiguous"
    MULTI_DOCUMENT = "multi_document"
    MISSING_EVIDENCE = "missing_evidence"
    CONFLICTING_EVIDENCE = "conflicting_evidence"
    TOOL_REQUIRED = "tool_required"


class DocumentType(str, Enum):
    """Supported document types."""
    PDF = "pdf"
    CSV = "csv"
    TXT = "txt"
    MARKDOWN = "markdown"
    UNKNOWN = "unknown"
