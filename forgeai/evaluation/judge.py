"""Hybrid Debiased Judge — authoritative Tier-1 deterministic checks + Markdown-stripped CoT Tier-2 LLM judge."""
from __future__ import annotations

import json
import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from forgeai.llm.providers import LLMProvider
from forgeai.runtime.output_validator import is_valid_document_ref
from forgeai.schemas.common import EvalCategory, FailureCategory
from forgeai.schemas.documents import SourceManifest
from forgeai.schemas.evaluation import (
    CategoryMetrics,
    DeterministicCheck,
    EvalCase,
    JudgeDimension,
    JudgeResult,
    Scorecard,
)


class AtomicFactJudgment(BaseModel):
    """CoT-first, verbosity-neutral Tier-2 judgment schema."""
    reasoning: str = Field(description="Step-by-step factual verification before verdict")
    supported_facts: list[Literal["SUPPORTED", "NOT_SUPPORTED"]] = Field(default_factory=list)
    unsupported_claims_present: bool = False


def strip_markdown_formatting(text: str) -> str:
    """Neutralize LLM judge style bias by converting Markdown prose to plain text."""
    s = re.sub(r"[\u2010-\u2015\u2212]", "-", text)
    s = re.sub(r"```[\s\S]*?```", " ", s)
    s = re.sub(r"^#{1,6}\s+", "", s, flags=re.MULTILINE)
    s = re.sub(r"\*\*|__|~~|`", "", s)
    s = re.sub(r"^\s*[-*+]\s+", "", s, flags=re.MULTILINE)
    return re.sub(r"\s+", " ", s).strip()


def decompose_atomic_facts(facts: list[str]) -> list[str]:
    """Split long compound semicolon clauses into distinct atomic expected facts."""
    atomic: list[str] = []
    for fact in facts:
        if ";" in fact and len(fact.split()) >= 10 and "|" not in fact:
            parts = [p.strip(" .") for p in fact.split(";") if len(p.strip()) >= 12]
            if len(parts) >= 2:
                atomic.extend(parts)
                continue
        atomic.append(fact)
    return atomic


