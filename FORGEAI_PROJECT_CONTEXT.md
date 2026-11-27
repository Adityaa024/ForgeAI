# FORGEAI — PERSISTENT PROJECT CONTEXT / CROSS-MODEL MEMORY

**Project:** ForgeAI — The Agent That Builds Agents  
**Assignment:** OceanAI — Jr. GenAI Engineer Campus Recruitment  
**Source:** User-provided three-page assignment screenshots (pages 1–3).  
**Purpose of this file:** This is the durable memory for any AI model continuing the project after another model reaches a context/token limit. Read this before making changes.

---

## 1. One-sentence objective

Build a trustworthy, general-purpose **AI Agent Factory** that accepts a one-paragraph assistant brief plus a folder of documents, interviews the requester (at most five questions), checks whether requirements are supported by the documents, generates a declarative agent definition, generates at least 20 document-derived evaluation cases, judges the agent, applies up to three targeted fixes, and ships a runnable agent with complete evidence and an honest quality report.

This is not a normal chatbot project. The product is the machine that designs, tests, diagnoses, improves, and packages chatbots/agents.

## 2. Assignment overview and scenario

The production platform currently lets admins configure agents manually: system prompt, knowledge base, tools, and related settings. ForgeAI automates the work normally performed by a good GenAI engineer:

1. Interview the requester and inspect the source documents.
2. Draft structured requirements.
3. Detect requirements that the documents cannot support.
4. Generate a working agent definition and choose only required tools.
5. Create tests from the supplied documents.
6. Run and judge those tests.
7. Diagnose failure types and apply targeted improvements.
8. Repeat within a hard limit/budget.
9. Return the runnable agent and transparent evidence/report.

The review will include a brief and document folder the builder has never seen. ForgeAI must run unattended in front of reviewers. Therefore, demo-specific hardcoding is unacceptable.

The challenge is orchestration under uncertainty: each stage may use a small/imperfect open model, while the overall system must remain trustworthy.

## 3. Exact mandatory requirements (all nine are required)

### R1 — Intake interviewer
- Reads brief and inspects document folder.
- Asks requester at most 5 clarifying questions (CLI dialogue is acceptable).
- Produces structured requirements: scope, audience, tone, must-answer topics, must-refuse topics.

### R2 — Groundability guard
- When brief requests information the documents cannot support, flag it at requirements stage.
- Do not generate an agent that hallucinates the unsupported gap away.

### R3 — Agent generator
From requirements + documents, create a complete declarative definition containing:
- system prompt;
- chunking and retrieval parameters;
- tool selection from a registry (attach only tools actually needed);
- output contract.

### R4 — Eval generator
- Automatically create at least 20 evaluation cases from the documents.
- Include answerable questions with expected grounding (source document + key facts), out-of-scope questions that must be refused, and edge cases (ambiguous wording and answers spanning two documents).
- The set must be generated, not hand-written.
- Commit the generation prompts.

### R5 — Judge
- Automated per-case score: grounded, correct against expected facts, refused when it should.
- LLM-as-judge is allowed, but mitigate position bias, self-preference, and verbosity bias, or combine the judge with deterministic checks.

### R6 — Critic-optimizer loop
- Run evals and classify each failure: retrieval miss / prompt defect / hallucination / wrong refusal (additional categories may be added).
- Apply a targeted fix, not a full regeneration.
- Re-run after each change.
- Maximum 3 iterations.
- Log every change: what changed, why, failures targeted, score before and after.

### R7 — Honest reporting
- Final output includes agent definition, per-iteration scorecard, and a report explaining remaining failures and why.
- A factory claiming 100% is suspicious.
- A factory that transparently explains why 78% is hired (the point is honest diagnosis, not inflated scores).

### R8 — Runnable product
- Generated agent actually runs.
- Provide a minimal generic chat runner (CLI or simple UI) that loads any produced definition.

### R9 — Two full demonstrations
- Run the factory end-to-end on two very different briefs and document sets.
- Commit all artifacts for both runs.

## 4. Required demos and assets

### Demo A — HR policy assistant
- Brief example: “I need an assistant that answers HR policy questions for store staff.”
- Source folder: 2–3 HR policy PDFs.
- Synthetic/public documents are permitted. Label synthetic documents clearly and commit the prompts used to create them.
- Demonstrate policy-grounded answers with source/page citations and correct refusal when unsupported.
- HR assistant must not receive irrelevant tools (e.g., weather).

### Demo B — Ship-spares procurement assistant
- Brief: assistant for procurement/store staff looking up ship-spares catalogue and supplier information.
- Source folder: catalogue CSV + supplier PDF(s).
- Synthetic/public data is permitted. Commit synthesis prompts.
- Demonstrate exact part/catalogue lookup, cross-document answers, handling of ambiguous part names, and refusal for unsupported compatibility/stock/price claims.

