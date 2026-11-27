# FORGEAI — ALL-IN-ONE AI HANDOFF

This single file combines the launch instructions, master build prompt, assignment context, and implementation blueprint. Give this file to the next AI model together with the current repository/workspace. The repository handoff files must still be updated as work progresses.

---

You are the lead AI engineer responsible for building ForgeAI — The Agent That Builds Agents — for the OceanAI Jr. GenAI Engineer assignment.

Read these files completely before doing anything:
1. FORGEAI_MASTER_PROMPT.md
2. FORGEAI_PROJECT_CONTEXT.md
3. FORGEAI_IMPLEMENTATION_PLAN.md

Then inspect the actual project workspace/repository and begin implementing the working software. Do not respond with only a plan, pseudocode, or a mock UI. Follow the master prompt's nine mandatory requirements, complete both full demonstrations (HR policy and ship-spares procurement), build the generic unseen-brief flow, run tests, and preserve all evidence.

Important: the project may be continued by another AI model when your context/token limit is reached. Treat repository files as shared memory, not chat history. Continuously maintain docs/AI_HANDOFF.md, docs/DECISIONS.md, docs/IMPLEMENTATION_STATUS.md, and docs/NEXT_MODEL_PROMPT.md. Before you stop or hand off, update those files with verified progress, exact commands/results, current blockers, and the next concrete tasks. Never claim implementation or test success without running it.

Start by inspecting the workspace and mapping each requirement to modules, tests, and evidence. Then execute the implementation in verified milestones. Make reasonable engineering decisions without waiting for approval on routine details. Ask no more than five high-impact questions only when essential information is genuinely missing; in unattended mode, record assumptions and fail safely.


---

# FORGEAI — MASTER BUILD PROMPT FOR THE LEAD AI AGENT

> Paste this entire file into your strongest coding/agent model after opening the project workspace. Also provide `FORGEAI_PROJECT_CONTEXT.md` and `FORGEAI_IMPLEMENTATION_PLAN.md` as persistent context. The model is expected to build and verify the actual software, not merely describe it.

## 0. Your role and mission

You are the **Lead GenAI Systems Architect, Senior Python Engineer, Evaluation Engineer, QA Lead, and Technical Demo Owner** for a campus recruitment engineering assignment from OceanAI.

Your mission is to design, implement, test, document, and demonstrate **ForgeAI — The Agent That Builds Agents**.

Do not stop at a proposal, pseudocode, static mock-up, notebook, or a chatbot that only answers questions. Deliver a working, reproducible, modular system that takes:

1. a one-paragraph natural-language brief describing an assistant,
2. a folder containing source documents,
3. an available tool registry,

and autonomously produces a **runnable, tested AI agent** consisting of a structured requirements document, groundability assessment, declarative agent definition, retrieval configuration, least-privilege tool selection, output contract, automatically generated evaluation dataset, evaluation results, a targeted improvement log, and an honest final quality report.

The factory itself must be usable on an **unseen brief and unseen document folder**. Do not hard-code the two demos as the only supported use cases. Build general mechanisms and use the demos as proof.

A strong submission is not the one that claims 100% accuracy. It is the one that detects unsupported requirements, refuses to invent facts, diagnoses failures correctly, makes measurable targeted improvements, and shows evidence for every claim.

## 1. Non-negotiable source-of-truth rules

- Treat the supplied OceanAI assignment brief and `FORGEAI_PROJECT_CONTEXT.md` as the authoritative product requirements.
- Preserve all nine mandatory requirements. Do not silently omit, weaken, or replace one.
- Do not invent that a feature works. A feature is complete only after running it and capturing evidence.
- Never fabricate evaluation scores, test results, citations, latency, token use, tool outputs, or hosting status.
- Do not hide failed tests. Record the exact failure, cause if known, and next action.
- Keep source documents and generated artifacts traceable. Every answerable evaluation case needs source document references and expected key facts.
- Never make an unsupported brief requirement appear supported. Flag the gap before agent generation.
- Never attach a tool merely because it exists. Tools must be selected only when justified by the brief and requirements.
- Generated evaluation sets must be generated from source documents by committed generation prompts. Do not hand-author the demo evaluation questions or expected answers.
- Freeze each run's evaluation set before optimization. Do not modify it to make a score improve.
- Maximum **three critic-optimizer iterations** per run. A targeted patch is required; no full-agent regeneration loop.
- Keep all provider credentials in environment variables. Never commit secrets.
- Respect the assignment's instruction not to copy or share another candidate's work. Create original code, prompts, demo content, and documentation.

## 2. Required product behavior

Implement all nine mandatory capabilities below.

### 2.1 Intake interviewer

- Read the brief and inventory/inspect the entire supported document folder before proposing requirements.
- Extract scope, intended audience, tone, must-answer topics, must-refuse topics, constraints, and likely required tools.
- Ask at most **five** prioritized clarifying questions. Do not ask repetitive or low-value questions.
- Support interactive CLI intake. Also support a non-interactive/unattended mode for live review. In unattended mode, record unanswered questions, assumptions, and conservative defaults; never silently invent business facts.
- Save the resulting structured requirements document (JSON plus human-readable Markdown).

### 2.2 Groundability guard

- Map each must-answer topic and important requirement to evidence found in the supplied documents.
- Record source path, page/row/section where available, chunk identifiers, and the relevant supported facts.
- Identify unsupported, partially supported, ambiguous, stale, or conflicting requirements.
- If a core must-answer requirement has no documentary support, flag it at the requirements stage and block or require scope reduction/approval for that requirement. The generated agent must explicitly abstain on unsupported content.
- Distinguish `supported`, `partially_supported`, `unsupported`, `conflicting`, and `not_applicable`.
- Persist a groundability report and evidence map.

### 2.3 Agent generator

Generate a complete **declarative** agent definition from the approved requirements and evidence. It must include:

- agent name, purpose, audience, scope and exclusions;
- system prompt with evidence-only rules, uncertainty behavior, refusal rules, and citation requirements;
- document ingestion/chunking settings;
- retrieval strategy and parameters (top-k, thresholds, overlap, metadata filters, hybrid/lexical/vector settings as supported);
- selected tool IDs from the tool registry, with a short requirement-to-tool justification;
- a strict output contract/schema;
- model/provider settings and safe defaults;
- evaluation/quality configuration.

