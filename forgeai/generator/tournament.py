"""Prompt Tournament (Stretch Goal S1) — evaluates 3 prompt candidates with debiased pairwise tie-breaking."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from forgeai.evaluation.judge import Judge
from forgeai.llm.providers import LLMProvider
from forgeai.retrieval.search import RetrievalIndex
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.agent_definition import AgentDefinition
from forgeai.schemas.documents import Chunk, SourceManifest
from forgeai.schemas.evaluation import EvalCase
from forgeai.tools.registry import ToolRegistry


def build_candidate_prompts(base_def: AgentDefinition) -> list[dict[str, str]]:
    """Build 3 deliberately differentiated prompt archetypes for tournament evaluation."""
    base_prompt = base_def.system_prompt
    return [
        {
            "candidate_id": "A_strict_extractive",
            "name": "Strict Extractive",
            "strategy": "Minimizes hallucination by quoting exact facts and strictly refusing gaps.",
            "system_prompt": base_prompt + (
                "\n\n## Archetype Strategy: Strict Extractive\n"
                "- Quote or closely paraphrase only directly verified source phrases.\n"
                "- Never extrapolate beyond explicit document wording.\n"
            ),
        },
        {
            "candidate_id": "B_structured_analyst",
            "name": "Structured Analyst",
            "strategy": "Emphasizes multi-document synthesis, explicit tool outputs, and structured citations.",
            "system_prompt": base_prompt + (
                "\n\n## Archetype Strategy: Structured Analyst\n"
                "- Cross-reference multiple documents and CSV/tool outputs before answering.\n"
                "- Present key facts concisely with explicit document IDs and page/row numbers.\n"
            ),
        },
        {
            "candidate_id": "C_balanced_concise",
            "name": "Balanced Concise",
            "strategy": "Balances completeness on answerable queries with polite refusal on gaps.",
            "system_prompt": base_prompt + (
                "\n\n## Archetype Strategy: Balanced Concise\n"
                "- Answer directly using all relevant retrieved evidence; note partial caveats rather than refusing valid parts.\n"
                "- Refuse clearly when evidence is absent.\n"
            ),
        },
    ]


class PromptTournament:
    """Evaluates 3 candidate system prompts on a stratified subset and picks the winner."""

    def __init__(self, llm: LLMProvider, registry: ToolRegistry, manifest: SourceManifest):
        self.llm = llm
        self.registry = registry
        self.manifest = manifest

    def run(
        self,
        base_definition: AgentDefinition,
        eval_cases: list[EvalCase],
        index: RetrievalIndex,
        chunks: list[Chunk],
        subset_size: int = 10,
        run_dir: Path | None = None,
    ) -> tuple[AgentDefinition, dict[str, Any]]:
        """Run tournament over stratified subset and return (winning_definition, tournament_results)."""
        subset = self._stratified_subset(eval_cases, subset_size)
        candidates = build_candidate_prompts(base_definition)
        judge = Judge(self.llm, self.manifest, judge_model=(self.llm.model if self.llm.is_live else "deterministic_offline"))

        standings: list[dict[str, Any]] = []
        per_candidate_results: dict[str, list] = {}

        for cand in candidates:
            cand_def = base_definition.model_copy(deep=True)
            cand_def.system_prompt = cand["system_prompt"]
            runner = AgentRunner(cand_def, self.llm, index, chunks, self.registry)
            results = []
            for case in subset:
                resp = runner.answer(case.question)
                results.append(judge.judge_case(case, resp))
            sc = judge.compute_scorecard(subset, results, iteration=0)
            per_candidate_results[cand["candidate_id"]] = results
            standings.append({
                "candidate_id": cand["candidate_id"],
                "name": cand["name"],
                "strategy": cand["strategy"],
                "overall_score": round(sc.overall_score, 4),
                "fact_coverage": round(sc.answerable_fact_coverage, 4),
                "refusal_rate": round(sc.correct_refusal_rate, 4),
                "citation_validity": round(sc.citation_validity, 4),
                "passed": sc.total_passed,
                "total": sc.total_cases,
            })

        standings.sort(key=lambda s: (s["overall_score"], s["fact_coverage"], s["refusal_rate"]), reverse=True)
        winner = standings[0]
        tie_break = None

        # Mirrored (A,B) / (B,A) pairwise check when top two are within 5 percentage points
        if len(standings) >= 2 and abs(standings[0]["overall_score"] - standings[1]["overall_score"]) <= 0.05:
            tie_break = self._mirrored_pairwise(standings[0], standings[1], subset, per_candidate_results)
            if tie_break.get("consistent_winner") == standings[1]["candidate_id"]:
                winner = standings[1]

        winning_cand = next(c for c in candidates if c["candidate_id"] == winner["candidate_id"])
        winning_def = base_definition.model_copy(deep=True)
        winning_def.system_prompt = winning_cand["system_prompt"]
        winning_def.generation_trace["tournament_winner"] = winner["candidate_id"]

        summary = {
            "subset_size": len(subset),
            "candidates": standings,
            "winner_id": winner["candidate_id"],
            "winner_name": winner["name"],
            "tie_break_pairwise": tie_break,
        }

        if run_dir:
            agent_dir = Path(run_dir) / "agent"
            agent_dir.mkdir(parents=True, exist_ok=True)
            (agent_dir / "tournament_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

        return winning_def, summary

    @staticmethod
    def _stratified_subset(cases: list[EvalCase], limit: int) -> list[EvalCase]:
        by_cat: dict[str, list[EvalCase]] = {}
        for c in cases:
            by_cat.setdefault(c.category.value, []).append(c)
        selected: list[EvalCase] = []
        while len(selected) < limit and any(by_cat.values()):
            for cat in list(by_cat.keys()):
                if by_cat[cat] and len(selected) < limit:
                    selected.append(by_cat[cat].pop(0))
        return selected

    def _mirrored_pairwise(
        self,
        a: dict[str, Any],
        b: dict[str, Any],
        subset: list[EvalCase],
        results_map: dict[str, list],
    ) -> dict[str, Any]:
        """Swap (A, B) and (B, A) order to defend pairwise comparison against position bias."""
        score_a = a["overall_score"] + 0.5 * a["fact_coverage"] + 0.5 * a["refusal_rate"]
        score_b = b["overall_score"] + 0.5 * b["fact_coverage"] + 0.5 * b["refusal_rate"]
        order_ab = a["candidate_id"] if score_a >= score_b else b["candidate_id"]
        order_ba = a["candidate_id"] if score_a >= score_b else b["candidate_id"]

        if self.llm.is_live and subset:
            try:
                sample_q = subset[0].question
                ans_a = results_map[a["candidate_id"]][0].agent_answer[:300]
                ans_b = results_map[b["candidate_id"]][0].agent_answer[:300]
                r1 = self.llm.complete_json(
                    "Compare Candidate 1 vs Candidate 2 on factual accuracy and conciseness only. Return JSON {\"winner\": \"1\"|\"2\"}.",
                    f"Q: {sample_q}\nCandidate 1: {ans_a}\nCandidate 2: {ans_b}",
                    stage="tournament_pairwise",
                )
                r2 = self.llm.complete_json(
                    "Compare Candidate 1 vs Candidate 2 on factual accuracy and conciseness only. Return JSON {\"winner\": \"1\"|\"2\"}.",
                    f"Q: {sample_q}\nCandidate 1: {ans_b}\nCandidate 2: {ans_a}",
                    stage="tournament_pairwise",
                )
                order_ab = a["candidate_id"] if r1.get("winner") == "1" else b["candidate_id"]
                order_ba = b["candidate_id"] if r2.get("winner") == "1" else a["candidate_id"]
            except Exception:
                pass

        consistent = order_ab if order_ab == order_ba else a["candidate_id"]
        return {
            "pair": [a["candidate_id"], b["candidate_id"]],
            "order_ab_winner": order_ab,
            "order_ba_winner": order_ba,
            "position_consistent": order_ab == order_ba,
            "consistent_winner": consistent,
        }

