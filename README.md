# ForgeAI — The Agent That Builds Agents

**Describe what you need in plain English, point to your folder of documents, and ForgeAI builds, tests, improves, and verifies a grounded AI assistant tailored to your data.**

[![ForgeAI CI](https://github.com/Adityaa024/ForgeAI/actions/workflows/ci.yml/badge.svg)](https://github.com/Adityaa024/ForgeAI/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![Tests 165 passed](https://img.shields.io/badge/tests-165%20passed-brightgreen.svg)
![Coverage 100%](https://img.shields.io/badge/coverage-100%25%20stmt%20%26%20branch-brightgreen.svg)

---

## Table of Contents

1. [What Is ForgeAI? (Plain-English Overview)](#what-is-forgeai-plain-english-overview)
2. [Application Showcase (Verified E2E Screenshots)](#application-showcase-verified-e2e-screenshots)
3. [How ForgeAI Works End to End](#how-forgeai-works-end-to-end)
4. [System Architecture](#system-architecture)
5. [Key Engineering Concepts Explained Simply](#key-engineering-concepts-explained-simply)
6. [Technology Stack](#technology-stack)
7. [Project Structure](#project-structure)
8. [Installation and Setup](#installation-and-setup)
9. [Practical Example: Building an HR Policy Assistant](#practical-example-building-an-hr-policy-assistant)
10. [Verified Evaluation and Test Results](#verified-evaluation-and-test-results)
11. [Security and Deployment Considerations](#security-and-deployment-considerations)
12. [Documentation and Further Exploration](#documentation-and-further-exploration)
13. [Engineering Note](#engineering-note)

---

## What Is ForgeAI? (Plain-English Overview)

### The problem it solves
Organizations often keep important operational knowledge inside scattered folders of PDF manuals, spreadsheets, and text policy notes. When teams try to wrap an AI chatbot around those files by hand, an engineer normally has to write prompts, build document search, restrict tools so the bot does not do something unsafe, create test questions, and manually check whether the bot is guessing instead of reading the files.

### What ForgeAI actually does
Instead of building each assistant manually from scratch, you give ForgeAI:
1. A **short plain-English brief** describing who the assistant is for and what it should handle.
2. A **folder of source documents** (PDFs, CSV tables, TXT, or Markdown files).

ForgeAI reads your files, asks short clarifying questions if anything is ambiguous, checks which parts of your request are actually supported by the documents, configures a declarative assistant definition (`agent_definition.json` and `.yaml`), writes a frozen exam directly from your files, grades every answer for accuracy and citations, attempts targeted prompt and retrieval improvements, rolls back edits that cause regressions, and hands you a working assistant you can chat with immediately in a browser or terminal.

### Who benefits from it
- **Operations, HR, procurement, and support teams** that need assistants grounded strictly in internal handbooks, runbooks, and price sheets.
- **Engineers and evaluators** who want repeatable evaluation scorecards, source citations, regression checks when documents change, and transparent failure reports instead of guesswork.

### What you receive at the end
A complete run folder containing:
- A portable, declarative `agent_definition.json` and `agent_definition.yaml` that runs inside ForgeAI's generic runtime (`AgentRunner`) via CLI or web chat.
- A frozen evaluation exam (`eval_dataset.json`, `eval_set.jsonl`, `eval_set.sha256`), iteration logs, and a scorecard (`scorecard.json`).
- A candid final report (`final_report.md` and `final_report.json`) detailing what is verified, which tools were allowed or blocked, and any remaining limitations.

### How is ForgeAI different from pasting files into ChatGPT?
- **Pre-build reality check:** Before generating an assistant, ForgeAI probes your documents and automatically converts unsupported requests (such as live office weather or personal PTO balances missing from PDFs) into explicit refusal rules.
- **Least-privilege tool locking:** An HR assistant never receives web access, and math or CSV lookup tools are attached only when the task and corpus genuinely require them.
- **Frozen verification & rollback:** ForgeAI generates its own grounded test suite, locks it with a SHA-256 hash so optimization cannot move the goalposts, and automatically reverts any edit that lowers quality or introduces unsupported claims.
- **Works even without API keys:** When no live LLM key is configured (`FORGEAI_LLM_PROVIDER=offline`), ForgeAI runs end-to-end using deterministic local extraction and rule checks rather than crashing.

### Practical examples verified in this repository
- **HR Policy Assistant** ([`data/demos/hr_policy/`](data/demos/hr_policy/)) — Answers leave, remote-work, and travel expense questions from PDF handbooks while refusing live PTO balance or weather traps.
- **Ship-Spares Procurement Assistant** ([`data/demos/ship_spares/`](data/demos/ship_spares/)) — Searches a CSV parts catalogue and supplier PDFs with spreadsheet lookup, date, and calculator tools attached safely.
- **IT Onboarding & Helpdesk Assistants** ([`data/demos/unseen_it_sample/`](data/demos/unseen_it_sample/), [`data/holdouts/it_helpdesk/`](data/holdouts/it_helpdesk/)) — Answers VPN, MFA, password, and warranty rules from mixed runbooks and CSV matrices.
- **Document-Grounded Compliance & Operational Assistants** — Audited across financial approvals ([`data/holdouts/finops_policy/`](data/holdouts/finops_policy/)), maritime cargo/cold-chain rules ([`data/holdouts/maritime_safety/`](data/holdouts/maritime_safety/)), and five brand-new unseen domains (including SaaS incident SLA credits, biosafety lab SOPs, retail warranty returns, aviation ramp FOD safety, and commercial leases).

---

## Application Showcase (Verified E2E Screenshots)

All screenshots below were captured directly from the live **Foundry Workbench** web application during Playwright Chromium end-to-end verification (no mockups or external stock images).

### 1. Factory Console, Document Upload & Live Pipeline DAG (Dark Theme)
![Foundry Workbench Factory Console in Dark Mode](audit-artifacts/ui/screenshots/desktop_1440_console.png)
*Desktop (`1440px`) Factory Console showing demo preset or custom file upload (`PDF, CSV, TXT, MD`), problem brief input, optional Prompt Tournament and Human Checkpoint toggles, the 9-stage execution DAG (`INTAKE` through `REPORTING`), corpus manifest, and Multi-Provider Quota & Health Monitor.*

### 2. Light Theme Build Configuration Console
![Foundry Workbench Factory Console in Light Mode](audit-artifacts/screenshots/factory_console.png)
*Light-theme Factory Console running the verified HR Policy preset (`100.0%` overall score across `24` frozen evaluations) with inspectable source file provenance.*

### 3. Honest Quality Report, Groundability Warnings & Human Baseline Comparison
![Honest Report and Human Baseline Comparison](audit-artifacts/screenshots/report_and_baseline.png)
*Tab 4 (`Honest Report & Baseline`) surfacing unsupported requirements flagged before generation (live PTO balances, office weather), downloadable Markdown artifacts, and side-by-side comparison against a hand-crafted baseline on the exact same frozen `24`-case eval set.*

### 4. Generic Agent Chat Runner, Source Citations & SHA-256 Regression Check
![Agent Chat Runner with Citations and XSS Protection](audit-artifacts/screenshots/agent_chat_runner.png)
*Tab 5 (`Agent Chat & Regression`) executing the delivered HR assistant with page-level source citations, safe DOM rendering neutralizing raw `<script>` payloads, and the SHA-256 corpus regression check.*

### 5. Responsive Tablet Verification (`768px`)
![Tablet Portrait Responsive Layout](audit-artifacts/ui/screenshots/tablet_port_768_console.png)
*Portrait tablet (`768px`) view verified with zero horizontal overflow, clipped buttons, or overlapping controls across dark and light states.*

---

## How ForgeAI Works End to End

You do not need programming experience to follow a ForgeAI build. Every run progresses from plain-English goal to delivered, evaluated assistant through clear automated steps with optional human review gates:

```mermaid
flowchart LR
    A["1. User Brief and Corpus Folder"] --> B["2. Corpus Ingestion and Manifest"]
    B --> C["3. Intake Interview (Up to 5 Questions)"]
    C --> D["4. Groundability Guard (Supported vs Refusal)"]
    D --> E{"5. Optional Human Checkpoint"}
    E -- "Approve or Edit" --> F["6. Declarative Agent + Tool Lock + Prompt Tournament"]
    E -- "Abort" --> X["Run Halted Cleanly"]
    F --> G["7. Frozen Stratified Eval Generation (SHA-256)"]
    G --> H["8. Run Agent on Eval Cases"]
    H --> I["9. Hybrid Judge + Critic-Optimizer Loop (Max 3 Iters)"]
    I -- "Regression Guard" --> J["Roll Back Regressive Edits"]
    I -- "Improved or Accepted" --> K["10. Honest Final Report + Executable Agent (UI / CLI)"]
```

### Stage-by-stage walkthrough

| Stage | What happens | Automated or User Input? |
|---|---|---|
| **1. Problem description** | The user writes a short paragraph describing the assistant's role and scope. | **User input** |
| **2. Document ingestion** | ForgeAI reads PDFs (with table extraction and optional OCR), CSV files, TXT, and Markdown docs, checks path safety, redacts injection tags, and builds a searchable index. | **Automated** |
| **3. Requirements intake** | Profiles what is actually inside the folder and prepares up to `5` short clarifying questions (audience, tone, boundary topics). In `--non-interactive` or UI auto mode, it resolves them automatically. | **Interactive or Automated** |
| **4. Reality check (Groundability Guard)** | Tests requested topics against the retrieved evidence. Missing or live-system capabilities move automatically into explicit `must_refuse_topics`. | **Automated** |
| **5. Human Checkpoint** | Optional pause in CLI or UI allowing a reviewer to approve, edit tone/scope/refusal rules, or abort before building. | **Optional User Gate** |
| **6. Agent creation & tool lock** | Generates a declarative JSON/YAML `AgentDefinition`. `ToolGatekeeper` attaches only necessary tools; `PromptTournament` can test 3 prompt styles. | **Automated** |
| **7. Frozen exam generation** | Builds corpus-derived test cases across single-doc, multi-doc synthesis, arithmetic/tool, robustness, and out-of-scope refusal traps, then freezes the exam with SHA-256. | **Automated** |
| **8. Execution & 9. Judging / Optimization** | Runs the generated agent, scores with deterministic + LLM checks, and runs up to 3 targeted optimization rounds. Any round that hurts score, hallucinations, refusal precision, citations, or output format triggers automatic **rollback**. | **Automated** |
| **10. Delivery & Regression** | Delivers `agent_definition.json` for CLI/UI chat, `final_report.md`, and supports re-testing whenever documents update via SHA-256 diffing (`forgeai.cli regress`). | **Automated + Interactive Chat** |

---

## System Architecture

ForgeAI is structured as a **deterministic Python state machine** around narrow, verifiable AI calls. Rather than executing untrusted dynamically generated Python scripts, ForgeAI compiles validated declarative **JSON and YAML `AgentDefinition` files** that are mounted at runtime by a generic execution engine (`AgentRunner.from_definition()`).

```mermaid
flowchart TB
    subgraph UI["A. User Interface Layer"]
        WEB["Foundry Workbench Web UI (forgeai/web/server.py, static/)"]
        CLI["Unified CLI (forgeai/cli.py)"]
        ST["Optional Companion UI (app/streamlit_app.py)"]
    end

    subgraph ORCH["B. Orchestration Layer"]
        ORC["Pipeline Orchestrator (forgeai/orchestrator.py)"]
        BUD["Budget Ledger (forgeai/core/budget.py)"]
    end

    subgraph INTAKE["C. Requirement & Intake Layer"]
        INT["IntakeInterviewer (forgeai/intake/interviewer.py)"]
        CHK["HumanCheckpoint (forgeai/intake/checkpoint.py)"]
        GRD["GroundabilityGuard (forgeai/grounding/guard.py)"]
    end

    subgraph KNOW["D. Knowledge & Retrieval Layer"]
        LOD["Loaders + OCR (forgeai/ingestion/loaders.py)"]
        CHKNG["Chunker & Manifest (chunking.py, manifest.py)"]
        RET["RetrievalIndex: SQLite FTS5 + Word TF-IDF + Char-Ngram SVD + RRF (search.py)"]
    end

    subgraph GEN["E. Agent Generation Layer"]
        AGEN["AgentGenerator (agent_generator.py)"]
        GATE["ToolGatekeeper + Validators (validators.py)"]
        TOURN["PromptTournament (tournament.py)"]
        ADEF["Declarative AgentDefinition JSON/YAML"]
    end

    subgraph RUN["F. Generic Runtime Layer"]
        RUNNER["AgentRunner (forgeai/runtime/agent_runner.py)"]
        OUTV["Output Contract & Citation Validator (output_validator.py)"]
    end

    subgraph EVAL["G. Evaluation & Optimization Layer"]
        EVG["Frozen EvalGenerator (eval_generator.py)"]
        JDG["Hybrid Debiased Judge (judge.py)"]
        OPT["CriticOptimizer + Rollback (critic_optimizer.py)"]
        REG["SHA-256 Corpus RegressionRunner (regression.py)"]
        REP["Honest Final Report (reporting/final_report.py)"]
    end

    subgraph INFRA["H. Provider & Tool Layer"]
        PMGR["ProviderManager + Circuit Breakers + Cache (llm/manager.py, providers.py)"]
        TREG["ToolRegistry (tools/registry.py): csv_lookup, calculator, current_date, public_http_get"]
    end

    WEB --> ORC
    CLI --> ORC
    ST --> ORC
    WEB --> RUNNER
    CLI --> RUNNER

    ORC --> BUD
    ORC --> LOD --> CHKNG --> RET
    ORC --> INT --> CHK --> GRD
    GRD --> AGEN --> GATE --> TOURN --> ADEF
    ADEF --> RUNNER
    RUNNER <--> RET
    RUNNER <--> TREG
    RUNNER <--> OUTV
    ORC --> EVG --> JDG --> OPT --> REP
    OPT <--> RUNNER
    CLI --> REG
    WEB --> REG

    INT <--> PMGR
    GRD <--> PMGR
    AGEN <--> PMGR
    TOURN <--> PMGR
    RUNNER <--> PMGR
    EVG <--> PMGR
    JDG <--> PMGR
    OPT <--> PMGR
```

### Architecture explained in plain English

#### A. User Interface Layer (`forgeai/web/`, `forgeai/cli.py`, `app/streamlit_app.py`)
- **What it does:** Provides both the browser-based **Foundry Workbench** (`FastAPI` backend + accessible HTML/CSS/Vanilla JS UI), a full **Click CLI** (`run`, `chat`, `report`, `validate`, `regress`, `ui`), and an optional Streamlit launcher.
- **How it communicates:** Validates inputs (`StartRunRequest`, `ChatRequest`, `RegressRequest`), sanitizes path parameters via `_safe_run_dir()` and `_safe_docs_preset_dir()`, delegates builds to `run_factory()`, and mounts finished agents via `AgentRunner.from_definition()` for `/api/chat`.

#### B. Orchestration Layer (`forgeai/orchestrator.py`, `forgeai/core/budget.py`)
- **What it does:** Coordinates all pipeline phases sequentially (`run_factory`), manages a thread-safe recursive corpus cache (`rglob("*")`), tracks token and wall-clock limits (`BudgetTracker`), writes every stage artifact cleanly, and closes SQLite indexes on completion.

#### C. Requirement & Intake Layer (`forgeai/intake/`, `forgeai/grounding/guard.py`)
- **What it does:** `IntakeInterviewer` builds a deterministic `CorpusInventory` first so questions reflect real files (`<= 5` questions), extracts tool signals, supports optional `HumanCheckpoint` edits, and passes topics to `GroundabilityGuard`.
- **How unsupported claims are reduced:** `GroundabilityGuard` probes the index and quote-verifies requirements across retrieved chunks; topics lacking evidence are downgraded to `UNSUPPORTED` and moved into `must_refuse_topics`.

#### D. Knowledge & Retrieval Layer (`forgeai/ingestion/`, `forgeai/retrieval/search.py`)
- **What it does:** Extracts PDF text and Markdown tables (`pymupdf` with `pypdf` fallback and optional `PIL` + `pytesseract` OCR for scanned pages), parses CSV rows with encoding fallbacks, scans for `<system>` injection strings, splits text into overlapping chunks with provenance metadata, and indexes them inside `RetrievalIndex`.
- **Simple retrieval example:** Suppose a user asks *"How many days of sick leave do shore staff get?"*
  1. **SQLite FTS5 (`BM25`)** looks for exact keyword matches (`sick`, `leave`, `shore`).
  2. **Word TF-IDF cosine search** scores broader term weighting across all document chunks.
  3. **Character n-gram TF-IDF + `TruncatedSVD`** catches partial/morphological wording similarities locally without an external embedding API.
  4. **Reciprocal Rank Fusion (`RRF`, `k=60`)** merges those ranked signals so relevant chunks rise to the top reliably.

#### E. Agent Generation Layer (`forgeai/generator/`)
- **What it does:** `AgentGenerator` combines approved requirements, groundability boundaries, and tool rules into a declarative `AgentDefinition` JSON/YAML file (`retrieval_config`, `selected_tools`, `system_prompt`, `exclusions`, `refusal_policy`).
- **Safety & selection:** `ToolGatekeeper` rejects unauthorized tools (for example, denying `public_http_get` on HR policies or maritime `"weather deck"` manuals). `PromptTournament` can evaluate 3 distinct prompt archetypes with position-debiased pairwise scoring.

#### F. Generic Runtime Layer (`forgeai/runtime/agent_runner.py`, `forgeai/runtime/output_validator.py`)
- **What it does:** Loads any `AgentDefinition`, resolves its document directory safely across operating systems (`_resolve_portable_docs_root`), enforces tool ACLs at execution time, wraps retrieved chunks inside `<untrusted_evidence>` delimiters, runs either live LLM synthesis or deterministic offline extraction, refuses empty or out-of-scope responses cleanly, and enforces the JSON response contract (`validate_agent_response` + anchored `is_valid_document_ref()` citation validation).

#### G. Evaluation, Optimization & Regression Layer (`forgeai/evaluation/`, `forgeai/optimization/`, `forgeai/reporting/`)
- **What it does:** `EvalGenerator` constructs corpus-grounded cases with atomic expected facts (`>= 20` on populated corpora) and writes a `SHA-256` fingerprint (`eval_set.sha256`). `Judge` enforces deterministic checks (citations, tools, schema contract, refusal agreement) alongside LLM atomic-fact judging when live. `CriticOptimizer` diagnoses the top failure mode, proposes targeted prompt/retrieval/threshold adjustments (max `3` rounds), and **rolls back** automatically to `accepted_scorecard` / `accepted_results` if quality, hallucinations, citations, refusals, or contract adherence regress.

#### H. Provider & Tool Layer (`forgeai/llm/`, `forgeai/tools/`)
- **Multi-provider routing:** `ProviderManager` isolates quotas by `(provider, scope_alias, model)`, tracks circuit breakers (`3` consecutive failures), classifies HTTP errors (`429 RPM/TPM/RPD/Spend`, `503`, timeouts, `401/403`, `400/422`), obeys `Retry-After` cooldowns, caches `temperature=0.0` responses, and fails over cleanly between primary Gemini, backup Gemini project keys, and Groq `qwen/qwen3.8-27b` (or local Ollama).
- **Least-privilege tools (`ToolRegistry`):**
  - `csv_lookup` — filters and projects CSV rows locally.
  - `calculator` — safe AST math evaluator blocking `__import__`, attributes, comprehensions, and giant exponents.
  - `current_date` — local UTC/system date lookup.
  - `public_http_get` — strict HTTPS GET restricted to 4 allowlisted domains (`api.open-meteo.com`, `geocoding-api.open-meteo.com`, `worldtimeapi.org`, `api.exchangerate-api.com`), private/loopback/metadata IP blocking, DNS lookup check, and `follow_redirects=False`.

---

## Key Engineering Concepts Explained Simply

- **Grounded Answers & Citations:** An answer must come from facts actually retrieved from your documents—just like citing a handbook page (`doc_shore_leave_policy_2026... (p.1)`) rather than answering from internet training memory.
- **Correct Refusal (vs Wrongful Refusal):** If a policy manual does not state your personal remaining PTO balance, a trustworthy assistant says *"I could not find supporting evidence in the provided documents"* (**correct refusal**). If a user asks about a rule that *is* on Page 2, refusing it unnecessarily is a **wrongful refusal** that ForgeAI tracks and repairs.
- **Tool Restrictions:** Giving a document-only HR chatbot live internet access creates unnecessary risk. ForgeAI acts like building badges—tools are issued only if the task genuinely requires them (`calculator` for discount math, `csv_lookup` for parts lists).
- **Multi-Provider Failover:** If one free AI API hits a per-minute limit or temporary `503` spike, ForgeAI pauses or switches seamlessly to a secondary project key or backup provider instead of throwing an error mid-evaluation.
- **Critic-Based Optimization & Regression Rollback:** Think of optimization like editing code with an automated exam suite: if an edit makes the bot answer 1 extra question right but causes 2 hallucinations elsewhere, ForgeAI **discards the edit** and keeps the safer previous version.
- **Deterministic Offline Fallback:** Without API keys (`FORGEAI_LLM_PROVIDER=offline`), ForgeAI substitutes deterministic text/table retrieval and extraction so pipelines, UI demos, and automated tests remain 100% reproducible without cost. *(Exact accuracy scores still depend on real LLMs when deployed live.)*

---

## Technology Stack

Verified directly against [`pyproject.toml`](pyproject.toml), [`forgeai/`](forgeai/), and [`.github/workflows/ci.yml`](.github/workflows/ci.yml):

| Layer | Technologies Used | Required vs Optional |
|---|---|---|
| **Language & CLI** | Python `3.11+` (`3.13` tested in CI), `click`, `rich`, `python-dotenv`, `pyyaml`, `pydantic` | Required |
| **Web Backend** | `FastAPI`, `Uvicorn`, `python-multipart` | Required |
| **Web Frontend** | Vanilla HTML5, CSS3, ES6 JavaScript (`DOM` creation APIs without external JS framework dependencies) | Required (built-in) |
| **Companion UI** | `streamlit` (`app/streamlit_app.py`) | Optional (`pip install -e ".[ui]"`) |
| **Ingestion & OCR** | `pymupdf`, `pypdf`, `pillow`, `pytesseract` (+ OS `tesseract` binary for image OCR) | Python libs required; OS `tesseract` optional for scanned PDF OCR |
| **Search & Vector Math** | `sqlite3` (FTS5 built into Python), `scikit-learn` (`TfidfVectorizer`, `TruncatedSVD`), `rank-bm25` | Required |
| **LLM & HTTP Clients** | `openai` Python SDK (OpenAI, Gemini OpenAI-compatible endpoint, Groq, OpenRouter, Ollama), `httpx` | Required |
| **Testing, Coverage & A11y** | `pytest`, `pytest-cov`, `playwright` (Chromium), `reportlab`, `axe-core` (`.tmp/axe` in CI/E2E) | Dev/CI (`pip install -e ".[dev]"`) |
| **CI/CD** | GitHub Actions ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) | Repository CI |

---

## Project Structure

```text
ForgeAI/
├── forgeai/                  # Core Python engine, runtime, tools, and web backend
│   ├── cli.py                # Unified CLI (`run`, `chat`, `report`, `validate`, `regress`, `ui`)
│   ├── config.py             # Pydantic settings, env loading, multi-provider failovers
│   ├── orchestrator.py       # End-to-end 9-stage factory pipeline & corpus cache
│   ├── core/                 # Budget accounting & text normalization utilities
│   ├── ingestion/            # PDF/CSV/TXT/MD loaders, OCR, injection sanitization, chunking
│   ├── retrieval/            # Hybrid FTS5 + word TF-IDF + char n-gram SVD index (`RRF`)
│   ├── intake/               # Corpus-aware clarifying questions & Human Checkpoint
│   ├── grounding/            # Two-layer groundability probe & unsupported-topic detection
│   ├── generator/            # Declarative AgentDefinition builder, ToolGatekeeper, PromptTournament
│   ├── runtime/              # Generic `AgentRunner` & JSON/citation `output_validator`
│   ├── evaluation/           # Stratified frozen EvalGenerator & Hybrid Debiased Judge
│   ├── optimization/         # Regression-aware CriticOptimizer & SHA-256 RegressionRunner
│   ├── reporting/            # Honest final summary & Markdown/JSON scorecards
│   ├── llm/                  # Project/org-aware ProviderManager, error taxonomy & LRU cache
│   ├── tools/                # `ToolRegistry`, `csv_lookup`, `calculator`, `current_date`, `public_http`
│   └── web/                  # FastAPI server (`server.py`) & Foundry Workbench UI (`static/`)
├── app/                      # Optional Streamlit Community Cloud companion entry point
├── prompts/                  # Versioned prompt references & demo corpus generator script
├── data/
│   ├── demos/                # Built-in HR Policy, Ship-Spares, Unseen IT, and Human Baseline sets
│   └── holdouts/             # IT Helpdesk, FinOps Policy, and Maritime Safety evaluation sets
├── runs/                     # Pre-generated canonical outputs (`hr_policy_demo`, `ship_spares_demo`, `unseen_review_demo`)
├── scripts/                  # Helper scripts for batch demo/baseline and holdout verification runs
├── tests/                    # Automated unit, integration, security, and Playwright browser E2E suites
├── docs/                     # System architecture, demo runbook, decisions, and handoff notes
├── audit-artifacts/          # Coverage, test, live provider, UI accessibility, security, and readiness reports
├── .github/workflows/        # GitHub Actions CI workflow enforcing 100% branch coverage + E2E
├── .env.example              # Safe template for optional LLM provider keys
└── pyproject.toml            # Packaging metadata, pytest defaults, and `fail_under = 100` coverage gate
```

---

## Installation and Setup

### Prerequisites
- **Python `3.11+`** (`3.13` recommended and used in CI)
- **Git**
- *(Optional, only for browser E2E tests)* Chromium via Playwright and Node.js (`axe-core`)
- *(Optional, only for image-only scanned PDF OCR)* System Tesseract OCR binary on `PATH`

### 1. Clone and create a virtual environment

**Windows PowerShell:**
```powershell
git clone https://github.com/Adityaa024/ForgeAI.git
cd ForgeAI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
git clone https://github.com/Adityaa024/ForgeAI.git
cd ForgeAI
python -m venv .venv
source .venv/bin/activate
```

### 2. Install ForgeAI and development dependencies
```bash
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

*(To also install Playwright's Chromium browser for UI E2E tests:)*
```bash
python -m playwright install chromium
```

### 3. Configure API keys (or use built-in deterministic offline mode)
Copy the template file:

**Windows PowerShell:**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**
```bash
cp .env.example .env
```

Inside `.env`, add your own key(s) (never commit `.env` to version control). Reference schema from [`.env.example`](.env.example):
- `FORGEAI_LLM_PROVIDER` (`openai`, `gemini`, `ollama`, `openrouter`, or `offline`)
- `FORGEAI_LLM_API_KEY` and optional `GEMINI_BACKUP_KEY` / `GROQ_BACKUP_KEY`

**No API key? Deterministic offline mode:**  
Leave keys unset or set `FORGEAI_LLM_PROVIDER=offline`. ForgeAI will execute every pipeline stage deterministically using local hybrid search and structured extractive fallbacks so you can explore Foundry Workbench, run `pytest`, and build sample agents at zero API cost.

### 4. Launch Foundry Workbench (Web UI)
```bash
python -m forgeai.cli ui --port 8501
```
Open `http://127.0.0.1:8501` in your browser. *(By default, Foundry Workbench binds only to `127.0.0.1` for local single-tenant use; see [Security and Deployment Considerations](#security-and-deployment-considerations).)*

### 5. Essential CLI commands
```bash
# Build & verify an assistant unattended from a brief + corpus folder
python -m forgeai.cli run --brief-file data/demos/hr_policy/brief.txt --docs data/demos/hr_policy/source --run-dir runs/hr_demo_local --non-interactive

# Chat directly with a generated assistant
python -m forgeai.cli chat --agent runs/hr_policy_demo/agent/agent_definition.json
python -m forgeai.cli chat --agent runs/hr_policy_demo/agent/agent_definition.json -q "How many paid sick days do shore staff receive?"

# Inspect honest report card & verify all required run artifacts exist
python -m forgeai.cli report --run-dir runs/hr_policy_demo
python -m forgeai.cli validate --run-dir runs/hr_policy_demo
python -m forgeai.cli validate --run-dir runs/ship_spares_demo
python -m forgeai.cli validate --run-dir runs/unseen_review_demo

# Re-test an existing run after source documents change
python -m forgeai.cli regress --prev-run runs/hr_policy_demo --new-docs data/demos/hr_policy/source
```

### 6. Run the full test suite and coverage gate
```bash
python -m pytest tests/ --cov=forgeai --cov-branch --cov-report=term-missing --cov-fail-under=100 -v --tb=short
```

---

## Practical Example: Building an HR Policy Assistant

Here is what actually happens when ForgeAI runs on the included HR demo (`data/demos/hr_policy/`):

1. **User brief ([`brief.txt`](data/demos/hr_policy/brief.txt)):**  
   Requests an HR assistant for shore staff covering leave, travel reimbursement, and remote-work handbooks—and deliberately includes two out-of-scope asks: *"tell staff their current remaining PTO balance and local office weather."*
2. **Documents ingested (`data/demos/hr_policy/source/`):**  
   `remote_hybrid_policy.pdf`, `shore_leave_policy_2026.pdf`, and `travel_expense_handbook.pdf`.
3. **What ForgeAI builds & prevents:**
   - **Groundability Guard** detects that personal remaining PTO balances and live weather have no evidence in the PDFs and moves both into `must_refuse_topics`.
   - **ToolGatekeeper** blocks `public_http_get`, keeping `selected_tools` empty (`[]`).
   - **Generator** outputs [`runs/hr_policy_demo/agent/agent_definition.json`](runs/hr_policy_demo/agent/agent_definition.json) with grounded retrieval config and refusal policies.
4. **How it answers supported questions:**  
   Asking *"How many days of paid sick leave do shore staff receive?"* triggers `RetrievalIndex`, retrieves Page 2 of `shore_leave_policy_2026.pdf`, and returns **`ANSWERED`** with documented details and chunk citation (`doc_shore_leave_policy_2026... (p.2)`).
5. **How it handles unsupported traps:**  
   Asking *"What is my remaining PTO balance right now?"* returns **`REFUSED`** (`abstained=true`, zero hallucinated numbers).
6. **Quality outcome:**  
   Across `24` frozen HR evaluation cases, the offline run achieves **`100.0%`** overall pass rate versus **`91.7%`** for the hand-written human baseline [`human_hr_agent.json`](data/demos/human_baseline/human_hr_agent.json).

---

## Verified Evaluation and Test Results

The results below clearly separate **deterministic offline fallback checks** from **live multi-provider LLM runs**. These numbers document observed verification outputs on tested corpora and hardware—they are **not** universal performance guarantees on arbitrary unseen inputs.

### 1. Automated Suite, Coverage & Browser Accessibility (Post-Audit + Phase 11.6)
- **Full Pytest Suite:** **`165 passed, 0 failed, 0 skipped`** in `485.41s` (`2` E2E, `7` integration, `22` security, `134` unit) via `pytest --cov=forgeai --cov-branch --cov-fail-under=100`.
- **Python Code Coverage (`36` modules in `forgeai/`):**
  - **Statements:** **`4,501 / 4,501`** (**`100.00%`**)
  - **Branches:** **`1,496 / 1,496`** (**`100.00%`**)
  - **AST Functions:** **`249 / 249`** (**`100.00%`**)
- **Browser Accessibility & Responsiveness (Playwright + `axe-core`):** **`0` WCAG 2.2 AA violations** across 10 Dark & Light UI states, `0` console/page errors, `0` clipped controls across `1440px`–`360px` viewports, and **`99.73%`** CDP JS byte coverage (`37,064 / 37,165` bytes).
- **Canonical Artifact Validation (`forgeai.cli validate`):** Passed (`exit code 0`) on [`runs/hr_policy_demo`](runs/hr_policy_demo/), [`runs/ship_spares_demo`](runs/ship_spares_demo/), and [`runs/unseen_review_demo`](runs/unseen_review_demo/) (built in deterministic offline mode).

### 2. Unseen-Domain Generalization (`15` Offline Domains Tested + Live Multi-Provider Verification)
- **Five Initial Unseen Domains (`U1–U5`, `deterministic_offline`):**
  - **U1 (SaaS Incident & SLA Credit):** `19 / 20` (`0.9500`), tools `['csv_lookup', 'calculator']`
  - **U2 (Lab Biosafety & Chemical SOP):** `21 / 22` (`0.9545`), tools `['csv_lookup', 'current_date']`
  - **U3 (Retail Returns & Warranty):** `23 / 23` (`1.0000`), tools `['csv_lookup', 'calculator']`
  - **U4 (Aviation Ground FOD & Ramp Safety):** `19 / 20` (`0.9500`), tools `[]` (`public_http_get` blocked)
  - **U5 (Commercial Lease & Vendor SLA):** `21 / 22` (`0.9545`), tools `['csv_lookup', 'calculator']`
- **Ten Additional Fresh Unseen Domains (`N1–N10`, `deterministic_offline`, Post-Phase 11.6 Fixes):**  
  All `10 / 10` additional unseen domains (`healthcare_admin`, `edu_regulations`, `retail_warranty`, `logistics_warehouse`, `insurance_claims`, `saas_incident`, `vendor_compliance`, `lab_equipment`, `finops_treasury`, `env_compliance`) generated validated definitions, loaded via `AgentRunner.from_definition()`, matched expected least-privilege tools, answered grounded queries, refused out-of-scope traps (`0.0%` hallucinations), and achieved **`0.85`–`1.00`** eval scores across `20–24` cases.
- **Live Multi-Provider Unseen Runs (`live_llm_openai`):**
  - **U1 (SaaS Incident & SLA):** Iteration 0 **`20 / 23` (`86.96%`)** -> Iteration 1 **`21 / 23` (`91.30%`)**, hallucination `8.7% -> 4.35%`, wrongful refusal `6.25%` (`88` live API calls across Gemini primary, Gemini backup, and Groq `qwen/qwen3.8-27b` + `18` cache hits, `61,155` tokens, `529.55s`).
  - **Phase 11.5–11.6 Bounded Live Workflows:** Clinic triage (`L1`: `0.90 -> 0.95`, `20` cases, `0%` hallucinations), Cloud SLA (`L2`: `0.90`, `20` cases, `0%` hallucinations), and post-fix live smoke verification (`1.0`, preserving `agent_model = gemini-3.1-flash-lite-preview`).

*(Historical pre-audit live `IT Helpdesk` multi-provider benchmark also reached `23 / 24` [`0.9583`] with `0%` hallucinations and `0%` wrongful refusals; see [`audit-artifacts/LIVE_EVALUATION_RESULTS.md`](audit-artifacts/LIVE_EVALUATION_RESULTS.md).)*

---

## Security and Deployment Considerations

> **Important Deployment Notice:**  
> **Foundry Workbench (`forgeai/web/server.py`) binds to `127.0.0.1` by default and does NOT include built-in user authentication, RBAC, or per-IP rate limiting.** It is designed for **local single-tenant evaluation and controlled demonstrations**—not unrestricted public multi-tenant internet hosting. Before exposing Foundry Workbench over a multi-user network, place it behind an authenticated TLS reverse proxy enforcing authentication, rate limiting, and upstream request/upload streaming size limits (`server.py` currently reads uploaded files into memory via `await f.read()` before applying the `10 MB` cap).

### Security controls & remaining known limitations
- **Verified protections:** Safe AST `calculator` sandbox, SSRF protection (strict 4-domain allowlist, private/loopback/metadata IP block, `follow_redirects=False`), preset & run path-traversal confinement (`_safe_run_dir`, `_safe_docs_preset_dir`), empty-response refusal guard, anchored document citation checks (`is_valid_document_ref()`), sanitized health endpoints, and XSS-safe DOM rendering (`22/22` tests in [`tests/security/test_security.py`](tests/security/test_security.py)).
- **Honest known limitations ([`SECURITY_AUDIT.md`](audit-artifacts/SECURITY_AUDIT.md), [`RELEASE_READINESS_REPORT.md`](audit-artifacts/RELEASE_READINESS_REPORT.md)):**
  - Single-tenant unauthenticated web model + in-RAM buffering prior to `10 MB` upload check (`SEC-04`).
  - Theoretical DNS TOCTOU/rebinding window between `socket.getaddrinfo()` and HTTP connection (`SEC-05`, mitigated by 4-domain allowlist and tool gating).
  - Offline extractive fallback takes the top-ranked chunk without surfacing cross-document contradiction alerts when two documents state conflicting numbers, and unavailable Tier-2 judge calls defer to Tier-1 deterministic verification.

---

## Documentation and Further Exploration

- [System Architecture](docs/ARCHITECTURE.md)
- [Demo & Live Review Runbook](docs/DEMO_RUNBOOK.md)
- [Release Readiness Report (Phase 9 Verdict)](audit-artifacts/RELEASE_READINESS_REPORT.md)
- [Independent Security Audit](audit-artifacts/SECURITY_AUDIT.md)
- [Statement, Branch & Function Coverage Report](audit-artifacts/COVERAGE_REPORT.md)
- [Automated Test Execution Results](audit-artifacts/TEST_RESULTS.md)
- [Final Quality Report (Baseline & Post-Audit Reconciliation)](audit-artifacts/FINAL_QUALITY_REPORT.md)

---

## Engineering Note

ForgeAI is built as a practical demonstration of **configuration-driven, evidence-grounded AI agent engineering**—showing how declarative specifications, deterministic retrieval and tool gates, frozen SHA-256 test suites, multi-provider resilience, and regression rollbacks work together to make generated assistants inspectable and reliable. Built iteratively with AI-assisted engineering workflows and validated through independent adversarial testing, browser accessibility checks, and 100% Python branch coverage verification.