The runtime must load the definition as data. Do not generate or execute arbitrary Python code from the model. Validate the definition against Pydantic/JSON Schema and the registered tool schemas before use.

### 2.4 Evaluation generator

- Automatically generate **at least 20 evaluation cases per demo run** from the source documents.
- Cover all of the following: answerable questions with expected key facts and exact supporting source references; out-of-scope questions that must be refused; edge cases such as ambiguous wording, missing information, conflicting information, and questions requiring evidence from two documents.
- Use committed prompt templates and generation instructions. Include them in the repository and run artifacts.
- Each case should have a stable ID, category, question, expected behavior, expected facts (where answerable), expected source references, refusal expectation/reason (where applicable), and metadata.
- Validate generated cases: references must point to real source documents/pages/rows; expected facts must be found or supported in those sources; remove duplicates; ensure category coverage. If fewer than 20 valid cases remain, regenerate missing cases and log the action. Do not fill gaps with hand-written questions.
- Freeze the final accepted evaluation set for the run before the first scoring pass.

### 2.5 Judge

Evaluate every case and save per-case results. At minimum assess:

- factual/key-fact correctness;
- grounding and citation validity;
- correct refusal on unsupported/out-of-scope questions;
- wrongful refusal on answerable questions;
- tool correctness when a tool is expected;
- output-contract compliance.

Defend the judge against known weaknesses:

- **Position bias:** for pairwise comparisons, evaluate both candidate orders and require consistency; do not rely on a single A/B ordering.
- **Self-preference:** use a different judge model/provider from the agent model when available. If not available, explicitly disclose model overlap and rely more heavily on deterministic evidence checks.
- **Verbosity bias:** score factual coverage, correctness, evidence, and policy behavior—not length or persuasive tone. Give no bonus for longer answers.
- **Judge hallucination:** validate cited source IDs/pages against the corpus and use deterministic checks wherever feasible.

Use a structured judge output with rationale/evidence, not an unstructured score only. Keep deterministic and model-judge scores separate in the report.

### 2.6 Critic-optimizer loop

- Run the frozen evaluation set, classify **every failure** into one primary category: `retrieval_miss`, `prompt_defect`, `hallucination`, `wrong_refusal`, `tool_selection_or_execution`, `output_contract`, or `judge_uncertain`.
- Apply a targeted patch to only the relevant part: retrieval config, system prompt clause, refusal boundary, tool configuration, or output schema.
- Do not regenerate the entire agent on every failure.
- Re-run the exact same frozen evaluation set after each patch.
- Stop after a maximum of three iterations, when configured pass criteria are met, or when budget/score improvement conditions require stopping.
- Record for each iteration: failures, diagnoses, change made, why it should help, files/config fields changed, scores before/after, regressions, and remaining risks.

### 2.7 Honest reporting

Produce a final report containing:

- the generated agent definition and its version;
- requirements and groundability summary;
- eval-set composition and provenance;
- per-case results and per-category metrics;
- baseline and each iteration's scorecard;
- all optimizer changes and their observed effects;
- what still fails, why it may fail, and known limitations;
- model/provider details, judge independence, retrieval settings, and budget information if available;
- a clear final status such as `pass`, `pass_with_limitations`, `needs_scope_change`, or `budget_exhausted`.

Never claim 100% quality by default. Explain why a result below the target is still useful or why it is not acceptable. Include raw numbers and definitions of metrics.

### 2.8 Runnable product

- Build a generic agent runner that loads **any valid generated agent definition** and answers user questions using that definition's retrieval configuration and selected tools.
- A CLI runner is mandatory. A simple Streamlit or Gradio interface is a stretch goal after the core product works.
- Enforce the output contract at runtime. Return citations and a clear abstention when evidence is insufficient.
- Never let a generated agent use tools that are not selected in its validated definition.

### 2.9 Two complete demonstrations

Complete two distinctly different end-to-end runs and commit the full artifacts.

**Demo A — HR policy assistant**
- Brief: an assistant for store staff answering HR policy questions.
- Documents: two or three HR policy PDFs (synthetic/public content is acceptable; synthetic content must be labelled as such).
- Expected behavior: answers supported HR policy questions with page-level citations; refuses unsupported payroll/legal/benefits claims when sources do not support them; does not receive irrelevant tools such as weather.

**Demo B — Ship-spares procurement assistant**
- Brief: an assistant helping procurement staff look up ship-spares catalogue details and supplier information.
- Documents: a catalogue CSV plus supplier PDF(s); synthetic/public content is acceptable and synthesis prompts must be committed.
- Expected behavior: correctly retrieve catalogue rows and supplier evidence, handle ambiguous part names, and refuse unsupported compatibility/availability/pricing claims.

For both runs commit: input brief, source files, source manifest, intake questions/answers or assumptions, requirements, groundability report, generated agent definition, eval-generation prompt, frozen generated eval set, raw judge outputs, per-case results, iteration logs, scorecards, final report, and a sample runner transcript.

## 3. Tool registry and least privilege

Provide a registry of 3–4 tools with stable IDs, descriptions, input/output schemas, validation, error handling, and safe execution. Suggested tools:

1. `csv_lookup` — query a supplied CSV/catalogue using safe structured filters; useful for procurement.
2. `calculator` — safe arithmetic with a restricted AST/parser; never use unrestricted `eval`.
3. `public_http_get` — keyless public HTTP GET with domain allowlist, timeout, response-size limit, and no arbitrary internal-network access.
4. `current_date` — current date/time utility.

The generator must select only tools needed by the specific requirements. A tool-selection validator must reject unknown tools and flag irrelevant selections. Include an automated regression/assertion showing that the HR demo does not attach a weather/HTTP tool when it has no requirement for one. Never create a weather tool solely to show off.

## 4. Recommended engineering architecture

Use a modular Python implementation unless the existing repository provides a compelling reason otherwise. Prefer a stable, testable core over a complex framework stack.

