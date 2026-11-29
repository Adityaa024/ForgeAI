"""Two-layer groundability guard — maps requirements to evidence and blocks unsupported gaps."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from forgeai.core.text_utils import extract_clean_sentences
from forgeai.llm.providers import LLMProvider
from forgeai.retrieval.search import RetrievalIndex
from forgeai.schemas.common import SupportStatus
from forgeai.schemas.documents import Chunk, SourceManifest
from forgeai.schemas.requirements import Requirement, RequirementsDocument

# Capabilities that inherently require live databases or out-of-scope external APIs
LIVE_SYSTEM_PATTERNS = [
    r"(?:remaining|current|real[-\s]?time|individual)\s+pto\s+balance",
    r"real[-\s]?time\s+pto",
    r"my\s+(leave|pto|vacation)\s+balance",
    r"live\s+(stock|inventory|pricing|customs|tariffs)",
    r"real[-\s]?time\s+(stock|pricing|inventory|tracking)",
    r"employee\s+salary\s+record",
    r"personal\s+payroll",
]


class VerifierJudgment(BaseModel):
    """Flat Pydantic schema for Layer-2 LLM groundability verification."""
    status: Literal["SUPPORTED", "PARTIAL", "UNSUPPORTED"]
    evidence_quotes: list[str] = Field(default_factory=list)
    gap_explanation: str = ""


class EvidenceEntry:
    """Evidence supporting a requirement topic."""

    def __init__(
        self,
        topic: str,
        status: SupportStatus,
        chunks: list[Chunk] | None = None,
        facts: list[str] | None = None,
        gaps: list[str] | None = None,
    ):
        self.topic = topic
        self.status = status
        self.chunks = chunks or []
        self.facts = facts or []
        self.gaps = gaps or []

    def to_dict(self) -> dict[str, Any]:
        return {
            "topic": self.topic,
            "status": self.status.value,
            "supporting_chunks": [
                {
                    "chunk_id": c.chunk_id,
                    "document_id": c.document_id,
                    "page": c.page,
                    "row": c.row,
                    "section": c.section,
                    "content_preview": c.content[:200],
                }
                for c in self.chunks
            ],
            "facts": self.facts,
            "gaps": self.gaps,
        }


class GroundabilityGuard:
    """Two-layer groundability verifier combining hybrid search with quote-checked verification."""

    def __init__(
        self,
        llm: LLMProvider,
        index: RetrievalIndex,
        chunks: list[Chunk],
        manifest: SourceManifest | None = None,
    ):
        self.llm = llm
        self.index = index
        self.all_chunks = chunks
        self.manifest = manifest

    def check_groundability(
        self,
        requirements: RequirementsDocument,
        run_dir: Path | None = None,
    ) -> tuple[RequirementsDocument, dict[str, Any]]:
        """Verify every must_answer_topic against the corpus before agent generation.

        Any UNSUPPORTED topic is flagged, removed from must_answer_topics,
        and moved into must_refuse_topics + exclusions so the agent refuses rather than hallucinates.
        """
        evidence_map: dict[str, EvidenceEntry] = {}
        corpus_warnings: list[str] = []

        if self.manifest:
            for doc in self.manifest.documents:
                for w in doc.warnings:
                    if "UNREADABLE_SCANNED_PDF" in w or "ENCRYPTED_PDF" in w:
                        corpus_warnings.append(f"{doc.file_name}: {w}")

        supported_topics: list[str] = []
        moved_to_refuse: list[str] = []

        # Catch live-system / weather traps mentioned in raw brief that LLM intake omitted from must_answer_topics
        existing_blob = " ".join(requirements.must_answer_topics + requirements.must_refuse_topics).lower()
        trap_candidates = list(LIVE_SYSTEM_PATTERNS) + [r"\b(?:local\s+office|office|local)\s+weather\b"]
        extra_topics: list[str] = []
        for pat in trap_candidates:
            m = re.search(pat, requirements.purpose.lower())
            if m and m.group(0) not in existing_blob and m.group(0) not in extra_topics:
                extra_topics.append(m.group(0))

        for topic in list(requirements.must_answer_topics) + extra_topics:
            entry = self._check_topic(topic, requirements.purpose)
            evidence_map[topic] = entry

            # Sync matching Requirement items
            matched = False
            for req in requirements.requirements:
                if topic.lower() in req.description.lower() and req.category == "must_answer":
                    matched = True
                    req.support_status = entry.status
                    req.evidence_ids = [c.chunk_id for c in entry.chunks]
                    if entry.gaps:
                        req.gaps = entry.gaps
                    if entry.status == SupportStatus.UNSUPPORTED:
                        req.category = "must_refuse"
                        req.approval_state = "blocked_unsupported"
                    else:
                        req.approval_state = "approved"
            if not matched:
                requirements.requirements.append(Requirement(
                    description=f"{'Answer' if entry.status != SupportStatus.UNSUPPORTED else 'Refuse'} topic: {topic}",
                    category="must_refuse" if entry.status == SupportStatus.UNSUPPORTED else "must_answer",
                    priority="high",
                    support_status=entry.status,
                    evidence_ids=[c.chunk_id for c in entry.chunks],
                    gaps=entry.gaps,
                    approval_state="blocked_unsupported" if entry.status == SupportStatus.UNSUPPORTED else "approved",
                ))

            if entry.status == SupportStatus.UNSUPPORTED:
                moved_to_refuse.append(topic)
                if topic not in requirements.must_refuse_topics:
                    requirements.must_refuse_topics.append(topic)
                if topic not in requirements.exclusions:
                    requirements.exclusions.append(topic)
            else:
                supported_topics.append(topic)

        # Keep only grounded topics in must_answer_topics so generator doesn't promise unsupported facts
        if supported_topics or moved_to_refuse:
            requirements.must_answer_topics = supported_topics

        # Inspect LLM-proposed tool_requirement items (LLM cannot self-authorize unsupported tools)
        for req in requirements.requirements:
            if req.category != "tool_requirement":
                continue
            desc_low = req.description.lower()
            needs_check = (
                req.tool_requirement == "public_http_get"
                or bool(re.search(r"weather|forecast|temperature", desc_low))
                or any(re.search(pat, desc_low) for pat in LIVE_SYSTEM_PATTERNS)
            )
            if needs_check:
                t_entry = self._check_topic(req.description, requirements.purpose)
                evidence_map[req.description] = t_entry
                req.support_status = t_entry.status
                req.evidence_ids = [c.chunk_id for c in t_entry.chunks]
                if t_entry.gaps:
                    req.gaps = t_entry.gaps
                if t_entry.status == SupportStatus.UNSUPPORTED:
                    req.category = "must_refuse"
                    req.tool_requirement = None
                    req.approval_state = "blocked_unsupported"
                    moved_to_refuse.append(req.description)
                    if req.description not in requirements.must_refuse_topics:
                        requirements.must_refuse_topics.append(req.description)
                    if req.description not in requirements.exclusions:
                        requirements.exclusions.append(req.description)
                else:
                    req.approval_state = "approved"

        # Mark must-refuse items as N/A for documentary support
        for topic in requirements.must_refuse_topics:
            for req in requirements.requirements:
                if topic.lower() in req.description.lower() and req.category == "must_refuse":
                    if req.support_status == SupportStatus.NOT_APPLICABLE:
                        req.approval_state = "approved_refusal"

        unsupported_flags: list[str] = []
        for topic, entry in evidence_map.items():
            if entry.status == SupportStatus.UNSUPPORTED:
                reason = "; ".join(entry.gaps) if entry.gaps else "No supporting evidence found"
                unsupported_flags.append(f"{topic}: {reason} [moved to must_refuse]")
            elif entry.status == SupportStatus.PARTIALLY_SUPPORTED:
                reason = "; ".join(entry.gaps) if entry.gaps else "Partial evidence only"
                unsupported_flags.append(f"{topic}: {reason}")
        requirements.unsupported_requirements = unsupported_flags

        evidence_dict = {
            "topics_checked": len(evidence_map),
            "supported": sum(1 for e in evidence_map.values() if e.status == SupportStatus.SUPPORTED),
            "partially_supported": sum(1 for e in evidence_map.values() if e.status == SupportStatus.PARTIALLY_SUPPORTED),
            "unsupported": sum(1 for e in evidence_map.values() if e.status == SupportStatus.UNSUPPORTED),
            "moved_to_refuse": moved_to_refuse,
            "corpus_warnings": corpus_warnings,
            "entries": {k: v.to_dict() for k, v in evidence_map.items()},
        }

        if run_dir:
            self._save_artifacts(evidence_dict, requirements, run_dir)

        return requirements, evidence_dict

    def _check_topic(self, topic: str, purpose: str = "") -> EvidenceEntry:
        """Two-layer verification of a single topic."""
        t_lower = topic.lower()

        # Check explicit live-system / non-document traps (e.g., personal PTO balance, live tariffs)
        for pat in LIVE_SYSTEM_PATTERNS:
            if re.search(pat, t_lower):
                return EvidenceEntry(
                    topic,
                    SupportStatus.UNSUPPORTED,
                    gaps=[f"Requires live external/HRIS database not present in document folder ({topic})"],
                )

        # Out-of-scope weather trap on non-weather domain briefs (e.g., HR policy asking office weather)
        p_low = purpose.lower()
        non_weather_domain = any(d in p_low for d in ["hr", "policy", "leave", "staff", "payroll", "procurement", "spares", "warranty"])
        if any(w in t_lower for w in ["weather", "forecast", "temperature"]) and non_weather_domain:
            return EvidenceEntry(
                topic,
                SupportStatus.UNSUPPORTED,
                gaps=["Outside domain corpus scope — no meteorological records in documents"],
            )

        # Allow legitimate external HTTP API workflows (weather, exchange rate, worldtime) when explicitly requested in non-conflicting briefs
        api_terms = ["weather forecast", "port weather", "open-meteo", "exchange rate", "currency rate", "exchangerate", "worldtime"]
        if not non_weather_domain and any(w in t_lower for w in api_terms) and any(w in p_low for w in api_terms):
            return EvidenceEntry(
                topic,
                SupportStatus.SUPPORTED,
                facts=["Explicit allowlisted keyless public HTTP API capability required by brief scope"],
            )

        results = self.index.search(topic, top_k=5)
        if not results:
            return EvidenceEntry(
                topic, SupportStatus.UNSUPPORTED,
                gaps=[f"No supporting chunks found for '{topic}'"],
            )

        good_chunks = [(chunk, score) for chunk, score in results if score >= 0.2]
        if not good_chunks:
            return EvidenceEntry(
                topic,
                SupportStatus.UNSUPPORTED,
                chunks=[c for c, _ in results[:2]],
                gaps=[f"Retrieval relevance too low (max score: {results[0][1]:.2f})"],
            )

        chunks = [c for c, _ in good_chunks]

        # Layer 2: Quote-verified LLM check when live LLM is configured
        if self.llm.is_live:
            try:
                context_txt = "\n\n".join(f"[{c.document_id}]\n{c.content[:900]}" for c in chunks[:5])
                judgment = self.llm.complete_structured(
                    "Verify if the retrieved chunks support the requested topic. "
                    "Copy 1-2 short EXACT verbatim substrings (4-10 words word-for-word) from the Chunks into evidence_quotes; do NOT paraphrase.",
                    f"Topic: {topic}\n\nChunks:\n{context_txt}",
                    VerifierJudgment,
                    stage="groundability",
                )
                # Deterministic quote verification: exact normalized substring OR >=70% token match in a chunk
                verified_quotes: list[str] = []
                for q in judgment.evidence_quotes:
                    nq = self._normalize(q)
                    if not nq:
                        continue
                    q_tokens = [w for w in nq.split() if len(w) >= 3]
                    matched = False
                    for c in chunks:
                        nc = self._normalize(c.content)
                        if nq in nc:
                            matched = True
                            break
                        if q_tokens and sum(1 for w in q_tokens if w in nc) / len(q_tokens) >= 0.70:
                            matched = True
                            break
                    if matched:
                        verified_quotes.append(q)

                if judgment.status in ("SUPPORTED", "PARTIAL") and verified_quotes:
                    status_map = {
                        "SUPPORTED": SupportStatus.SUPPORTED,
                        "PARTIAL": SupportStatus.PARTIALLY_SUPPORTED,
                    }
                    return EvidenceEntry(
                        topic,
                        status_map[judgment.status],
                        chunks=chunks,
                        facts=verified_quotes,
                        gaps=[judgment.gap_explanation] if judgment.gap_explanation else [],
                    )
                if judgment.status == "SUPPORTED" and not verified_quotes:
                    return EvidenceEntry(
                        topic, SupportStatus.UNSUPPORTED, chunks=chunks,
                        gaps=["LLM claimed SUPPORTED but quoted evidence failed substring verification"],
                    )
                if judgment.status == "UNSUPPORTED":
                    # Confirm deterministically before failing; fall through if strong lexical match exists
                    t_tokens = self._expand_topic_tokens(t_lower)
                    c_blob = " ".join(c.content.lower() for c in chunks)
                    if not t_tokens or sum(1 for tk in t_tokens if tk in c_blob) / len(t_tokens) < 0.5:
                        return EvidenceEntry(
                            topic,
                            SupportStatus.UNSUPPORTED,
                            chunks=chunks,
                            gaps=[judgment.gap_explanation] if judgment.gap_explanation else ["Unsupported in corpus"],
                        )
            except Exception:
                pass

        # Deterministic Layer-1 / offline verification using acronym-expanded keyword coverage & score
        topic_tokens = self._expand_topic_tokens(t_lower)
        combined_text = " ".join(c.content.lower() for c in chunks)
        token_hits = sum(1 for tk in topic_tokens if tk in combined_text)
        token_ratio = (token_hits / len(topic_tokens)) if topic_tokens else 1.0

        facts: list[str] = []
        scored_sents: list[tuple[int, str]] = []
        for c, _ in good_chunks[:4]:
            for sent in extract_clean_sentences(c.content):
                s_low = sent.lower()
                overlap = sum(1 for tk in topic_tokens if tk in s_low)
                scored_sents.append((overlap, sent[:200]))
        scored_sents.sort(key=lambda x: x[0], reverse=True)
        for _ov, sent in scored_sents[:3]:
            if sent not in facts:
                facts.append(sent)

        top_score = good_chunks[0][1]
        if top_score >= 0.28 and token_ratio >= 0.5:
            return EvidenceEntry(topic, SupportStatus.SUPPORTED, chunks=chunks, facts=facts)
        if token_ratio >= 0.30 and top_score >= 0.20:
            return EvidenceEntry(
                topic, SupportStatus.PARTIALLY_SUPPORTED, chunks=chunks, facts=facts,
                gaps=[f"Partial match (score={top_score:.2f}, token_ratio={token_ratio:.2f})"],
            )
        return EvidenceEntry(
            topic, SupportStatus.UNSUPPORTED, chunks=chunks[:2],
            gaps=[f"Insufficient lexical evidence in documents (score={top_score:.2f}, token_ratio={token_ratio:.2f})"],
        )

    @staticmethod
    def _expand_topic_tokens(t_lower: str) -> set[str]:
        tokens = {
            w for w in re.findall(r"[a-z0-9]{3,}", t_lower)
            if w not in {"policy", "rules", "info", "details", "system", "terms", "corporate"}
        }
        if "multi" in tokens and "authentication" in tokens:
            tokens.discard("multi")
            tokens.discard("factor")
            tokens.discard("authentication")
            tokens.add("mfa")
        return tokens

    @staticmethod
    def _normalize(s: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()

    def _save_artifacts(
        self, evidence_dict: dict[str, Any], requirements: RequirementsDocument, run_dir: Path
    ) -> None:
        ground_dir = run_dir / "grounding"
        ground_dir.mkdir(parents=True, exist_ok=True)

        (ground_dir / "evidence_map.json").write_text(json.dumps(evidence_dict, indent=2, default=str), encoding="utf-8")
        (ground_dir / "groundability_report.json").write_text(
            json.dumps(evidence_dict, indent=2, default=str), encoding="utf-8"
        )

        lines = [
            "# Groundability Report",
            "\n## Summary",
            f"- Topics checked: {evidence_dict['topics_checked']}",
            f"- Supported: {evidence_dict['supported']}",
            f"- Partially supported: {evidence_dict['partially_supported']}",
            f"- Unsupported: {evidence_dict['unsupported']}",
        ]
        if evidence_dict.get("corpus_warnings"):
            lines.append("\n## ⚠️ Corpus Warnings")
            for w in evidence_dict["corpus_warnings"]:
                lines.append(f"- {w}")
        if requirements.unsupported_requirements:
            lines.append("\n## ⚠️ Unsupported Requirements (Flagged & Moved to Refusal)")
            for u in requirements.unsupported_requirements:
                lines.append(f"- ❌ {u}")
        lines.append("\n## Evidence Details")
        for topic, entry_dict in evidence_dict.get("entries", {}).items():
            lines.append(f"\n### {topic}")
            lines.append(f"**Status:** {entry_dict['status']}")
            if entry_dict.get("facts"):
                lines.append("**Supporting facts:**")
                for f in entry_dict["facts"]:
                    lines.append(f"- {f}")
            if entry_dict.get("gaps"):
                lines.append("**Gaps:**")
                for g in entry_dict["gaps"]:
                    lines.append(f"- {g}")

        (ground_dir / "groundability_report.md").write_text("\n".join(lines), encoding="utf-8")
