"""Requirements and intake schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field

from .common import SupportStatus, generate_id, utc_now


class ClarifyingQuestion(BaseModel):
    """A clarifying question asked during intake."""
    question_id: str = Field(default_factory=lambda: generate_id("q"))
    question: str
    priority: int = Field(ge=1, le=5, description="1=highest priority")
    answer: Optional[str] = None
    was_asked: bool = False
    assumption_if_unanswered: Optional[str] = None


class Requirement(BaseModel):
    """A single atomic requirement."""
    requirement_id: str = Field(default_factory=lambda: generate_id("req"))
    description: str
    category: str = Field(description="must_answer, must_refuse, scope, tone, audience, etc.")
    priority: str = Field(default="high", description="high, medium, low")
    support_status: SupportStatus = SupportStatus.NOT_APPLICABLE
    evidence_ids: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    tool_requirement: Optional[str] = None
    approval_state: str = Field(default="pending")


class RequirementsDocument(BaseModel):
    """Complete structured requirements document."""
    requirements_id: str = Field(default_factory=lambda: generate_id("reqs"))
    purpose: str
    audience: str
    tone: str
    scope: str
    exclusions: list[str] = Field(default_factory=list)
    must_answer_topics: list[str] = Field(default_factory=list)
    must_refuse_topics: list[str] = Field(default_factory=list)
    requirements: list[Requirement] = Field(default_factory=list)
    unsupported_requirements: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    clarifying_questions: list[ClarifyingQuestion] = Field(default_factory=list)
    evidence_map_ref: Optional[str] = None
    version: int = Field(default=1)
    approval_status: str = Field(default="auto_approved")
    created_at: datetime = Field(default_factory=utc_now)

    def to_markdown(self) -> str:
        """Render as human-readable Markdown."""
        lines = [
            f"# Requirements Document: {self.purpose}",
            f"\n**ID:** {self.requirements_id}",
            f"**Version:** {self.version}",
            f"**Status:** {self.approval_status}",
            f"**Created:** {self.created_at.isoformat()}",
            f"\n## Purpose\n{self.purpose}",
            f"\n## Audience\n{self.audience}",
            f"\n## Tone\n{self.tone}",
            f"\n## Scope\n{self.scope}",
        ]
        if self.exclusions:
            lines.append("\n## Exclusions")
            for e in self.exclusions:
                lines.append(f"- {e}")
        if self.must_answer_topics:
            lines.append("\n## Must-Answer Topics")
            for t in self.must_answer_topics:
                lines.append(f"- {t}")
        if self.must_refuse_topics:
            lines.append("\n## Must-Refuse Topics")
            for t in self.must_refuse_topics:
                lines.append(f"- {t}")
        if self.unsupported_requirements:
            lines.append("\n## ⚠️ Unsupported Requirements (Flagged)")
            for u in self.unsupported_requirements:
                lines.append(f"- ❌ {u}")
        if self.assumptions:
            lines.append("\n## Assumptions")
            for a in self.assumptions:
                lines.append(f"- {a}")
        lines.append("\n## Requirements")
        for r in self.requirements:
            status_icon = {"supported": "✅", "partially_supported": "⚠️", 
                          "unsupported": "❌", "conflicting": "⚡", "not_applicable": "➖"}.get(r.support_status.value, "❓")
            lines.append(f"\n### {r.requirement_id}: {r.description}")
            lines.append(f"- Category: {r.category}")
            lines.append(f"- Priority: {r.priority}")
            lines.append(f"- Support: {status_icon} {r.support_status.value}")
            if r.gaps:
                lines.append(f"- Gaps: {'; '.join(r.gaps)}")
        return "\n".join(lines)