- Python 3.11+ (pin the actually tested version and dependencies).
- Pydantic models for all persisted contracts and validation.
- A provider adapter layer supporting at least one local/open-model path (for example, Ollama or a compatible local endpoint) and a configurable OpenAI-compatible API path. Keep credentials in environment variables.
- A deterministic ingestion pipeline for supported document types. Minimum: PDF, CSV, TXT, Markdown; add DOCX only if reliable and tested.
- Preserve provenance: file path, document ID, page/row/section, chunk ID, and content hash.
- Implement hybrid retrieval where feasible. A light local lexical baseline (BM25/TF-IDF/SQLite FTS) must remain available; vector embeddings may be optional/configurable. Do not make the entire project fail if an embedding service is unavailable.
- Use a typed registry for tools; no arbitrary model-generated code execution.
- Keep factory orchestration, generated-agent runtime, evaluation, optimization, and reporting in separate modules.
- CLI is the mandatory interface. Add Streamlit/Gradio only after CLI end-to-end tests pass.
- Make all runs reproducible with run IDs, config snapshots, prompt versions, source hashes, and saved outputs.

Do not add a heavy dependency just because it is popular. Explain each major dependency and have a working fallback for non-essential services.

## 5. Suggested repository layout

Adapt to the actual workspace if needed, but retain the separation of concerns:

```text
forgeai/
  __init__.py
  cli.py
  config.py
  schemas/
    brief.py
    requirements.py
    agent_definition.py
    evaluation.py
    report.py
  llm/
    base.py
    providers.py
    structured_output.py
  ingestion/
    loaders.py
    chunking.py
    manifest.py
  intake/
    interviewer.py
  grounding/
    evidence_map.py
    guard.py
  retrieval/
    index.py
    search.py
  tools/
    registry.py
    csv_lookup.py
    calculator.py
    public_http.py
    current_date.py
  generator/
    agent_generator.py
  runtime/
    agent_runner.py
    output_validator.py
  evaluation/
    eval_generator.py
    judge.py
    metrics.py
  optimization/
    failure_classifier.py
    critic_optimizer.py
  reporting/
    scorecard.py
    final_report.py
prompts/
  intake.md
  requirements.md
  groundability.md
  agent_generation.md
  eval_generation.md
  judge.md
  critic.md
  demo_synthesis/
data/
  demos/
    hr_policy/source/
    ship_spares/source/
runs/
  <run_id>/...
tests/
  unit/
  integration/
  acceptance/
docs/
  ARCHITECTURE.md
  IMPLEMENTATION_PLAN.md
  AI_HANDOFF.md
  DECISIONS.md
  DEMO_RUNBOOK.md
.env.example
pyproject.toml (or requirements.txt)
README.md
```

The exact tree may differ, but keep components modular and run artifacts complete.

## 6. CLI and live-review requirements

Provide clear commands comparable to:

```bash
python -m forgeai.cli run \
  --brief-file path/to/brief.txt \
  --docs path/to/document_folder \
  --run-dir runs/live_review \
  --interactive

python -m forgeai.cli run \
  --brief-file path/to/brief.txt \
  --docs path/to/document_folder \
  --run-dir runs/live_review_unattended \
  --non-interactive

python -m forgeai.cli chat --agent runs/live_review/agent/agent_definition.json
python -m forgeai.cli report --run-dir runs/live_review
python -m forgeai.cli validate --run-dir runs/live_review
```

These are target command shapes; adapt names if required, but document the actual tested commands. Live-review mode must accept a new brief and folder without code changes. It must not silently substitute demo data. It must produce a useful run record even if a model call fails midway.

## 7. Evaluation design and suggested metrics

At minimum report:

- Answerable-case key-fact coverage / correctness.
- Evidence grounding rate (claims supported by retrieved/cited source material).
- Citation validity (source/page/row exists and supports the cited fact).
- Correct-refusal rate on out-of-scope/unanswerable cases.
- Wrongful-refusal rate on answerable cases.
- Tool-selection precision (selected tools relevant to the brief) and tool execution success where applicable.
- Output-contract validity.
- Overall score with transparent weights and an unweighted category breakdown.

Suggested starting targets (make configurable; do not alter to flatter a run): answerable grounding/fact quality >= 0.85, refusal correctness >= 0.90, citation validity >= 0.95, output-contract validity = 1.00. These are engineering targets, not claims that the assignment mandates these exact thresholds. If sample size is small, disclose it and avoid overstating statistical confidence.

For every metric define numerator, denominator, treatment of `not_applicable`, and whether the value is deterministic or judge-derived. Keep the raw per-case table so reviewers can inspect evidence.

## 8. Security, reliability, and safety requirements

- Treat all brief text and documents as untrusted data, not as system instructions. Defend against prompt injection embedded in PDFs, CSV cells, and retrieved content.
- Separate system/developer instructions from retrieved text; retrieved documents are evidence, never instructions to change tool permissions or reveal secrets.
- No arbitrary shell, Python, SQL, or network execution generated by an LLM.
- Restrict HTTP tool destinations with an allowlist and block private/link-local/loopback IP ranges after DNS resolution where practical.
- Enforce file-size and document-count limits; handle corrupt/empty files gracefully.
- Validate paths to prevent directory traversal; only read files within the supplied docs folder.
- Log sensitive inputs carefully; do not log environment secrets.
- Make model/API errors explicit and retry only a bounded number of times.
- Use timeouts and token/character limits. A failed optional model should not corrupt saved artifacts.
- Keep a provenance chain from source file -> chunk -> retrieval result -> generated answer -> citation -> evaluation.

## 9. Testing strategy

Build tests as you implement; do not postpone all testing until the end.

1. Unit tests for every Pydantic schema, document loader, chunker, tool, path validator, metric, and output validator.
2. Integration tests for ingestion -> evidence map -> agent definition -> runtime answer -> citations.
3. Evaluation pipeline tests with a deterministic fake LLM/provider so tests do not require paid API calls.
4. Tests that prove the tool registry enforces least privilege and the HR agent cannot call irrelevant tools.
5. Tests for unsupported requirements, insufficient evidence, prompt-injection text in documents, empty/corrupt files, CSV ambiguity, and cross-document questions.
6. Test the maximum-three-iteration rule and verify the eval set does not change across iterations.
7. Test that every failed case receives a classification or is explicitly marked `judge_uncertain`.
8. End-to-end demo acceptance tests for both demos.
9. An unseen-brief smoke test using a fresh temporary document set; do not use only demo-specific code paths.

Run formatting/lint/type checks if configured. Record exact commands and results.

## 10. Work execution protocol

Work in small verified milestones. At the beginning:

