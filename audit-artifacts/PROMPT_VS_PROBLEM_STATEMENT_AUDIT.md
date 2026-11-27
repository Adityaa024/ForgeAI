# Prompt vs. Original Problem Statement Audit

**Authoritative Source:** OceanAI Campus Recruitment Assignment Screenshots (Pages 1–3).

## 1. Discrepancy Check Between Prompts & Official Assignment

| Topic | Official OceanAI Screenshots | Previous Prompts / Audit Prompt | Verdict |
|-------|------------------------------|---------------------------------|---------|
| **Clarifying questions count (R1)** | **"asks the requester at most 5 clarifying questions"** (Page 1, Req #1) | Audit prompt Part 2 §1 wrote *"at least five clarifying questions"*; `FORGEAI_MASTER_PROMPT.md` wrote *"at most five"*. | **Official screenshot is authoritative: AT MOST 5 questions.** Implementation caps at `MAX_QUESTIONS = 5` (asking 4 prioritized questions). |
| **Judge bias defenses (R5)** | *"LLM-as-judge with a local model is fine, but defend it against its known failure modes (position bias, self-preference, verbosity bias) - or combine it with deterministic checks."* | Blueprint PDF recommends both Tier-1 deterministic checks AND Tier-2 Markdown-stripped CoT cross-family judge. | **Aligned.** Implemented hybrid Tier-1 deterministic + Tier-2 debiased judge. |
| **Max optimizer iterations (R6)** | *"Maximum 3 iterations."* | Consistent across all docs (`MAX_ITERATIONS = 3`). | **Aligned.** Hard-enforced at `<= 3`. |
| **Acceptance metric thresholds** | Not numerically mandated by OceanAI (only *"explains its 78% is hired"*). | `FORGEAI_MASTER_PROMPT.md` & `config.py` use configurable targets (0.85, 0.90, 0.95, 1.00). | **Optional engineering target.** Must remain configurable and never be altered post-hoc to manufacture passes. |
| **Tool registry (R3 / Assets)** | *"3-4 tools to choose from: a CSV lookup, a calculator, a keyless public HTTP API (e.g. open-meteo), current date."* | Previous agent implemented all 4 tools in `forgeai/tools/`. | **Aligned.** |
| **UI & Hosting** | Listed under **Stretch goals (optional)**: *"a simple web UI (Streamlit/Gradio) ... hosting ... earn bonus credit"*. | User requested a premium Foundry Workbench UI + Streamlit app. | **Stretch goal.** Must never compromise core CLI / unattended unseen-brief workflow. |
| **Foundry Workbench / FastAPI / Playwright / 100% coverage** | Not mandated in OceanAI brief; added as engineering rigor & hackathon differentiators. | Added in user build prompt & audit prompt. | **Engineering quality standard**, distinct from OceanAI core pass/fail criteria. |