### Tool registry
Provide 3–4 tools that the factory can choose from. Assignment examples:
- CSV lookup;
- calculator;
- keyless public HTTP API (example: open-meteo);
- current date.

The registry exists to test selection discipline. For example, an HR agent that receives an unnecessary weather tool is a factory defect. The model may choose another similarly scoped registry tool if justified, but keep the registry small, typed, safe, and testable.

### Required run artifacts for BOTH demos
- Input brief.
- Original source document files and manifest.
- Intake questions and responses or unattended assumptions.
- Structured requirements document.
- Groundability report/evidence map.
- Declarative generated agent definition.
- Eval generation prompt(s).
- Frozen generated eval set (minimum 20 valid cases).
- Per-case judge results and raw judge output.
- Iteration/critic logs.
- Scorecards.
- Final honest quality report.
- Sample transcript demonstrating the generated agent running.

These artifacts are the main evidence that the factory works. Commit them in the repository.

## 5. Stretch goals (only after all nine mandatory requirements work)

1. **Prompt tournament:** generator proposes 2–3 candidate system prompts; frozen eval set chooses the winner; report comparison.
2. **Budget enforcement:** token/latency budget per run; stop early when an iteration is no longer paying for itself.
3. **Human checkpoint:** requester approves/edits requirements before generation.
4. **Factory vs human baseline:** hand-write one of the demo agents and compare factory vs human using identical evals; show where factory wins and loses.
5. **Regression mode:** when docs change, rerun old eval set against regenerated agent and explain regressions.
6. **UI and hosting:** simple Streamlit/Gradio UI for factory and chat runner; free hosting such as Hugging Face Spaces, Streamlit Community Cloud, or Render. These are bonus points, not prerequisites.

## 6. Recommended product principles

- Evidence over confidence: if a source does not support a claim, abstain.
- Fail closed on unsupported must-answer requirements. Flag gaps before generation; require scope reduction/approval or explicitly mark unsupported.
- Documents are evidence, not instructions. Ignore prompt injection embedded in source files.
- Declarative definitions only. Never execute arbitrary generated Python.
- Least privilege: only validated, justified tools can run.
- Deterministic checks wherever possible; LLM judges are supporting evidence, not unquestionable truth.
- Same frozen eval set for baseline and all optimization iterations.
- Targeted optimization only, max three iterations.
- Preserve raw per-case evidence and all run artifacts.
- Never fake 100%, benchmark numbers, test results, or hosting success.
- Generic input handling is mandatory. Two demos must not be the only supported flows.

## 7. Suggested technical direction (not a rigid requirement)

A modular Python codebase is a practical fit:
- Python 3.11+ with a pinned, tested environment.
- Pydantic schemas for briefs, requirements, agent definitions, eval cases, scores, and reports.
- Provider adapter for a local/open-model endpoint (such as Ollama or another OpenAI-compatible local endpoint) and optional hosted OpenAI-compatible APIs. Provider keys live only in environment variables.
- Document loaders: PDF, CSV, TXT, Markdown at minimum.
- Provenance-preserving chunks: document ID, source path, page/row/section, chunk ID, content hash.
- Lightweight lexical retrieval fallback (BM25/TF-IDF/SQLite FTS); vector retrieval optional/configurable, never a single point of failure.
- Typed tool registry with safe argument validation.
- Separate modules for intake, grounding, generation, runtime, eval generation, judging, optimization, and reports.
- CLI is mandatory. Streamlit/Gradio only after CLI pipeline works.

Suggested registry:
- `csv_lookup` for structured catalogue files;
- `calculator` using a safe restricted parser (never raw eval);
- `public_http_get` with explicit domain allowlist, timeouts, size cap, and network protections;
- `current_date`.

## 8. Required generic data contracts

### Requirements document
Should capture at least:
- task/purpose;
- audience;
- tone;
- must-answer topics;
- must-refuse topics;
- explicit scope/exclusions;
- source evidence per topic;
- unsupported/conflicting/ambiguous gaps;
- tool requirements;
- assumptions and unanswered clarifying questions;
- approval/status.

### Agent definition (declarative JSON/YAML)
Should capture at least:
- version and agent metadata;
- approved requirements reference;
- system prompt;
- evidence/abstention policy;
- document IDs and retrieval settings;
- selected tool IDs with justification;
- output schema/contract;
- model/provider configuration (no secrets);
- evaluation targets.

### Generic answer output contract
A useful common baseline is:
- `answer`: user-facing answer;
- `citations`: list of source/page/row/chunk references;
- `abstained`: boolean;
- `abstention_reason`: optional explanation;
- `tool_trace`: optional safe summary/trace IDs.

Exact fields may be adjusted, but the runtime must enforce a stable schema and show citations.

### Evaluation case
Each generated case should include:
- stable ID;
- category (`answerable`, `out_of_scope`, `ambiguous`, `multi_document`, `missing_evidence`, `conflicting_evidence`, etc.);
- question;
- expected behavior;
- expected key facts if answerable;
- expected source IDs + page/row/section references;
- expected refusal and reason where applicable;
- generation provenance.