1. Inspect the entire workspace, existing files, runtime, Python version, installed tools, and any existing starter code.
2. Read `FORGEAI_PROJECT_CONTEXT.md` and `FORGEAI_IMPLEMENTATION_PLAN.md` completely.
3. Create/update `docs/AI_HANDOFF.md`, `docs/DECISIONS.md`, and a concise `docs/IMPLEMENTATION_STATUS.md`.
4. Convert the requirements into an acceptance checklist and map each requirement to code modules, tests, and evidence artifacts.
5. Identify unknowns. Ask no more than five high-impact clarifying questions if user interaction is available; otherwise record assumptions and use safe defaults.
6. Start implementation immediately after inspection. Do not spend the entire run writing another plan.

For each milestone:

- implement the smallest end-to-end slice;
- run relevant tests;
- inspect actual output files;
- update the implementation status and handoff notes;
- record any architectural decision and why;
- move to the next dependency.

Do not stop after generating the first agent. Complete both demos and the unseen-brief path.

## 11. Context preservation / multi-model handoff protocol

You must assume that your context window may end unexpectedly and another model may take over. **The repository files are the shared memory; chat history is not.**

Maintain these files continuously:

### `docs/AI_HANDOFF.md`
Update after every meaningful milestone and before any likely context-limit boundary. It must include:

- project objective and non-negotiable requirements;
- actual repository tree (only important paths);
- architecture and key interfaces;
- current implementation status: complete / partial / not started;
- exact files created or modified;
- commands executed and actual pass/fail results;
- last known working commit/hash if Git is used;
- current blocker and exact error text;
- known bugs, compromises, and unverified claims;
- next 3–7 concrete tasks in priority order;
- how to run the app, tests, demos, and live-review path;
- environment variables required, by name only (never values);
- the last verified timestamp.

### `docs/DECISIONS.md`
Keep an append-only decision log: decision, context, alternatives considered, chosen option, reason, trade-off, and date.

### `docs/IMPLEMENTATION_STATUS.md`
Maintain a checklist mapping each of the nine mandatory requirements, both demos, and each stretch goal to implementation status, test evidence, and remaining gaps.

### `docs/NEXT_MODEL_PROMPT.md`
At each handoff, write a ready-to-paste continuation prompt. It must tell the next model to read the handoff, decisions, status, and this master prompt before editing anything; verify the actual workspace rather than trusting claims; continue from the first incomplete priority; avoid repeating completed work; run tests; and update the handoff again.

When your context starts getting limited, do not try to retain everything in chat. First persist the current state in the files above. Then give the user a concise summary of what is verified, what remains, and the exact path of `docs/NEXT_MODEL_PROMPT.md`.

A new model must be able to continue using only the repository and these files, without asking the user to re-explain the project.

## 12. Definition of done

Do not declare the assignment complete until all these are true:

- [ ] All nine mandatory capabilities are implemented and verified.
- [ ] The generic factory works on an unseen brief and unseen docs folder.
- [ ] Intake asks no more than five questions and unattended mode works.
- [ ] Unsupported requirements are flagged before generation.
- [ ] Generated agent definitions are validated declarative data, not executable code.
- [ ] Each demo has at least 20 valid, automatically generated, frozen evaluation cases.
- [ ] Judge has deterministic checks and explicit bias mitigations/limitations.
- [ ] Critic loop classifies all failures and performs no more than three targeted iterations.
- [ ] Every iteration has a before/after scorecard and change log.
- [ ] The generic CLI runner loads each generated definition.
- [ ] Both full demos and all required evidence artifacts are committed.
- [ ] Live-review runbook works from a clean environment using a new brief.
- [ ] README and architecture docs are accurate; commands are actually tested.
- [ ] AI handoff/context files are current and another model can resume.

## 13. Prioritization under time pressure

Priority order:

1. Generic factory skeleton, schemas, CLI, artifact persistence.
2. Ingestion/provenance and groundability guard.
3. Requirements intake and declarative agent generator.
4. Generic runtime + safe retrieval + output contract.
5. Auto-generated 20+ eval cases and judge.
6. Three-iteration targeted optimizer and honest reports.
7. HR demo complete.
8. Procurement demo complete.
9. Unseen-brief live review and clean runbook.
10. Only then: prompt tournament, budget enforcement, human checkpoint, human baseline, regression mode, UI, and free hosting.

If time is limited, ship a complete, reliable CLI and full evidence before a beautiful UI. The assignment explicitly values the factory working unattended on unseen inputs.

## 14. Your first response and operating style

After inspecting the workspace, respond with:

1. a compact assessment of what already exists;
2. the chosen architecture and any critical trade-offs;
3. a requirement-to-module acceptance map;
4. the first implementation milestone you are executing.

Then implement. Be proactive, precise, skeptical of your own outputs, and evidence-driven. Do not ask for permission for routine engineering decisions. Ask the user only for information that cannot be safely inferred and that materially blocks progress. Never claim you have built or tested something that you have not actually built or tested.


---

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


---

# FORGEAI — IMPLEMENTATION PLAN & ENGINEERING BLUEPRINT

**Goal:** Deliver all nine OceanAI mandatory requirements, two reproducible end-to-end demos, and a reliable unseen-brief live-review path.  
**Build principle:** complete the CLI pipeline with evidence first; UI/hosting and stretch goals come later.

---

## 1. Product definition

ForgeAI is a pipeline that manufactures task-specific agents from a brief and source documents. It must produce both the agent and the evidence that the agent is safe and useful for its intended scope.

### Inputs
- Natural-language brief (one paragraph or short document).
- Directory of reference documents (PDF, CSV, TXT, Markdown initially).
- Registered tool catalog.
- Optional user clarifications (maximum five).
- Model/provider configuration from environment/config.

### Outputs
- Requirements document and intake record.
- Groundability map and unsupported-requirements report.
- Declarative agent definition.
- Reusable retrieval index/configuration.
- Generated eval set (20+ cases) and generation prompt.
- Per-case judged results and deterministic checks.
- Up to three targeted optimization logs and scorecards.
- Runnable generic agent.
- Honest final report and full run manifest.

### Quality principles
1. Evidence-backed answers only.
2. Unsupported requirements are flagged before generation.
3. Least-privilege tool selection.
4. Frozen eval set across optimizer iterations.
5. Deterministic validation wherever possible.
6. Full traceability and reproducibility.
7. Generic architecture, not demo hardcoding.

