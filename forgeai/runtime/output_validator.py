"""Runtime output contract & citation validator."""
from __future__ import annotations

from typing import Any


def is_valid_document_ref(doc_id: str, valid_doc_ids: set[str]) -> bool:
    """Validate document_id against manifest IDs without short ambiguous substring bypasses."""
    if not doc_id:
        return False
    if doc_id in valid_doc_ids or f"doc_{doc_id}" in valid_doc_ids:
        return True
    if len(doc_id) >= 6:
        return any(
            len(vd) >= 6 and (vd.startswith(doc_id) or doc_id.startswith(vd))
            for vd in valid_doc_ids
        )
    return False


def validate_agent_response(
    response: dict[str, Any],
    valid_doc_ids: set[str] | None = None,
    allowed_tools: set[str] | None = None,
) -> tuple[bool, list[str]]:
    """Validate an agent response against the output contract and security invariants."""
    errors: list[str] = []
    for req_field in ("answer", "citations", "abstained"):
        if req_field not in response:
            errors.append(f"Missing required field: {req_field}")

    if not isinstance(response.get("citations", []), list):
        errors.append("'citations' must be a list")

    abstained = bool(response.get("abstained", False))
    answer = str(response.get("answer", "") or "").strip()
    if not answer and not abstained:
        errors.append("Non-abstained response has empty answer")
    if not abstained and "[REDACTED_TAG]" in answer:
        errors.append("Answer leaked sanitized untrusted directive marker")

    if valid_doc_ids is not None and not abstained:
        for cit in response.get("citations", []):
            did = cit.get("document_id", "")
            if not is_valid_document_ref(did, valid_doc_ids):
                errors.append(f"Citation references unknown document_id: '{did}'")

    if allowed_tools is not None:
        for t in response.get("used_tools", []):
            if t not in allowed_tools:
                errors.append(f"Unauthorized tool reported in used_tools: '{t}'")

    return len(errors) == 0, errors

