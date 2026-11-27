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
