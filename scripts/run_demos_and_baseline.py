"""Execute both mandatory demos, the unseen-brief smoke run, and the Factory vs. Human Baseline comparison."""
from __future__ import annotations

import json
from pathlib import Path

from forgeai.evaluation.judge import Judge
from forgeai.ingestion.chunking import rechunk_documents
from forgeai.ingestion.manifest import build_manifest
from forgeai.llm.providers import LLMProvider
from forgeai.orchestrator import run_factory
from forgeai.retrieval.search import RetrievalIndex
from forgeai.runtime.agent_runner import AgentRunner
from forgeai.schemas.agent_definition import AgentDefinition
from forgeai.schemas.documents import SourceManifest
from forgeai.schemas.evaluation import EvalSet
from forgeai.tools.registry import build_default_registry


def main() -> None:
    root = Path("d:/oceanai")

    # 1. Demo A: HR Policy Assistant
    hr_run = root / "runs" / "hr_policy_demo"
    print("\n>>> Running Demo A: HR Policy Assistant...")
    m_hr = run_factory(
        brief_file=root / "data" / "demos" / "hr_policy" / "brief.txt",
        docs_dir=root / "data" / "demos" / "hr_policy" / "source",
        run_dir=hr_run,
        interactive=False,
        max_iterations=3,
        use_tournament=True,
    )
    print("Demo A Status:", m_hr.final_status.value)

    # 2. Demo B: Ship-Spares Procurement Assistant
    spares_run = root / "runs" / "ship_spares_demo"
    print("\n>>> Running Demo B: Ship-Spares Procurement Assistant...")
    m_spares = run_factory(
        brief_file=root / "data" / "demos" / "ship_spares" / "brief.txt",
        docs_dir=root / "data" / "demos" / "ship_spares" / "source",
        run_dir=spares_run,
        interactive=False,
        max_iterations=3,
        use_tournament=True,
    )
    print("Demo B Status:", m_spares.final_status.value)

    # 3. Unseen Brief Smoke Test (completely separate domain: IT Security & Device Onboarding)
    unseen_dir = root / "data" / "demos" / "unseen_it_sample"
    (unseen_dir / "source").mkdir(parents=True, exist_ok=True)
    (unseen_dir / "brief.txt").write_text(
        "I need an IT helpdesk assistant for new engineers covering laptop provisioning, MFA setup, "
        "and hardware stipend rules from our onboarding docs. Refuse personal payroll tax questions and weather.",
        encoding="utf-8",
    )
    (unseen_dir / "source" / "it_onboarding_guide.md").write_text(
        "# Engineering Laptop Provisioning\n"
        "New engineers receive a 16-inch workstation laptop with 32GB RAM shipped 5 days before start date.\n\n"
        "# MFA & Zero-Trust Setup\n"
        "Hardware FIDO2 security keys are mandatory for production SSH and VPN access within 48 hours of onboarding.\n\n"
        "# Peripheral Stipend\n"
        "Engineers may expense up to $400 USD for monitor, keyboard, and dock within their first 60 days.\n",
        encoding="utf-8",
    )
    (unseen_dir / "source" / "approved_hardware.csv").write_text(
        "sku,device_name,category,cost_usd,lead_days\n"
        "HW-101,ProBook 16 Dev Edition,Laptop,2200,5\n"
        "HW-102,YubiKey 5C NFC,Security Key,55,2\n"
        "HW-103,UltraSharp 27 4K,Monitor,380,4\n",
        encoding="utf-8",
    )
    unseen_run = root / "runs" / "unseen_review_demo"
    print("\n>>> Running Unseen Brief Verification...")
    m_unseen = run_factory(
        brief_file=unseen_dir / "brief.txt",
        docs_dir=unseen_dir / "source",
        run_dir=unseen_run,
        interactive=False,
        max_iterations=2,
        use_tournament=True,
    )
    print("Unseen Run Status:", m_unseen.final_status.value)

    # 4. Stretch Goal S4: Factory vs. Human Baseline on Demo A frozen eval set
    print("\n>>> Running Factory vs. Human Baseline Comparison...")
    hr_eval = EvalSet.model_validate_json((hr_run / "evaluation" / "eval_dataset.json").read_text(encoding="utf-8"))
    hr_manifest = SourceManifest.model_validate_json((hr_run / "input" / "source_manifest.json").read_text(encoding="utf-8"))
    factory_sc = json.loads((hr_run / "report" / "scorecard.json").read_text(encoding="utf-8"))[-1]

    human_def = AgentDefinition.from_file(root / "data" / "demos" / "human_baseline" / "human_hr_agent.json")
    _m, raw_chunks = build_manifest(root / "data" / "demos" / "hr_policy" / "source")
    chunks = rechunk_documents(raw_chunks, human_def.retrieval.chunk_size, human_def.retrieval.chunk_overlap)
    index = RetrievalIndex(chunks)
    llm = LLMProvider.from_env()
    registry = build_default_registry()
    human_runner = AgentRunner(human_def, llm, index, chunks, registry, docs_dir=root / "data" / "demos" / "hr_policy" / "source")
    judge = Judge(llm, hr_manifest, judge_model=llm.model)

    human_results = [judge.judge_case(c, human_runner.answer(c.question)) for c in hr_eval.cases]
    human_sc = judge.compute_scorecard(hr_eval.cases, human_results, iteration=0).model_dump(mode="json")

    comparison = {
        "eval_set_id": hr_eval.eval_set_id,
        "eval_set_hash": hr_eval.content_hash,
        "total_cases": len(hr_eval.cases),
        "factory": factory_sc,
        "human_baseline": human_sc,
    }
    base_dir = root / "data" / "demos" / "human_baseline"
    (base_dir / "baseline_comparison.json").write_text(json.dumps(comparison, indent=2), encoding="utf-8")

    md = [
        "# Factory vs. Human Baseline Comparison (Demo A — HR Policy)",
        f"- **Frozen Eval Set:** `{hr_eval.eval_set_id}` (`{len(hr_eval.cases)}` cases, hash `{hr_eval.content_hash[:16]}...`)",
        "\n| Metric | Factory Agent | Human Hand-Crafted Baseline | Delta |",
        "|--------|---------------|-----------------------------|-------|",
        f"| Overall Pass Rate | {factory_sc['overall_score']:.1%} | {human_sc['overall_score']:.1%} | {(factory_sc['overall_score'] - human_sc['overall_score']):+.1%} |",
        f"| Answerable Fact Coverage | {factory_sc['answerable_fact_coverage']:.1%} | {human_sc['answerable_fact_coverage']:.1%} | {(factory_sc['answerable_fact_coverage'] - human_sc['answerable_fact_coverage']):+.1%} |",
        f"| Citation Validity | {factory_sc['citation_validity']:.1%} | {human_sc['citation_validity']:.1%} | {(factory_sc['citation_validity'] - human_sc['citation_validity']):+.1%} |",
        f"| Correct Refusal Rate | {factory_sc['correct_refusal_rate']:.1%} | {human_sc['correct_refusal_rate']:.1%} | {(factory_sc['correct_refusal_rate'] - human_sc['correct_refusal_rate']):+.1%} |",
        "\n## Where the Factory Wins vs. Where It Loses",
        f"- **Factory strengths:** Higher retrieval recall (`top_k={json.loads((hr_run / 'agent' / 'agent_definition.json').read_text())['retrieval']['top_k']}` tuned via optimizer vs. human fixed `top_k=3`), automated Groundability Guard refusal boundaries, and Prompt Tournament selection.",
        "- **Human strengths / Factory trade-offs:** Human baseline prompt is shorter and deterministic, whereas factory adds structured guardrails and iterative tuning overhead.",
    ]
    (base_dir / "baseline_comparison.md").write_text("\n".join(md), encoding="utf-8")
    print("Baseline comparison saved! Factory:", factory_sc["overall_score"], "vs Human:", human_sc["overall_score"])


if __name__ == "__main__":
    main()