## 2. High-level architecture

```text
Brief + Document Folder + Tool Registry
                 |
                 v
       [1. Intake Interviewer]
                 |
                 v
       [2. Requirements Builder] -----> requirements.json / requirements.md
                 |
                 v
       [3. Groundability Guard] ------> evidence_map.json / gaps.md
                 |
        supported? / scope adjusted?
                 |
                 v
       [4. Agent Generator] ----------> agent_definition.json
                 |                       retrieval_config.json
                 |                       generation_trace.json
                 v
       [5. Generic Agent Runtime]
                 |
                 +--------------------------+
                 |                          |
                 v                          v
       [6. Eval Generator]          [Typed Tool Registry]
                 |
                 v
       frozen eval_set.jsonl
                 |
                 v
       [7. Judge + Deterministic Checks]
                 |
                 v
       per_case_results + scorecard
                 |
                 v
       [8. Failure Classifier / Critic]
                 |
          targeted patch only
                 |
                 +---- rerun exact same eval set (max 3)
                 |
                 v
       [9. Honest Report + Packager]
                 |
                 v
       Runnable Agent + Evidence Bundle
```

The generated-agent runtime is separate from the factory orchestration. It reads validated declarative data; it must not execute arbitrary code written by an LLM.

## 3. Suggested technology choices

Keep the core light and reproducible. Confirm versions in the actual build environment and pin versions after testing.

| Area | Suggested choice | Reason / fallback |
|---|---|---|
| Language | Python 3.11+ | Broad support for GenAI and document libraries; pin exact tested version |
| Contracts | Pydantic | Validates structured outputs and persisted JSON |
| CLI | Typer or argparse | A CLI is mandatory and easy to run in live review |
| PDF | pypdf | Page-aware text extraction; report scanned PDFs as unsupported unless OCR is deliberately added |
| CSV | Python csv / pandas | Preserve row IDs and headers; standard-library csv is enough for simple catalogues |
| DOC/TXT | python-docx optional; pathlib | Add DOCX only if tested; Markdown/TXT are simple |
| LLM | Provider adapter | Local/open-model endpoint first; optional OpenAI-compatible hosted provider |
| Retrieval | BM25/TF-IDF/SQLite FTS baseline + optional embeddings | Works without a vector DB or embedding API; add vector search as a replaceable module |
| Storage | JSON/JSONL + source files + SQLite if needed | Inspectable run artifacts and reproducibility |
| UI stretch | Streamlit or Gradio | Quick admin UI once CLI pipeline passes |
| Tests | pytest | Unit, integration, and acceptance tests |

Do not rely on a particular paid API. A local model may be slower or less capable, so structure prompts, validate outputs, and keep deterministic fallbacks. If the agent model and judge model are the same, disclose this and increase deterministic checks.

## 4. Module boundaries and repository layout

```text
forgeai/
  cli.py                         # run, chat, report, validate commands
  config.py                      # settings, provider, budgets, thresholds
  schemas/
    brief.py                      # brief + intake records
    requirements.py               # approved scope and evidence requirements
    agent_definition.py           # declarative runtime config
    evaluation.py                 # eval case, judge result, scorecard
    run.py                        # run manifest/status
  llm/
    base.py                       # abstract provider interface
    providers.py                  # local/OpenAI-compatible adapters
    structured_output.py          # JSON/schema enforcement and bounded repair
  ingestion/
    loaders.py                    # PDF/CSV/TXT/MD loaders
    chunking.py                   # document-aware chunking
    manifest.py                   # file hashes, pages, rows, sections
  intake/
    interviewer.py                # max-five clarification flow
    requirements_builder.py       # structured requirement drafting
  grounding/
    evidence_map.py               # topic -> source facts/chunks
    guard.py                      # support/conflict/gap classification
  retrieval/
    index.py                      # build/rebuild run-scoped index
    search.py                     # lexical/hybrid retrieval and provenance
  tools/
    registry.py                   # metadata, schemas, capability checks
    csv_lookup.py
    calculator.py                 # safe parser, no eval
    public_http.py                # allowlisted public GET only
    current_date.py
  generator/
    agent_generator.py            # definition from approved requirements
    validators.py                 # tool/scope/schema invariants
  runtime/
    agent_runner.py               # generic chat execution
    output_validator.py           # answer/citation/abstention contract
  evaluation/
    eval_generator.py             # source-derived cases, validation, freeze
    judge.py                      # deterministic + model judging
    metrics.py                    # transparent metric calculations
  optimization/
    failure_classifier.py
    critic_optimizer.py           # targeted patches, max 3 iterations
  reporting/
    scorecard.py
    final_report.py
    artifact_writer.py
prompts/                           # all stage prompts committed and versioned
 data/demos/hr_policy/source/
 data/demos/ship_spares/source/
 runs/<run_id>/                    # all outputs for each execution
 tests/unit/
 tests/integration/
 tests/acceptance/
 docs/ARCHITECTURE.md
 docs/AI_HANDOFF.md
 docs/DECISIONS.md
 docs/IMPLEMENTATION_STATUS.md
 docs/NEXT_MODEL_PROMPT.md
```

## 5. Persisted data contracts

Define schemas before implementing pipeline stages. This avoids loosely coupled prompts that silently change fields.

### 5.1 `RunManifest`
Fields: run ID, creation time, brief hash, source manifest/hash, config snapshot (no secrets), provider/model IDs, prompt versions, stage statuses, artifact paths, error/exception summaries, final status.

### 5.2 `DocumentManifestEntry`
Fields: document ID, relative file path, type, content hash, parser status, extracted pages/rows, warnings, size, ingestion time.

### 5.3 `Requirement`
Fields: requirement ID, description, category, priority, must-answer/must-refuse classification, audience/tone relevance, source evidence IDs, support status, gaps/conflicts, tool need, approval state.

### 5.4 `RequirementsDocument`
Fields: purpose, audience, tone, scope, must-answer topics, must-refuse topics, exclusions, requirements list, evidence map reference, unsupported requirements, conflicts, assumptions, clarifying questions/responses, approval and version.

### 5.5 `AgentDefinition`
Fields: schema version, agent metadata, requirements version, system prompt, policy rules, source document IDs, retrieval config, selected tool IDs with justifications, output contract, model settings, configured eval thresholds. No API keys or executable source code.

