# ForgeAI — The Agent That Builds Agents

**ForgeAI** is a deterministic, trustworthy **AI Agent Factory** built for the OceanAI Jr. GenAI Engineer assignment. Given a one-paragraph natural-language brief and a folder of source documents (PDF, CSV, TXT, Markdown), it autonomously produces a declarative, tested AI agent with full provenance, groundability checks, frozen evaluations, surgical optimization logs, an honest quality report, and the **Foundry Workbench** web UI.

---

## Core Capabilities (All 9 OceanAI Requirements + 6 Stretch Goals)

1. **Intake Interviewer (`forgeai/intake/interviewer.py`)**: Deterministic `CorpusInventory` profiler + `<= 5` prioritized clarifying questions; supports interactive CLI and `--non-interactive` / `--unattended` modes.
2. **Two-Layer Groundability Guard (`forgeai/grounding/guard.py`)**: Hybrid search probe + quote-verified checking; automatically flags `UNSUPPORTED` requirements (e.g., live HRIS PTO balances, weather) and moves them to `must_refuse_topics` before generation.
3. **Declarative Agent Generator & Tool Gatekeeper (`forgeai/generator/`)**: Emits JSON + YAML `AgentDefinition` (never executable code) with least-privilege `ToolGatekeeper` blocking irrelevant tools (e.g., HR agent strictly excludes weather/CSV).
4. **Stratified Eval Generator (`forgeai/evaluation/eval_generator.py`)**: Auto-creates `>= 20` corpus-derived test cases (`answerable`, `multi_document`, `tool_required`, `ambiguous`, `out_of_scope`, `missing_evidence`), deduplicates, and freezes with SHA-256.
5. **Hybrid Debiased Judge (`forgeai/evaluation/judge.py`)**: Tier-1 deterministic checks (`output_contract`, `citation_validity`, `retrieval_hit`, `refusal_gating`, `tool_contract`, `fact_coverage`) + Tier-2 Markdown-stripped, CoT-first atomic judge.
6. **Surgical Critic-Optimizer (`forgeai/optimization/critic_optimizer.py`)**: Priority failure classifier, targeted diff patches (max 3 iterations), and automatic regression rollback on score drop or hallucination spikes.
7. **Honest Reporting (`forgeai/reporting/final_report.py`)**: 6-section Markdown & JSON report computed deterministically in Python — discloses remaining failures, low judge independence when applicable, and tool attachment rationale.
8. **Generic Agent Runner (`forgeai/runtime/agent_runner.py`)**: Loads any JSON/YAML `AgentDefinition` with strict runtime tool whitelisting, SQLite FTS5 BM25 + TF-IDF RRF hybrid retrieval, and `<untrusted_evidence>` prompt-injection isolation.
9. **Two Full Demonstrations + Unseen Brief (`runs/`)**:
   - `runs/hr_policy_demo/` — 3 multi-page table-rich HR policy PDFs (`tools: []`, catches PTO & weather traps).
   - `runs/ship_spares_demo/` — Spares catalogue CSV + 2 supplier PDFs (`tools: ['csv_lookup', 'calculator', 'current_date']`, excludes weather).
   - `runs/unseen_review_demo/` — Fresh unseen IT onboarding brief & corpus run unattended.
   - **Stretch Goals**: Prompt Tournament (`tournament.py`), Token/Latency Budget Ledger (`budget.py`), Human Checkpoint (`checkpoint.py`), Factory vs. Human Baseline (`data/demos/human_baseline/`), SHA-256 Corpus Regression Mode (`regression.py`), and **Foundry Workbench Web UI** (`forgeai/web/`) + Streamlit companion (`app/streamlit_app.py`).

---

## Quick Start

```bash
# Install
pip install -e ".[dev]"

# Run ForgeAI on an unseen brief (unattended)
python -m forgeai.cli run \
  --brief-file data/demos/hr_policy/brief.txt \
  --docs data/demos/hr_policy/source \
  --run-dir runs/hr_demo_local \
  --non-interactive

# Chat with any generated agent
python -m forgeai.cli chat --agent runs/hr_policy_demo/agent/agent_definition.json

# View honest quality report & validate artifacts
python -m forgeai.cli report --run-dir runs/hr_policy_demo
python -m forgeai.cli validate --run-dir runs/hr_policy_demo

# Run SHA-256 corpus regression
python -m forgeai.cli regress --prev-run runs/hr_policy_demo --new-docs /path/to/updated_docs

# Launch the Foundry Workbench Web UI
python -m forgeai.cli ui --port 8501
```

## Running Tests & Coverage

```bash
pytest tests/ --cov=forgeai --cov-report=term-missing -v
```