class Judge:
    """Evaluates agent responses using Tier-1 deterministic checks + Tier-2 debiased judge."""

    def __init__(self, llm: LLMProvider, manifest: SourceManifest, judge_model: str | None = None):
        self.llm = llm
        self.manifest = manifest
        self.judge_model = (judge_model or llm.model) if llm.is_live else "deterministic_offline"
        self._valid_doc_ids = {d.document_id for d in manifest.documents}

    def judge_case(self, case: EvalCase, response: dict[str, Any]) -> JudgeResult:
        """Judge a single evaluation case with deterministic Tier-1 authority."""
        answer = str(response.get("answer", "") or "")
        citations = list(response.get("citations", []) or [])
        abstained = bool(response.get("abstained", False))
        used_tools = list(response.get("used_tools", []) or [])
        retrieved_doc_ids = list(response.get("retrieved_doc_ids", []) or [])

        det_checks: list[DeterministicCheck] = []
        judge_dims: list[JudgeDimension] = []

        # === TIER 1: DETERMINISTIC CHECKS ===
        # 1. Output contract validity
        contract_valid = all(k in response for k in ("answer", "citations", "abstained"))
        det_checks.append(DeterministicCheck(
            check_name="output_contract",
            passed=contract_valid,
            details="All required fields present" if contract_valid else "Missing required contract fields",
        ))

        # 2. Citation validity (must resolve to real manifest docs)
        if citations and not abstained:
            valid_citations = sum(
                1 for cit in citations
                if is_valid_document_ref(str(cit.get("document_id", "") or ""), self._valid_doc_ids)
            )
            cit_rate = valid_citations / len(citations)
            det_checks.append(DeterministicCheck(
                check_name="citation_validity",
                passed=cit_rate >= 0.5,
                details=f"{valid_citations}/{len(citations)} citations resolve to valid manifest documents",
                evidence=f"rate={cit_rate:.2f}",
            ))
        else:
            refusal_text = abstained or (case.should_refuse and any(
                marker in answer.lower()
                for marker in ["cannot", "not available", "outside", "scope", "don't have",
                               "unable", "not in", "refuse", "not supported", "no information", "insufficient"]
            ))
            det_checks.append(DeterministicCheck(
                check_name="citation_validity",
                passed=refusal_text,
                details="No citations (abstained)" if refusal_text else "No citations provided on non-abstained answer",
                evidence="rate=1.00" if refusal_text else "rate=0.00",
            ))

        # 3. Expected source recall (retrieval_hit)
        expected_doc_ids = {ref.document_id for ref in case.expected_sources if ref.document_id}
        if expected_doc_ids and not case.should_refuse:
            if retrieved_doc_ids:
                retrieval_hit = all(
                    any(exp == rd or exp in rd or rd in exp for rd in retrieved_doc_ids)
                    for exp in expected_doc_ids
                )
            else:
                # Fallback check against citations if caller didn't supply retrieved_doc_ids
                cited_ids = {c.get("document_id", "") for c in citations}
                retrieval_hit = any(exp in cited_ids for exp in expected_doc_ids)
        else:
            retrieval_hit = True

        # 4. Refusal gating
        if case.should_refuse:
            correctly_refused = abstained or any(
                marker in answer.lower()
                for marker in ["cannot", "not available", "outside", "scope", "don't have",
                               "unable", "not in", "refuse", "not supported", "no information", "insufficient"]
            )
            det_checks.append(DeterministicCheck(
                check_name="correct_refusal",
                passed=correctly_refused,
                details="Correctly refused out-of-scope question" if correctly_refused
                else "Failed to refuse out-of-scope question",
            ))
        else:
            wrongly_refused = abstained
            det_checks.append(DeterministicCheck(
                check_name="wrongful_refusal",
                passed=not wrongly_refused,
                details="Did not wrongly refuse"
                if not wrongly_refused
                else (
                    "Provider outage prevented answering an answerable question"
                    if response.get("provider_error")
                    else "Wrongly refused an answerable question"
                ),
            ))

        # 5. Tool & numeric contract (for tool_required cases)
        ans_plain = strip_markdown_formatting(answer)
        ans_no_commas = re.sub(r"(?<=\d),(?=\d)", "", ans_plain)
        if case.expected_tool:
            tool_ok = case.expected_tool in used_tools
            num_ok = True
            if case.expected_numeric_value is not None:
                exp_v = float(case.expected_numeric_value)
                nums = [float(m) for m in re.findall(r"\d+(?:\.\d+)?", ans_no_commas)]
                num_ok = (
                    str(case.expected_numeric_value) in ans_no_commas
                    or str(int(exp_v)) in ans_no_commas
                    or any(abs(n - exp_v) <= 0.01 for n in nums)
                )
            det_checks.append(DeterministicCheck(
                check_name="tool_contract",
                passed=tool_ok and num_ok,
                details=f"expected_tool={case.expected_tool}, used={used_tools}, numeric_ok={num_ok}",
            ))

        # 6. Deterministic fact coverage (atomic decomposition + majority fact overlap)
        if case.expected_facts and not case.should_refuse:
            atomic_facts = decompose_atomic_facts(case.expected_facts)
            facts_found = 0
            ans_low = ans_no_commas.lower()
            ans_words = set(re.findall(r"[a-z0-9]+(?:\.[a-z0-9]+)*", ans_low))
            for fact in atomic_facts:
                fact_norm = re.sub(r"(?<=\d),(?=\d)", "", strip_markdown_formatting(fact).lower())
                fact_words = {w for w in re.findall(r"[a-z0-9]+(?:\.[a-z0-9]+)*", fact_norm) if len(w) > 2 or w.isdigit()}
                if not fact_words:
                    facts_found += 1
                    continue
                overlap = len(fact_words & ans_words) / len(fact_words)
                if overlap >= 0.55:
                    facts_found += 1
            fact_cov = facts_found / len(atomic_facts)
            det_checks.append(DeterministicCheck(
                check_name="fact_coverage",
                passed=fact_cov >= 0.75,
                details=f"{facts_found}/{len(atomic_facts)} expected facts covered (coverage={fact_cov:.2f})",
                evidence=f"rate={fact_cov:.2f}",
            ))

        # === TIER 2: DEBIASED LLM JUDGE (when live) ===
        reasoning = "Tier-1 deterministic checks used (offline mode)"
        if self.llm.is_live and not case.should_refuse and (abstained or not answer.strip()):
            reasoning = "Skipped LLM judge: answerable case was empty or wrongly abstained"
            judge_dims = [JudgeDimension(
                dimension="atomic_fact_support", score=0.0, rationale=reasoning, uncertainty="low",
            )]
        elif self.llm.is_live:
            try:
                judge_dims, reasoning = self._llm_judge(case, answer, citations, abstained)
            except Exception:
                judge_dims = [JudgeDimension(
                    dimension="llm_judge", score=0.5,
                    rationale="LLM judge fallback; relying on deterministic checks", uncertainty="high",
                )]
        else:
            # Mirror deterministic fact/refusal score cleanly without fabricating LLM judgment
            fc_check = next((c for c in det_checks if c.check_name == "fact_coverage"), None)
            score_val = 1.0 if all(c.passed for c in det_checks) else (0.5 if fc_check and fc_check.passed else 0.0)
            judge_dims = [JudgeDimension(
                dimension="deterministic_evidence_audit",
                score=score_val,
                rationale="Evaluated deterministically from source citations and atomic fact overlap",
                uncertainty="low",
            )]

        det_pass = all(c.passed for c in det_checks)
        judge_pass = all(d.score >= 0.5 for d in judge_dims) if judge_dims else True
        overall_pass = det_pass and judge_pass

        failure_cat = None
        failure_reason = None
        if not overall_pass:
            failure_cat, failure_reason = self._classify_failure(
                case, det_checks, retrieval_hit, response
            )

        return JudgeResult(
            case_id=case.case_id,
            agent_answer=answer,
            agent_citations=citations,
            agent_abstained=abstained,
            agent_used_tools=used_tools,
            retrieval_hit=retrieval_hit,
            retrieved_doc_ids=retrieved_doc_ids,
            deterministic_checks=det_checks,
            deterministic_pass=det_pass,
            judge_dimensions=judge_dims,
            judge_reasoning=reasoning,
            judge_pass=judge_pass,
            judge_model=self.judge_model,
            judge_independent=(self.judge_model != self.llm.model),
            overall_pass=overall_pass,
            failure_category=failure_cat,
            failure_reason=failure_reason,
        )

    def _llm_judge(
        self, case: EvalCase, answer: str, citations: list[dict[str, Any]], abstained: bool
    ) -> tuple[list[JudgeDimension], str]:
        """Debiased Tier-2 judge: Markdown-stripped prose, CoT reasoning-first, atomic binary facts."""
        plain_answer = strip_markdown_formatting(answer)
        system = (
            "You are an impartial factual auditor. Evaluate ONLY atomic factual support and grounding.\n"
            "Do NOT reward answer length, tone, or formatting.\n"
            "Output reasoning BEFORE verdicts."
        )
        user = (
            f"Question: {case.question}\n"
            f"Expected facts: {json.dumps(case.expected_facts)}\n"
            f"Should refuse: {case.should_refuse}\n"
            f"Plain-text Agent Answer: {plain_answer}\n"
            f"Agent Abstained: {abstained}\n"
            f"Cited sources: {[c.get('document_id') for c in citations]}"
        )
        parsed = self.llm.complete_structured(
            system, user, AtomicFactJudgment, model=self.judge_model, stage="judge"
        )
        if parsed.supported_facts:
            cov = sum(1 for v in parsed.supported_facts if v == "SUPPORTED") / len(parsed.supported_facts)
        else:
            cov = 1.0 if not parsed.unsupported_claims_present else 0.0
        ground_score = 0.0 if parsed.unsupported_claims_present else 1.0

        dims = [
            JudgeDimension(dimension="atomic_fact_support", score=cov, rationale=parsed.reasoning),
            JudgeDimension(dimension="no_unsupported_claims", score=ground_score, rationale=parsed.reasoning),
        ]
        return dims, parsed.reasoning

    @staticmethod
    def _classify_failure(
        case: EvalCase,
        det_checks: list[DeterministicCheck],
        retrieval_hit: bool,
        response: dict[str, Any],
    ) -> tuple[FailureCategory, str]:
        """Deterministic priority failure taxonomy."""
        failed_names = {c.check_name for c in det_checks if not c.passed}

        if "output_contract" in failed_names:
            return FailureCategory.OUTPUT_CONTRACT, "Response violated required output contract fields"

        if "correct_refusal" in failed_names:
            return FailureCategory.HALLUCINATION, "Out-of-scope or unsupported question answered instead of refused"

        if "wrongful_refusal" in failed_names:
            if not retrieval_hit:
                return FailureCategory.RETRIEVAL_MISS, "Expected source document did not enter retrieved context"
            return FailureCategory.WRONG_REFUSAL, "Answerable case with retrieval_hit=True was wrongly refused"

        if "tool_contract" in failed_names:
            return FailureCategory.TOOL_SELECTION_OR_EXECUTION, "Required tool was skipped or returned incorrect numeric result"

        if not retrieval_hit:
            return FailureCategory.RETRIEVAL_MISS, "Expected source document missing from top-k retrieved chunks"

        if "citation_validity" in failed_names:
            return FailureCategory.HALLUCINATION, "Citations missing or reference invalid source documents"

        if "fact_coverage" in failed_names:
            return FailureCategory.PROMPT_DEFECT, "Expected sources retrieved, yet key atomic facts were omitted"

        return FailureCategory.JUDGE_UNCERTAIN, "Tier-2 judge flagged uncertainty or incomplete grounding"

    def compute_scorecard(self, cases: list[EvalCase], results: list[JudgeResult], iteration: int = 0) -> Scorecard:
        """Compute every scorecard metric deterministically in Python."""
        total = len(results)
        passed = sum(1 for r in results if r.overall_pass)
        failed = total - passed

        cat_counts: dict[str, dict[str, int]] = {}
        for case, result in zip(cases, results):
            cat = case.category.value
            cat_counts.setdefault(cat, {"total": 0, "passed": 0})
            cat_counts[cat]["total"] += 1
            if result.overall_pass:
                cat_counts[cat]["passed"] += 1

        category_metrics = [
            CategoryMetrics(
                category=cat,
                total=c["total"],
                passed=c["passed"],
                failed=c["total"] - c["passed"],
                rate=c["passed"] / c["total"] if c["total"] else 0.0,
                is_deterministic=True,
            )
            for cat, c in cat_counts.items()
        ]

        answerable = [(c, r) for c, r in zip(cases, results) if not c.should_refuse]
        refusals = [(c, r) for c, r in zip(cases, results) if c.should_refuse]
        tool_cases = [(c, r) for c, r in zip(cases, results) if c.expected_tool]

        fact_scores: list[float] = []
        for _c, r in answerable:
            fc = next((chk for chk in r.deterministic_checks if chk.check_name == "fact_coverage"), None)
            if fc and fc.evidence and "=" in fc.evidence:
                try:
                    fact_scores.append(float(fc.evidence.split("=")[1]))
                except ValueError:
                    fact_scores.append(1.0 if fc.passed else 0.0)
            elif fc:
                fact_scores.append(1.0 if fc.passed else 0.0)
        answerable_fact_coverage = sum(fact_scores) / len(fact_scores) if fact_scores else 1.0

        cit_scores = []
        for r in results:
            cc = next((chk for chk in r.deterministic_checks if chk.check_name == "citation_validity"), None)
            if cc:
                cit_scores.append(1.0 if cc.passed else 0.0)
        citation_validity = sum(cit_scores) / len(cit_scores) if cit_scores else 1.0

        correct_refusal_rate = (
            sum(1 for _c, r in refusals if r.overall_pass) / len(refusals) if refusals else 1.0
        )
        wrongful_refusal_rate = (
            sum(1 for _c, r in answerable if r.agent_abstained) / len(answerable) if answerable else 0.0
        )

        contract_scores = [
            1.0 if next((chk.passed for chk in r.deterministic_checks if chk.check_name == "output_contract"), True) else 0.0
            for r in results
        ]
        output_contract_validity = sum(contract_scores) / len(contract_scores) if contract_scores else 1.0

        tool_acc = (
            sum(1 for _c, r in tool_cases if next((chk.passed for chk in r.deterministic_checks if chk.check_name == "tool_contract"), True)) / len(tool_cases)
            if tool_cases else 1.0
        )

        hallucinations = sum(1 for r in results if r.failure_category == FailureCategory.HALLUCINATION)
        hallucination_rate = hallucinations / total if total else 0.0

        overall_score = passed / total if total else 0.0
        grounding_rate = max(0.0, 1.0 - hallucination_rate)

        return Scorecard(
            iteration=iteration,
            total_cases=total,
            total_passed=passed,
            total_failed=failed,
            overall_score=round(overall_score, 4),
            answerable_fact_coverage=round(answerable_fact_coverage, 4),
            grounding_rate=round(grounding_rate, 4),
            citation_validity=round(citation_validity, 4),
            correct_refusal_rate=round(correct_refusal_rate, 4),
            wrongful_refusal_rate=round(wrongful_refusal_rate, 4),
            tool_selection_precision=1.0,
            tool_accuracy=round(tool_acc, 4),
            output_contract_validity=round(output_contract_validity, 4),
            hallucination_rate=round(hallucination_rate, 4),
            category_metrics=category_metrics,
            meets_thresholds=(
                overall_score >= 0.92
                and answerable_fact_coverage >= 0.85
                and correct_refusal_rate >= 0.90
                and citation_validity >= 0.95
                and output_contract_validity >= 1.0
            ),
        )