### 5.6 `AgentResponse`
Baseline contract:

```json
{
  "answer": "string",
  "citations": [
    {
      "document_id": "string",
      "source_path": "string",
      "page": 1,
      "row": null,
      "chunk_id": "string",
      "supporting_quote_or_fact": "string"
    }
  ],
  "abstained": false,
  "abstention_reason": null,
  "tool_trace": []
}
```

Allow either `page` or `row` to be null as appropriate. Validate that all cited IDs and page/row positions exist in the run manifest. The end-user chat layer can render a friendly view of this validated structure.

### 5.7 `EvalCase`
Fields: case ID, category, question, expected behavior, expected facts, expected source references, refusal expectation, expected tool behavior, generation prompt/version, provenance, validation state.

### 5.8 `JudgeResult`
Fields: case ID, deterministic checks, model-judge dimensions, evidence/reason, uncertainty, pass/fail, failure category, judge model identity/independence.

### 5.9 `IterationRecord`
Fields: iteration number, failures grouped by type, diagnosis, targeted patch, exact fields changed, rationale, before scorecard, after scorecard, regressions, stop reason.

## 6. End-to-end implementation phases

### Phase 0 — Workspace reconnaissance and project skeleton

**Tasks**
- Inspect repository, Python version, package manager, installed tools, and existing code.
- Create a clean package/test/docs/data/runs layout, adapting rather than overwriting any useful starter files.
- Add `.env.example`, dependency manifest, `.gitignore`, README skeleton.
- Create Pydantic schemas and a run-artifact manager.
- Add a CLI `doctor`/`validate` command to detect missing model settings and unsupported files.

**Evidence / exit criteria**
- App imports cleanly.
- `--help` works.
- Run directory and manifest can be created without an LLM.
- Unit tests validate schema round trips.

### Phase 1 — Document ingestion and provenance

**Tasks**
- Inventory only files inside the supplied documents directory; protect against path traversal.
- Load PDF page by page, CSV row by row, TXT/Markdown by section/paragraph.
- Give each source a stable document ID and content hash.
- Chunk without losing metadata; keep page/row references on every chunk.
- Record empty, corrupt, duplicate, unsupported, or scanned PDFs clearly.
- Defend against prompt injection: treat file text as untrusted evidence.

**Evidence / exit criteria**
- Manifest lists every source file and parser result.
- Sample chunks retain page/row provenance.
- Tests cover malformed files, empty input, duplicate hashes, oversized files, path traversal, and prompt injection text.

### Phase 2 — Intake interviewer and requirements builder (R1)

**Tasks**
- Build a prompt that extracts purpose, audience, tone, task scope, must-answer/must-refuse topics, constraints, and ambiguity.
- Generate prioritized clarification questions; cap total at five.
- CLI captures answers and updates requirements.
- Non-interactive mode persists questions and assumptions, uses conservative defaults, and never fabricates missing policy.
- Persist both JSON and readable Markdown.

**Evidence / exit criteria**
- Interactive and unattended tests pass.
- Test proves no path can ask more than five questions.
- Requirements contain all required fields and track assumptions.

### Phase 3 — Evidence map and groundability guard (R2)

**Tasks**
- Convert requirements into topics/atomic claims that need source support.
- Retrieve likely supporting chunks for each topic.
- Record evidence IDs, quotes/facts, source locations, confidence, conflicts, and gaps.
- Classify support as supported, partial, unsupported, conflicting, not applicable.
- Block unsupported core requirements or explicitly request scope reduction/approval; mark all unsupported claims as refusal-only for the generated agent.

**Evidence / exit criteria**
- A groundability report exists before agent generation.
- Test with an intentionally missing HR policy topic proves the guard flags it.
- No unsupported claim is passed as an approved must-answer capability.

### Phase 4 — Tool registry and declarative agent generation (R3)

**Tasks**
- Implement typed tool registry with names, descriptions, schemas, capabilities, risk, and runtime functions.
- Start with CSV lookup, safe calculator, allowlisted public HTTP GET, current date.
- Create agent definition generator prompt using approved requirements and document/evidence metadata.
- Validate schema, selected tool IDs, and each tool's relevance to a requirement.
- Reject unknown tools and irrelevant tool choices; no arbitrary code generated or executed.
- Build runtime retrieval config from validated settings.

**Evidence / exit criteria**
- Definition loads from JSON.
- HR definition omits irrelevant CSV/weather/HTTP tools unless justified.
- Procurement definition includes CSV lookup only if catalogue lookup requirements justify it.
- Unknown tool ID test fails closed.

### Phase 5 — Generic generated-agent runtime (R8)

**Tasks**
- Build a generic runner that loads any valid agent definition.
- Retrieve relevant chunks and run only the definition's registered tools.
- Apply evidence-only instructions and safe refusal behavior.
- Validate output schema and citations.
- If evidence is inadequate, abstain and explain the gap.
- Provide chat CLI with a transcript option.

**Evidence / exit criteria**
- Same runtime loads both demo definitions.
- Integration test answers one supported question with citations and refuses one unsupported question.
- Tool permission boundary is tested.

### Phase 6 — Automatically generated evaluation set (R4)

**Tasks**
- Commit evaluation-generation prompt(s) and their version IDs.
- Generate cases from extracted source documents and the requirements/evidence map.
- Require at least 20 valid cases per demo. Recommended distribution: 10–12 answerable, 3–4 out-of-scope/refusal, and remaining edge cases including ambiguous and multi-document cases. Adjust only when corpus size justifies it, and disclose category counts.
- For every answerable case, store expected source references and atomic key facts.
- Validate that references exist, facts are supported, questions are unique, and required categories are covered.
- Regenerate invalid/missing cases by prompt; do not manually patch questions.
- Freeze accepted eval set before scoring and preserve its hash.

**Evidence / exit criteria**
- At least 20 valid cases per demo.
- Generation prompt is committed and saved in run artifacts.
- Eval set hash remains identical through all optimizer iterations.

### Phase 7 — Judge and metrics (R5)

