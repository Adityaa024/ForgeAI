"""Agent definition schema — the declarative output of the generator."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

import yaml
from pydantic import BaseModel, Field, field_validator

from .common import generate_id, utc_now


class ToolSelection(BaseModel):
    """A tool selected for the agent with justification."""
    tool_id: str
    justification: str = Field(description="Why this tool is needed for the brief")
    requirement_ids: list[str] = Field(default_factory=list, description="Requirements this tool serves")


class RejectedTool(BaseModel):
    """A tool explicitly rejected by the Tool Gatekeeper with rationale."""
    tool_id: str
    reason: str


class OutputContract(BaseModel):
    """Output schema contract for the generated agent."""
    answer_field: str = "answer"
    citations_field: str = "citations"
    abstained_field: str = "abstained"
    abstention_reason_field: str = "abstention_reason"
    tool_trace_field: str = "tool_trace"
    require_citations_on_answer: bool = True
    max_answer_length: int = Field(default=2000, ge=100)


class AgentOutputContract(BaseModel):
    """Strict Phase-2 Formatter runtime response contract."""
    status: Literal["ANSWERED", "REFUSED", "PARTIAL"]
    answer: str = Field(description="Concise grounded answer or clear refusal with reason.")
    citations: list[dict[str, Any]] = Field(default_factory=list)
    used_tools: list[str] = Field(default_factory=list)
    tool_trace: list[dict[str, Any]] = Field(default_factory=list)
    confidence: Literal["HIGH", "MEDIUM", "LOW"] = "MEDIUM"
    abstained: bool = False
    abstention_reason: Optional[str] = None
    refusal_reason: Optional[str] = None

    @field_validator("abstention_reason", "refusal_reason", mode="before")
    @classmethod
    def empty_str_to_none(cls, v: Any) -> Any:
        return None if isinstance(v, str) and not v.strip() else v


class RetrievalSettings(BaseModel):
    """Retrieval configuration for the generated agent."""
    method: str = "hybrid"
    top_k: int = 5
    chunk_size: int = 512
    chunk_overlap: int = 64
    hybrid_alpha: float = 0.5
    min_score_threshold: float = 0.05
    metadata_filters: dict[str, Any] = Field(default_factory=dict)


class AgentDefinition(BaseModel):
    """Complete declarative agent definition — loaded as data, never executed as code."""
    schema_version: str = "1.0"
    agent_id: str = Field(default_factory=lambda: generate_id("agent"))
    agent_name: str
    purpose: str
    audience: str
    scope: str
    exclusions: list[str] = Field(default_factory=list)

    # Core behavior
    system_prompt: str
    evidence_policy: str = Field(default="Only answer based on retrieved evidence. If evidence is insufficient, abstain.")
    uncertainty_behavior: str = Field(default="Explicitly state uncertainty and cite what is known vs unknown.")
    refusal_rules: str = Field(default="Refuse questions outside scope. Refuse unsupported claims. Never fabricate facts.")
    citation_requirements: str = Field(default="Every factual claim must cite document_id and page/row.")

    # Document and retrieval
    document_ids: list[str] = Field(default_factory=list)
    retrieval: RetrievalSettings = Field(default_factory=RetrievalSettings)

    # Tools
    selected_tools: list[ToolSelection] = Field(default_factory=list)
    rejected_tools: list[RejectedTool] = Field(default_factory=list)

    # Output
    output_contract: OutputContract = Field(default_factory=OutputContract)

    # Model settings (no secrets)
    model_id: Optional[str] = None
    temperature: float = 0.0
    max_response_tokens: int = 1024

    # Evaluation targets
    eval_thresholds: dict[str, float] = Field(default_factory=lambda: {
        "answerable_fact_coverage": 0.85,
        "correct_refusal": 0.90,
        "citation_validity": 0.95,
        "output_contract_validity": 1.00,
    })

    # Metadata
    requirements_version: Optional[str] = None
    created_at: datetime = Field(default_factory=utc_now)
    version: int = 1
    generation_trace: dict[str, Any] = Field(default_factory=dict)

    @field_validator("model_id", "requirements_version", mode="before")
    @classmethod
    def empty_str_to_none(cls, v: Any) -> Any:
        return None if isinstance(v, str) and not v.strip() else v

    def to_yaml(self) -> str:
        """Serialize declarative definition to YAML."""
        return yaml.safe_dump(self.model_dump(mode="json"), sort_keys=False, allow_unicode=True)

    @classmethod
    def from_file(cls, path: Any) -> "AgentDefinition":
        """Load an AgentDefinition from JSON or YAML file."""
        from pathlib import Path
        p = Path(path)
        text = p.read_text(encoding="utf-8")
        if p.suffix.lower() in (".yaml", ".yml"):
            return cls.model_validate(yaml.safe_load(text))
        return cls.model_validate_json(text)
