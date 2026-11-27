"""Typed tool registry with safe validation and OpenAI/Ollama schema export."""
from __future__ import annotations

from typing import Any, Callable, Optional

from pydantic import BaseModel, Field


class ToolSchema(BaseModel):
    """Schema for a registered tool."""
    tool_id: str
    name: str
    description: str
    category: str = Field(description="data_lookup, computation, external_api, utility")
    input_schema: dict[str, Any] = Field(default_factory=dict)
    output_schema: dict[str, Any] = Field(default_factory=dict)
    capabilities: list[str] = Field(default_factory=list)
    risk_level: str = Field(default="low")
    requires_data: bool = False


class ToolResult(BaseModel):
    """Result from a tool execution."""
    tool_id: str
    success: bool
    result: Any = None
    error: Optional[str] = None


class ToolRegistry:
    """Registry of available tools with safe execution."""

    def __init__(self):
        self._tools: dict[str, ToolSchema] = {}
        self._executors: dict[str, Callable] = {}

    def register(self, schema: ToolSchema, executor: Callable) -> None:
        self._tools[schema.tool_id] = schema
        self._executors[schema.tool_id] = executor

    def get_schema(self, tool_id: str) -> Optional[ToolSchema]:
        return self._tools.get(tool_id)

    def list_tools(self) -> list[ToolSchema]:
        return list(self._tools.values())

    def list_tool_ids(self) -> list[str]:
        return list(self._tools.keys())

    def validate_tool_ids(self, tool_ids: list[str]) -> tuple[list[str], list[str]]:
        valid = [t for t in tool_ids if t in self._tools]
        invalid = [t for t in tool_ids if t not in self._tools]
        return valid, invalid

    def get_function_schemas(self, allowed_tool_ids: list[str]) -> list[dict[str, Any]]:
        """Export OpenAI/Ollama tool schemas strictly for whitelisted tools."""
        out = []
        for tid in allowed_tool_ids:
            schema = self.get_schema(tid)
            if schema:
                out.append({
                    "type": "function",
                    "function": {
                        "name": schema.tool_id,
                        "description": schema.description,
                        "parameters": schema.input_schema,
                    },
                })
        return out

    def execute(self, tool_id: str, **kwargs) -> ToolResult:
        if tool_id not in self._tools:
            return ToolResult(tool_id=tool_id, success=False, error=f"Unknown tool: {tool_id}")
        if tool_id not in self._executors:
            return ToolResult(tool_id=tool_id, success=False, error=f"No executor for: {tool_id}")
        try:
            result = self._executors[tool_id](**kwargs)
            return ToolResult(tool_id=tool_id, success=True, result=result)
        except Exception as e:
            return ToolResult(tool_id=tool_id, success=False, error=str(e))

    def is_tool_relevant(self, tool_id: str, requirements_text: str) -> bool:
        schema = self.get_schema(tool_id)
        if not schema:
            return False
        keywords = schema.capabilities + [schema.name.lower()]
        req_lower = requirements_text.lower()
        return any(kw.lower() in req_lower for kw in keywords)


def build_default_registry() -> ToolRegistry:
    """Build the default ForgeAI 4-tool registry."""
    from forgeai.tools.calculator import CALCULATOR_SCHEMA, calculator_tool
    from forgeai.tools.csv_lookup import CSV_LOOKUP_SCHEMA, csv_lookup_tool
    from forgeai.tools.current_date import CURRENT_DATE_SCHEMA, current_date_tool
    from forgeai.tools.public_http import PUBLIC_HTTP_SCHEMA, public_http_get_tool

    registry = ToolRegistry()
    registry.register(CSV_LOOKUP_SCHEMA, csv_lookup_tool)
    registry.register(CALCULATOR_SCHEMA, calculator_tool)
    registry.register(PUBLIC_HTTP_SCHEMA, public_http_get_tool)
    registry.register(CURRENT_DATE_SCHEMA, current_date_tool)
    return registry