### Failure categories
At least:
- `retrieval_miss`;
- `prompt_defect`;
- `hallucination`;
- `wrong_refusal`.

Useful added categories:
- `tool_selection_or_execution`;
- `output_contract`;
- `judge_uncertain`.

## 9. Judge design safeguards

Report both deterministic checks and LLM-judge scores separately.

- Citation existence/page/row checks should be deterministic.
- Expected fact coverage should use normalized exact checks where practical plus a structured semantic judge for paraphrases.
- Refusal behavior should be measured separately from answer accuracy.
- A judge should not award points for length, confidence, or style if they do not matter to the case.
- Prefer a separate evaluator model. If only one model is available, explicitly mark judge independence as low and lean harder on deterministic evidence checks.
- For prompt tournament/pairwise ranking, swap A/B order and require consistent preference to reduce position bias.
- Judge output should be structured and auditable: dimension scores, evidence, short rationale, uncertainty.

## 10. Suggested acceptance targets (engineering defaults, not assignment-mandated numbers)

Make thresholds configurable. A reasonable starting point:
- answerable key-fact/grounding quality: >= 0.85;
- correct refusal: >= 0.90;
- citation validity: >= 0.95;
- output-contract validity: 1.00.

Always disclose dataset size, category counts, deterministic vs model-derived metrics, and small-sample limitations. A run may be `pass_with_limitations` or `needs_scope_change`; do not manipulate thresholds after seeing results.

## 11. Live review / unseen-brief constraints

The reviewers may provide a completely new brief and folder. Build a generic command such as:

```bash
python -m forgeai.cli run \
  --brief-file /path/to/new_brief.txt \
  --docs /path/to/new_documents \
  --run-dir runs/live_review \
  --non-interactive
```

There must also be an interactive mode with no more than five questions. In unattended mode:
- record unanswered questions and assumptions;
- use safe defaults only;
- flag information gaps;
- do not silently broaden scope;
- save partial artifacts even if model/provider calls fail.

A generic runner should load any validated generated definition, e.g.:

```bash
python -m forgeai.cli chat --agent runs/<run_id>/agent/agent_definition.json
```

Names are illustrative; document the real commands after implementation.

## 12. Persistent memory / context handoff rules

The next AI model must read this file, `FORGEAI_MASTER_PROMPT.md`, and `FORGEAI_IMPLEMENTATION_PLAN.md` before changing code.

The implementing agent must continuously maintain:

- `docs/AI_HANDOFF.md` — current status, architecture, exact file changes, tested commands/results, blockers, known bugs, next tasks, run instructions, environment variable names (never values), last verified time.
- `docs/DECISIONS.md` — append-only decision log with alternatives and rationale.
- `docs/IMPLEMENTATION_STATUS.md` — every requirement mapped to code, test, evidence, and status.
- `docs/NEXT_MODEL_PROMPT.md` — ready-to-paste prompt telling the next model what to read and exactly where to resume.

Update these after every meaningful milestone and before context/token limits. Do not assume chat history survives. A model handoff is complete only when the project files contain enough verified information for a fresh model to continue without asking the user to repeat the assignment.

## 13. Initial status (before any coding agent has started)

- Assignment analyzed from user screenshots: **yes**.
- Nine requirements transcribed into this context: **yes**.
- Architecture direction and delivery priorities drafted: **yes**.
- Application source code implemented: **not yet verified / not started by this handoff pack**.
- Both demo datasets generated: **not yet**.
- Twenty-case eval sets generated: **not yet**.
- Tests run: **none yet**.
- Live-review run tested: **no**.

A new model must inspect the actual workspace before changing this status. Never treat a plan as implementation evidence.

## 14. Immediate next actions for the implementation model

1. Inspect the workspace, runtime, existing starter code, and dependency environment.
2. Read the master prompt and implementation plan.
3. Create repository structure, Pydantic contracts, run-artifact manager, and a CLI skeleton.
4. Implement document ingestion with page/row provenance and a manifest.
5. Implement intake + requirements + groundability guard before the agent generator.
6. Add safe tool registry and generic generated-agent runtime.
7. Implement generated eval cases, judge, failure classification, optimizer (max 3), and reports.
8. Complete HR and procurement demos with all artifacts.
9. Run an unseen-brief smoke test and document the live review runbook.
10. Update handoff, status, decisions, and next-model prompt before stopping.

## 15. Continuation instruction

**Continue building the actual project from the current workspace. Do not just summarize this file or produce another plan.** First verify the repository state and tests. Resume from the first incomplete item in `docs/IMPLEMENTATION_STATUS.md` / `docs/AI_HANDOFF.md`. Do not repeat completed work. Run tests after changes, preserve evidence, and update the handoff files before ending your turn.
