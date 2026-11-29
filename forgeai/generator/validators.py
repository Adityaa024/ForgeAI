"""Deterministic Tool Gatekeeper & Agent Definition Validator (Least Privilege)."""
from __future__ import annotations

import re
from typing import Tuple

from forgeai.schemas.agent_definition import AgentDefinition, RejectedTool, ToolSelection
from forgeai.schemas.common import DocumentType
from forgeai.schemas.documents import SourceManifest
from forgeai.schemas.requirements import RequirementsDocument
from forgeai.tools.registry import ToolRegistry


class ToolGatekeeper:
    """Enforces deterministic least-privilege tool binding preconditions."""

    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    def enforce(
        self,
        candidate_tools: list[ToolSelection],
        requirements: RequirementsDocument,
        manifest: SourceManifest,
    ) -> Tuple[list[ToolSelection], list[RejectedTool]]:
        """Validate candidate tools against hard preconditions and return (accepted, rejected)."""
        accepted: list[ToolSelection] = []
        rejected: list[RejectedTool] = []
        seen_ids: set[str] = set()

        has_csv = any(d.document_type == DocumentType.CSV for d in manifest.documents)
        # Only inspect approved in-scope text (not must_refuse / unsupported traps)
        in_scope_text = " ".join([
            requirements.purpose,
            requirements.scope,
            *requirements.must_answer_topics,
            *[r.description for r in requirements.requirements if r.category != "must_refuse"],
        ]).lower()

        # Explicit map of preconditions for every registered tool
        candidate_map = {t.tool_id: t for t in candidate_tools if t.tool_id}

        for tool_id in self.registry.list_tool_ids():
            sel = candidate_map.get(tool_id)
            ok, reason = self._check_precondition(tool_id, has_csv, in_scope_text, requirements)
            if sel is None:
                if ok:
                    # Only auto-include if a requirement explicitly asks for it
                    req_ids = [
                        r.requirement_id for r in requirements.requirements
                        if r.tool_requirement == tool_id and r.category != "must_refuse"
                    ]
                    if req_ids:
                        accepted.append(ToolSelection(
                            tool_id=tool_id,
                            justification=reason,
                            requirement_ids=req_ids,
                        ))
                        seen_ids.add(tool_id)
                    else:
                        rejected.append(RejectedTool(tool_id=tool_id, reason="Not requested by generator"))
                else:
                    rejected.append(RejectedTool(tool_id=tool_id, reason=reason))
            else:
                if ok:
                    sel.justification = sel.justification or reason
                    accepted.append(sel)
                    seen_ids.add(tool_id)
                else:
                    rejected.append(RejectedTool(tool_id=tool_id, reason=f"VETOED by Gatekeeper: {reason}"))

        # Catch any hallucinated/unknown tool IDs proposed by an LLM
        for sel in candidate_tools:
            if sel.tool_id and sel.tool_id not in seen_ids and not self.registry.get_schema(sel.tool_id):
                rejected.append(RejectedTool(
                    tool_id=sel.tool_id,
                    reason="VETOED by Gatekeeper: Unknown tool not present in registry",
                ))

        return accepted, rejected

    @staticmethod
    def _check_precondition(
        tool_id: str,
        has_csv: bool,
        in_scope_text: str,
        requirements: RequirementsDocument,
    ) -> Tuple[bool, str]:
        if tool_id == "csv_lookup":
            if not has_csv:
                return False, "No CSV documents present in corpus"
            if any(w in in_scope_text for w in ["csv", "catalogue", "catalog", "part", "sku", "lookup", "look up", "inventory", "table", "pricing", "spares"]):
                return True, "Corpus contains CSV data and brief requires structured catalogue/table lookup"
            return False, "CSV exists but brief does not request tabular/catalogue lookup"

        if tool_id == "calculator":
            if re.search(r"\bcalculat", in_scope_text) or any(
                w in in_scope_text for w in ["comput", "multiply", "allowance", "total cost", "discount", "math", "arithmetic", "sum", "prorate", "formula"]
            ):
                return True, "In-scope requirements call for arithmetic or cost/discount calculations"
            return False, "No mathematical or numerical calculation required by brief"

        if tool_id == "public_http_get":
            # Require explicit authorization in triaged must_answer topics/requirements (never self-authorized tool_requirement or raw brief traps)
            refuse_blob = " ".join(
                requirements.must_refuse_topics + requirements.exclusions + requirements.unsupported_requirements
            ).lower()
            weather_words = ["weather forecast", "office weather", "local weather", "current weather", "meteorolog"]
            if any(w in refuse_blob for w in weather_words):
                return False, "Weather/external HTTP topic was flagged as out-of-scope or unsupported"
            approved_text = " ".join([
                *requirements.must_answer_topics,
                *[r.description for r in requirements.requirements if r.category == "must_answer"],
            ]).lower()
            if any(w in approved_text for w in [
                "weather forecast", "port weather", "weather check", "office weather", "local weather",
                "current weather", "forecast", "meteorolog", "open-meteo", "exchange rate",
                "currency rate", "exchangerate", "worldtime", "external http", "public api",
            ]):
                return True, "Brief explicitly requires keyless public HTTP/weather/exchange data in scope"
            return False, "Brief does not require external HTTP API or weather lookups"

        if tool_id == "current_date":
            if any(w in in_scope_text for w in ["as of today", "today's date", "current date", "contract validity", "active contract", "effective today"]):
                return True, "Brief requires date-relative validation (current date / active contract validity)"
            return False, "Brief does not require real-time current date lookup"

        return False, f"No approved precondition rule for tool '{tool_id}'"


def validate_agent_definition(definition: AgentDefinition, registry: ToolRegistry) -> list[str]:
    """Validate structural and security invariants of an AgentDefinition."""
    errors: list[str] = []
    if not definition.system_prompt or len(definition.system_prompt.strip()) < 20:
        errors.append("system_prompt is empty or too short")
    valid, invalid = registry.validate_tool_ids([t.tool_id for t in definition.selected_tools])
    if invalid:
        errors.append(f"Unknown tools attached: {invalid}")
    if definition.retrieval.top_k < 1 or definition.retrieval.top_k > 20:
        errors.append("retrieval.top_k out of safe bounds [1, 20]")
    return errors