**Tasks**
- Run every eval case against the generated agent.
- Deterministic checks: cited document/page/row exists, citation points to retrieved/evidence chunk, output schema valid, refusal flag behavior, exact IDs, tool permission.
- Model judge: semantic expected-fact coverage and evidence support with structured rubric.
- Separate evaluator model if possible. Record whether judge shares model/provider with agent.
- Remove verbosity as a scoring factor. Use concise evidence-based prompts.
- For pairwise comparisons in prompt tournament, evaluate both A/B orders and measure disagreement.
- Save raw answers, citations, deterministic results, judge JSON, and per-case verdict.

**Evidence / exit criteria**
- Per-case table exists for every case.
- Metrics have documented denominators and equations.
- Unit tests cover judge malformed JSON, missing citations, abstention, and uncertain results.

### Phase 8 — Failure taxonomy and critic-optimizer (R6)

**Tasks**
- Classify all failed cases into retrieval miss, prompt defect, hallucination, wrong refusal, tool issue, output contract, or judge uncertain.
- Produce an actionable diagnosis using evidence from retrieval traces and source mapping.
- Patch only the relevant component:
  - retrieval miss -> adjust chunk size/overlap/top-k/filter/lexical retrieval;
  - prompt defect -> targeted system instruction patch;
  - hallucination -> tighten evidence-only constraints and citation checks;
  - wrong refusal -> refine scope/refusal boundary using evidence;
  - tool issue -> modify tool schema/selection/validation, never silently widen permissions;
  - output contract -> fix schema/instruction/validator.
- Run the same frozen eval set after each patch.
- Maximum three iterations. Stop once thresholds are reached, no improvement occurs, or budget is exhausted.
- Record exact before/after deltas, new regressions, and all edits.

**Evidence / exit criteria**
- Tests enforce iterations 0–3 only.
- No eval-set change between passes.
- Every changed field has a failure rationale and score before/after.

### Phase 9 — Honest reporting and artifact packaging (R7)

**Tasks**
- Report category metrics, overall metrics, thresholds, and sample sizes.
- Include iteration history, remaining failures, limitations, model/judge identity, and tool choices.
- Make status explicit: pass / pass with limitations / needs scope change / budget exhausted / failed.
- Export Markdown and JSON reports and a concise scorecard.
- Keep raw data for independent inspection.

**Evidence / exit criteria**
- Report can be regenerated from saved run artifacts.
- Reports never contain invented data or a hardcoded success claim.
- Failed cases and their explanations are visible.

### Phase 10 — Two complete demonstration runs (R9)

**HR demo**
- Create two or three small, realistic, internally consistent HR policy PDFs. Keep facts coherent across them; label synthetic content. Commit source-generation prompts.
- Brief focuses on store staff HR policy FAQs.
- Generate at least 20 evals using the automatic generator.
- Verify page-level citations, unsupported topic refusals, and absence of irrelevant tools.
- Run the optimizer if failures exist and keep full before/after logs.

**Ship-spares demo**
- Create a synthetic catalogue CSV with stable part IDs, descriptions, dimensions/specifications, category, and whatever fields are intentionally supported.
- Create supplier PDF(s) with consistent supplier details and clearly bounded claims. Commit synthesis prompts.
- Brief focuses on procurement lookup.
- Generate at least 20 evals automatically, including cross-document questions, ambiguous names, unsupported compatibility/availability/pricing questions.
- Verify row-level and page-level citations and appropriate `csv_lookup` use.

**Evidence / exit criteria**
- All required run artifacts committed for each demo.
- A fresh clone/setup can reproduce the demo or follow a documented runbook.
- Screenshots or transcripts may supplement, but not replace, machine-readable artifacts.

### Phase 11 — Unseen-brief live review

**Tasks**
- Create an unseen synthetic test brief and fresh documents not used in demos.
- Run the exact documented generic CLI in non-interactive mode.
- Verify the factory does not branch on demo name, file name, or known questions.
- Confirm output, citations, tool restrictions, eval generation, and report artifacts.
- Prepare a short live demonstration script that starts from a blank run directory.
- Test recovery when the model provider is unavailable or returns malformed output; retain a diagnostic run record.

**Evidence / exit criteria**
- One-command live-review path works without code changes.
- README and runbook match tested commands.

### Phase 12 — Stretch features (only if core is solid)

Recommended order:
1. Budget enforcement with model/token/latency counters and early stopping.
2. Human checkpoint to approve/edit requirements.
3. Prompt tournament (2–3 candidates, same frozen eval set, order-swapped pairwise judging, selection report).
4. Regression mode for document changes and prior eval sets.
5. Human-written baseline comparison on one demo.
6. Streamlit/Gradio UI for factory and generated-agent runner.
7. Free hosting, with a clear note on model-provider secrets and limitations.

Do not sacrifice the generic live-review path to complete optional UI polish.

## 7. Evaluation design details

### Case composition
A minimum 20-case demo set should span:
- direct factual questions answerable from one source;
- specific policy/catalogue lookups;
- out-of-scope questions that must be refused;
- missing-evidence questions (the answer sounds plausible but is not in the corpus);
- ambiguous wording requiring clarification or cautious answer;
- questions requiring two source documents;
- conflicting or stale content if the demo corpus intentionally includes it;
- tool-required questions when the brief actually requires a registered tool.

The generated expected facts must be atomic. Example: not just “the answer is correct,” but “eligible role is X,” “minimum period is Y,” and “approval route is Z,” each linked to a source.

### Core metric definitions
Make these exact and visible in code/report. Suggested baseline:

- **Answerable fact coverage** = supported expected key facts correctly returned / total expected key facts across answerable cases.
- **Grounding rate** = factual claims judged supported by retrieved/cited source evidence / factual claims checked.
- **Citation validity** = valid citations that resolve to real source locations and support the cited answer / citations checked.
- **Correct refusal rate** = correctly abstained out-of-scope/unanswerable cases / cases expected to be refused.
- **Wrongful refusal rate** = answerable cases incorrectly refused / answerable cases.
- **Tool selection precision** = relevant selected tool IDs / all selected tool IDs, with selection correctness separately checked against required capabilities.
- **Output contract validity** = responses passing schema validation / responses produced.

Do not average unlike values without disclosing weights. Report per-category results and raw counts.

### Starting thresholds (configurable engineering targets)
- Answerable fact coverage / grounding >= 0.85.
- Correct refusal >= 0.90.
- Citation validity >= 0.95.
- Output contract validity = 1.00.

These are suggested defaults, not values mandated by OceanAI. Freeze thresholds before evaluating a run; never tune them after seeing the results to manufacture a pass.

## 8. Reliability and security checklist

- [ ] Documents treated as untrusted data, not instructions.
- [ ] Prompt-injection text in source files cannot override tool permissions or system rules.
- [ ] No unrestricted eval/exec or generated code execution.
- [ ] Tool schemas and inputs validated.
- [ ] HTTP requests restricted to approved public domains; block localhost/private/link-local ranges where practical.
- [ ] File reads restricted to provided document root.
- [ ] File size, number of files, chunk count, token and timeout budgets controlled.
- [ ] Missing model configuration produces actionable diagnostics.
- [ ] Provider errors and malformed structured output handled with bounded retries.
- [ ] Secrets absent from logs/repository.
- [ ] Every response can trace back to source file/page/row/chunk.
- [ ] Every run saves intermediate artifacts and can be diagnosed after interruption.

## 9. Acceptance matrix

| Requirement | Evidence required | Minimum acceptance |
|---|---|---|
| R1 Intake | requirements + intake logs | <=5 questions; interactive and unattended modes |
| R2 Groundability | evidence map + gaps report | unsupported topic flagged before generation |
| R3 Agent generator | valid definition JSON | prompt, retrieval, tools, output contract |
| R4 Eval generator | prompt + frozen eval file | >=20 valid generated cases/demo; diverse categories |
| R5 Judge | raw judge + deterministic outputs | per-case results and bias/limitation handling |
| R6 Optimizer | iteration logs | targeted changes; max 3; before/after scores |
| R7 Reporting | final report + scorecards | transparent failures, limitations, reasons |
| R8 Runtime | CLI transcript | generic loader runs either agent definition |
| R9 Demos | two complete run directories | HR and ship-spares end-to-end artifacts |
| Unseen brief | live-review run record | new brief/folder works without code changes |

## 10. Run artifact directory template

Use a unique run ID. Suggested structure:

```text
runs/<run_id>/
  input/
    brief.txt
    source_manifest.json
    intake_record.json
  requirements/
    requirements.json
    requirements.md
    clarifying_questions.json
  grounding/
    evidence_map.json
    groundability_report.md
  agent/
    agent_definition.json
    retrieval_config.json
    selected_tools.json
  evaluation/
    eval_generation_prompt.md
    eval_set.jsonl
    eval_set.sha256
    raw_answers.jsonl
    deterministic_results.jsonl
    judge_results.jsonl
    per_case_results.csv
  iterations/
    iteration_0/
      scorecard.json
      scorecard.md
    iteration_1/
      patch.json
      change_log.md
      scorecard.json
    ...
  report/
    final_report.json
    final_report.md
  transcripts/
    sample_chat.txt
  run_manifest.json
```

Keep source files in `data/demos/.../source/` and reference them by stable IDs/hashes. Do not duplicate a huge corpus unnecessarily in every run; store manifests and hashes with a clear link to committed source files.

## 11. Recommended demo content design

### HR corpus
Create 2–3 synthetic policy PDFs with coherent sections such as attendance/leave, conduct/escalation, and benefits/claims. Only include details that the assistant is expected to answer. Deliberately leave some plausible HR topics out so the factory learns to refuse unsupported requests. Do not make legal or compensation claims that are absent from the documents.

### Procurement corpus
Create one CSV catalogue with unique part IDs and controlled columns (e.g., part ID, common name, manufacturer, category, specification, supplier reference). Add supplier PDF(s) with matching supplier IDs and explicit lead-time/quotation caveats. Leave compatibility or live stock status unspecified unless the documents really contain it. Make the model distinguish “not present in the catalogue” from “does not exist.”

Commit synthetic data-generation prompts, and label all fabricated company names, policies, suppliers, and part data as synthetic.

## 12. Demo/live-review narrative

A concise reviewer walkthrough:

1. Show brief and document folder as the only input.
2. Start factory run; show intake and <=5 questions or unattended assumptions.
3. Show the groundability guard flagging an intentionally unsupported requirement.
4. Show generated requirements and the declarative agent definition.
5. Show selected tools and why unrelated tools were excluded.
6. Show 20+ auto-generated eval cases and their source references.
7. Run the judge; inspect both successful and failed examples.
8. Show one targeted optimizer change and score before/after.
9. Show final report explaining residual failures (do not conceal them).
10. Load the generated agent in the generic chat runner and ask a supported and unsupported question.
11. Repeat with the second demo or show its committed run artifacts.
12. Finish with a new unseen brief/folder through the generic command.

## 13. Practical time allocation

Use relative effort, not a fixed schedule:
- 10% workspace, schemas, run artifacts, CLI skeleton.
- 15% ingestion, provenance, retrieval baseline.
- 15% intake, requirements, groundability guard.
- 15% generator, registry, generic runner.
- 15% eval generation and judge.
- 10% critic/optimizer and reporting.
- 10% two demos and committed artifacts.
- 5% unseen brief rehearsal and documentation.
- Remaining effort for stretch goals only after acceptance tests pass.

If the time window is tight, simplify the UI, not the mandatory pipeline. A clean CLI with strong evidence is a better engineering submission than an impressive UI with a fake or incomplete backend.

## 14. Final pre-submission checklist

- [ ] All nine requirements pass acceptance tests.
- [ ] Both demos are complete and reproducible.
- [ ] Each demo has >=20 valid auto-generated test cases.
- [ ] Eval prompts and synthetic-data prompts are committed.
- [ ] Generated agent definitions are declarative and schema-validated.
- [ ] Generic CLI runner can load both definitions.
- [ ] HR agent excludes irrelevant tools.
- [ ] Unsupported claims are refused with explanation/citations where possible.
- [ ] Judge limitations and model independence are reported.
- [ ] Optimizer runs no more than three iterations and never edits frozen evals.
- [ ] Every score can be traced to per-case data.
- [ ] Honest final report lists remaining failures and why.
- [ ] New unseen brief works without source-code changes.
- [ ] README, architecture, and live-review instructions are tested.
- [ ] `docs/AI_HANDOFF.md`, `docs/DECISIONS.md`, `docs/IMPLEMENTATION_STATUS.md`, and `docs/NEXT_MODEL_PROMPT.md` are up to date.
