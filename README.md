<p align="center">
  <img src="docs/assets/forgeai_logo.png" alt="ForgeAI — The Agent That Builds Agents" width="900" />
</p>

<p align="center">
  <strong>Turn your company manuals, spreadsheets, and a one-paragraph goal into a tested, trustworthy AI assistant—automatically.</strong>
</p>

<p align="center">
  <a href="https://forgeai-732n.onrender.com"><img src="https://img.shields.io/badge/Live%20Demo-Open%20on%20Render-10b981?style=for-the-badge&logo=render&logoColor=white" alt="Live Demo on Render" /></a>
  <a href="https://youtu.be/Os5BrV8CWyA"><img src="https://img.shields.io/badge/YouTube-Watch%20Full%20Walkthrough-ff0000?style=for-the-badge&logo=youtube&logoColor=white" alt="YouTube Demo Video" /></a>
  <a href="https://github.com/Adityaa024/ForgeAI/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/Adityaa024/ForgeAI/ci.yml?style=for-the-badge&label=CI" alt="CI Status" /></a>
  <img src="https://img.shields.io/badge/Tests-168%20Passed-22d3ee?style=for-the-badge" alt="168 Tests Passed" />
  <img src="https://img.shields.io/badge/Coverage-100%25%20Stmt%20%26%20Branch-f59e0b?style=for-the-badge" alt="100% Coverage" />
</p>

---

## Watch the Complete End-to-End Video Walkthrough

Click the thumbnail below to watch **ForgeAI** running live end to end on Render with voice narration—from downloading sample CSVs and uploading unseen documents, through the Human Checkpoint, Groundability Guard, Prompt Tournament, Case Autopsy, Live Tool Chat, Regression Checks, and Mobile/CLI parity:

<p align="center">
  <a href="https://youtu.be/Os5BrV8CWyA">
    <img src="https://img.youtube.com/vi/Os5BrV8CWyA/maxresdefault.jpg" alt="Watch ForgeAI End-to-End Demo on YouTube" width="760" />
  </a>
</p>

- **YouTube Video:** https://youtu.be/Os5BrV8CWyA
- **Live Web App (Render):** **https://forgeai-732n.onrender.com** *(Free-tier hosting may take ~20–30 seconds to wake up on first visit.)*

---

## Table of Contents

1. [What Is ForgeAI? (Explained Simply)](#what-is-forgeai-explained-simply)
2. [How to Use ForgeAI in 4 Easy Steps](#how-to-use-forgeai-in-4-easy-steps)
3. [Application Showcase](#application-showcase)
4. [Every Feature Covered (Step-by-Step Guide)](#every-feature-covered-step-by-step-guide)
5. [How the Whole System Connects](#how-the-whole-system-connects)
6. [Technology Stack & Project Map](#technology-stack--project-map)
7. [Run ForgeAI on Your Own Computer](#run-forgeai-on-your-own-computer)
8. [Verified Quality, Tests & Honest Limitations](#verified-quality-tests--honest-limitations)
9. [Security & Deployment Notice](#security--deployment-notice)

---

## What Is ForgeAI? (Explained Simply)

Imagine you have a folder full of PDF handbooks, price spreadsheets (`.csv`), and company rules, and you want an AI helper for your team.

Normally, a software engineer has to spend days writing prompts, wiring up search, blocking dangerous actions, inventing quiz questions to test the bot, and manually checking whether the bot is making things up.

**ForgeAI automates that entire job.** Think of it as an **automated QA manager + assistant builder**:

1. **You tell ForgeAI what you want in one plain-English paragraph** (for example: *"Answer HR leave and travel policy questions for staff, and refuse personal PTO balance or weather asks"*).
2. **You point to a folder of files** (PDFs, CSVs, TXT, or Markdown).
3. **ForgeAI checks what is actually possible**, asks a few short clarifying questions, blocks unsafe tools, builds the assistant, creates a **20+ question exam directly from your files**, grades the assistant honestly, fixes weak spots automatically (undoing any change that makes scores worse), and gives you a **ready-to-use chatbot with page/row receipts for every answer**.

### Why not just paste files into a regular chatbot?

| Regular Chatbot | ForgeAI Agent Factory |
|---|---|
| May guess or invent answers when a document is missing info | **Reality Check first:** Scans your docs upfront and turns missing topics into strict refusal rules |
| Can misuse tools or browse external sites unnecessarily | **Least-Privilege Lock:** Only attaches tools your task actually needs (e.g., an HR bot never gets web access) |
| Hard to tell if it still works after you change a prompt or PDF | **Frozen Exam + Rollback:** Locks test questions with a fingerprint, grades every answer, and automatically reverts bad edits |
| Gives confident answers with vague sources | **Receipts on every answer:** Cites exact file IDs, PDF pages, or CSV rows—or politely refuses out-of-scope traps |
| Crashes or costs money if API keys run out | **Works even offline:** Automatically switches backup providers or runs free local deterministic mode |

---

## How to Use ForgeAI in 4 Easy Steps

Open **[https://forgeai-732n.onrender.com](https://forgeai-732n.onrender.com)** (or run locally). The interface guides you with a **What to do next** banner at the top and **About This Tab** cards on every screen:

1. **Pick a Preset or Upload Your Own Files (Tab 1 — Factory Console):**
   - Choose a ready-made domain preset (**HR Policy**, **Ship Spares**, or **IT Onboarding**), **or** click **Download Sample CSV** (`parts_catalogue.csv` / `approved_hardware.csv`) right inside the upload box and upload your own `.pdf`, `.csv`, `.txt`, or `.md` files.
2. **Review the Brief & Click Build & Verify Agent:**
   - Edit the one-paragraph brief to say what your assistant should answer, calculate, and strictly refuse. Keep `Max Optimizer Iters = 1` for fast ~1.5–3 minute builds (or enable optional **Prompt Tournament** and **Human Checkpoint**).
3. **Approve Boundaries & Inspect Proof (Tabs 2–4):**
   - If you enabled **Human Checkpoint**, answer any clarifying questions and adjust the tone or refusal list before generation.
   - Check **Tab 2** to see what topics passed the groundability check and which tools were allowed vs. blocked.
   - Check **Tab 3 & Tab 4** to inspect the frozen exam score, tournament winner, self-repair diffs, clickable **Case Autopsy** breakdown, and downloadable reports (`agent_definition.json`, `eval_dataset.json`, `scorecard.json`, `final_report.md`).
4. **Chat Live & Test Document Updates (Tab 5 — Agent Chat & Regression):**
   - Ask real questions, test math/CSV/date tool calls, try tricky out-of-scope traps, or run **Corpus Regression** to see what happens when policy PDFs change.

---

## Application Showcase

All screenshots below were captured directly from the live **Foundry Workbench** web application:

### 1. Factory Console, Preset Chips, Demo CSVs & Live 9-Stage DAG
![Foundry Workbench Factory Console](audit-artifacts/ui/screenshots/desktop_1440_console.png)
*Desktop view showing the guided "What to do next" bar, About Tab summary, downloadable preset & sample CSV links, 9-stage live pipeline DAG (`INTAKE` through `REPORTING`), corpus manifest, and Multi-Provider Quota & Health Monitor.*

### 2. Light Mode & Build Configuration
![Foundry Workbench Light Mode](audit-artifacts/screenshots/factory_console.png)
*High-contrast Light Theme option running the HR Policy benchmark (`100.0%` offline verification) with inspectable source manifests.*

### 3. Honest Quality Report & Human Baseline Comparison
![Honest Report and Human Baseline Comparison](audit-artifacts/screenshots/report_and_baseline.png)
*Tab 4 displaying the downloadable executive Markdown report, flagged unsupported topics, and a side-by-side accuracy comparison against a hand-written human agent on the identical frozen exam.*

### 4. Generic Agent Chat Runner, Citations & SHA-256 Regression
![Agent Chat Runner with Citations](audit-artifacts/screenshots/agent_chat_runner.png)
*Tab 5 running live Q&A with document citation chips, safe DOM sanitization against script injection, and SHA-256 corpus regression tracking.*

### 5. Responsive Tablet View (`768px`)
![Tablet Portrait Responsive Layout](audit-artifacts/ui/screenshots/tablet_port_768_console.png)
*Verified responsive layout across Desktop (`1440px`), Tablet (`768px`), and Mobile (`360px`) with zero WCAG 2.2 AA accessibility violations.*

---

## Every Feature Covered (Step-by-Step Guide)

```mermaid
flowchart LR
    A["1. Plain-English Brief + Files"] --> B["2. Read & Sanitize Corpus"]
    B --> C["3. Intake Interview (Up to 5 Qs)"]
    C --> D["4. Reality Check (Groundability Guard)"]
    D --> E{"5. Optional Human Review"}
    E -- "Approve or Edit" --> F["6. Build Agent Blueprint + Lock Tools"]
    E -- "Abort" --> X["Stop Cleanly"]
    F --> G["7. Create Frozen Exam (SHA-256)"]
    G --> H["8. Run Agent & Grade Honestly"]
    H --> I{"9. Self-Repair Loop (Max 3 Tries)"}
    I -- "Score Drops? Roll Back" --> J["Keep Safer Version"]
    I -- "Improved or Complete" --> K["10. Live Chat + Honest Report + Downloads"]
```

- **Document Ingestion & Injection Shield (`forgeai/ingestion/`):** Reads PDFs (using `pymupdf`, `pypdf` fallback, and optional `tesseract` OCR for scanned pages), CSV tables, TXT, and Markdown files while stripping hidden `<system>` prompt-injection tricks.
- **Hybrid Local Search (`forgeai/retrieval/`):** Combines three local search techniques inside SQLite (`FTS5` keyword matching + word `TF-IDF` + character n-gram `TruncatedSVD`) merged with Reciprocal Rank Fusion (`RRF`)—so search works without needing paid embedding APIs.
- **Groundability Guard (`forgeai/grounding/`):** Verifies whether your documents actually contain evidence for every topic you asked for. Anything missing (like live weather or personal PTO balances) is automatically turned into an explicit **Must-Refuse** rule before the bot is created.
- **Human Checkpoint (`forgeai/intake/`):** Optional pause letting a human answer clarifying questions, tweak tone, or add extra off-limits topics before generation proceeds.
- **Least-Privilege Tool Gatekeeper (`forgeai/generator/`, `forgeai/tools/`):** Inspects 4 built-in safe tools and attaches only what the brief and files strictly justify:
  - `csv_lookup` — filters and reads rows from uploaded spreadsheets.
  - `calculator` — safe AST math evaluator blocking arbitrary code execution or huge exponents.
  - `current_date` — reads today's date for eligibility/warranty window checks.
  - `public_http_get` — strict HTTPS GET allowlisted to 4 public hosts (`open-meteo.com`, `worldtimeapi.org`, `exchangerate-api.com`), blocking private/metadata IPs and redirects.
- **Prompt Tournament (`forgeai/generator/tournament.py`):** Tests 3 distinct instruction styles (*Strict Extractive*, *Structured Analyst*, *Balanced Concise*) on a stratified sample and uses position-debiased tie-breaking to pick the winner.
- **Frozen Exam + Honest Judge (`forgeai/evaluation/`):** Auto-generates `20+` corpus-derived test cases (single-doc, multi-doc, tool/math, edge phrasing, and refusal traps), locks them with a **SHA-256 fingerprint**, and combines deterministic citation/tool/contract checks with LLM factual verification. Note: an `80%–95%` (`PASS_WITH_LIMITATIONS`) score reflects honest testing on tricky edge cases—you can click **Inspect** on any row in Tab 3 for a full **Case Autopsy**.
- **Critic-Optimizer with Rollback (`forgeai/optimization/`):** Reads failing cases, diagnoses why they failed, applies targeted fixes to prompts or retrieval settings (max 3 rounds), and **automatically rolls back** any patch that hurts overall score, accuracy, citations, or refusal safety.
- **Corpus Regression Mode (`forgeai/optimization/regression.py`):** When documents are added or edited, ForgeAI hashes every file, re-runs your old test cases, and separates real regressions (`REGRESSED_BROKEN`) from outdated tests (`STALE_EVAL_CASE`).
- **Multi-Provider Failover & Offline Mode (`forgeai/llm/`):** Automatically routes and tracks quotas across Gemini primary, Gemini backup project keys, Groq `qwen/qwen3.8-27b`, or local Ollama—and includes a complete `offline` deterministic fallback mode so you can explore the full factory without API keys or charges.

---

## How the Whole System Connects

Instead of generating risky freeform Python scripts for each bot, ForgeAI compiles a portable, inspectable **declarative blueprint (`agent_definition.json` / `.yaml`)** executed by one generic runtime engine (`AgentRunner`):

```text
ForgeAI/
├── forgeai/                  # Core Python engine, generic runtime, tools & web backend
│   ├── cli.py                # Terminal CLI (`run`, `chat`, `report`, `validate`, `regress`, `ui`)
│   ├── orchestrator.py       # 9-stage pipeline state machine & corpus index cache
│   ├── ingestion/ & retrieval/  # PDF/CSV/TXT/MD readers, OCR, SQLite FTS5 + TF-IDF + SVD search
│   ├── intake/ & grounding/  # Clarifying questions, Human Checkpoint & Groundability Guard
│   ├── generator/ & tools/   # Declarative AgentDefinition, ToolGatekeeper, PromptTournament & safe tools
│   ├── runtime/              # Generic AgentRunner, preflight injection defense & citation validator
│   ├── evaluation/ & optimization/  # Frozen SHA-256 EvalGenerator, Debiased Judge, Critic-Optimizer & Regression
│   ├── reporting/            # Honest Markdown & JSON quality scorecards + human baseline diff
│   ├── llm/                  # Project/org quota tracker, circuit breakers, error taxonomy & cache
│   └── web/                  # FastAPI server (`server.py`) & Foundry Workbench UI (`static/`)
├── data/
│   ├── demos/                # Built-in HR Policy, Ship Spares, Unseen IT & Human Baseline files
│   └── holdouts/             # Additional IT Helpdesk, FinOps & Maritime Safety evaluation domains
├── runs/                     # Committed completed demo runs (`hr_policy_demo`, `ship_spares_demo`, `unseen_review_demo`)
├── tests/                    # Automated unit, integration, security & Playwright E2E suites (168 tests)
├── docs/                     # Architecture diagrams, runbooks & logo asset
├── audit-artifacts/          # Verified coverage, security, accessibility & telemetry reports
└── .github/workflows/ci.yml  # Automated GitHub Actions CI gate
```

### Key Technologies Used
- **Backend & CLI:** Python `3.11+` (`3.13` tested), `FastAPI`, `Uvicorn`, `Pydantic`, `Click`, `Rich`
- **Web Interface:** Accessible HTML5, CSS3, and Vanilla ES6 JavaScript (zero third-party JS frameworks, XSS-safe DOM rendering) + optional `Streamlit` companion (`app/streamlit_app.py`)
- **Documents & Search:** `PyMuPDF`, `pypdf`, `Pillow`, `pytesseract`, `SQLite FTS5`, `scikit-learn` (`TfidfVectorizer`, `TruncatedSVD`), `rank-bm25`
- **AI Providers:** `openai` SDK (compatible with Gemini, OpenAI, Groq, OpenRouter, and local Ollama), `httpx`
- **Verification:** `pytest`, `pytest-cov` (`100%` line + branch gate), `Playwright` Chromium, `axe-core`, `ReportLab`

---

## Run ForgeAI on Your Own Computer

### 1. Clone & set up Python (`3.11+`)

**Windows PowerShell:**
```powershell
git clone https://github.com/Adityaa024/ForgeAI.git
cd ForgeAI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

**macOS / Linux:**
```bash
git clone https://github.com/Adityaa024/ForgeAI.git
cd ForgeAI
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

*(Optional: run `python -m playwright install chromium` if you want to run browser E2E tests locally.)*

### 2. Choose Live API Keys or Free Offline Mode

Copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env   # Windows PowerShell (use `cp .env.example .env` on macOS/Linux)
```
- **Live AI Mode:** Set `FORGEAI_LLM_PROVIDER` (`gemini`, `openai`, etc.) and `FORGEAI_LLM_API_KEY` (plus optional `GEMINI_BACKUP_KEY` / `GROQ_BACKUP_KEY`) inside `.env`.
- **Zero-Cost Offline Mode:** Set `FORGEAI_LLM_PROVIDER=offline` (or leave keys blank) to run the entire UI, CLI, retrieval, and test pipeline locally at `$0` API cost.

### 3. Launch Foundry Workbench (Web UI)
```bash
python -m forgeai.cli ui --port 8501
```
Then open **http://127.0.0.1:8501** in your browser.

### 4. Terminal CLI Shortcuts
```bash
# Build & verify an assistant unattended from a brief + corpus folder
python -m forgeai.cli run --brief-file data/demos/hr_policy/brief.txt --docs data/demos/hr_policy/source --run-dir runs/hr_demo_local --non-interactive

# Chat with any built assistant
python -m forgeai.cli chat --agent runs/hr_policy_demo/agent/agent_definition.json -q "How many paid sick days do shore staff receive?"

# View honest report & validate required run artifacts
python -m forgeai.cli report --run-dir runs/hr_policy_demo
python -m forgeai.cli validate --run-dir runs/hr_policy_demo

# Re-test when source documents change
python -m forgeai.cli regress --prev-run runs/hr_policy_demo --new-docs data/demos/hr_policy/source

# Run the complete 168-test suite with 100% branch coverage gate
python -m pytest --cov=forgeai --cov-branch --cov-report=term-missing
```

---

## Verified Quality, Tests & Honest Limitations

- **Automated Test Suite (`168 passed, 0 failed`):** Verified across browser E2E (`tests/e2e/`), pipeline integration (`tests/integration/`), prompt-injection & SSRF/AST security (`tests/security/`), and full unit coverage (`tests/unit/`).
- **100.00% Python Code Coverage (`fail_under = 100` in [`pyproject.toml`](pyproject.toml)):** `4,741 / 4,741` statements and `1,590 / 1,590` branches covered across all `36` modules in [`forgeai/`](forgeai/).
- **Browser Accessibility & Responsiveness:** `0` WCAG 2.2 AA violations across Dark and Light UI modes via Playwright + `axe-core` across Desktop (`1440px`), Tablet (`768px`), and Mobile (`360px`).
- **Verified Multi-Domain Benchmarks:** Verified across built-in demos (**HR Policy**, **Ship Spares**), **Human Baseline** comparisons (`100.0%` factory vs. `91.7%` hand-written HR agent in offline evals), and `15+` unseen domains with `0%` ungrounded weather-tool leaks and deterministic secret-extraction refusals. *(Note: live LLM build latency and exact accuracy scores naturally depend on upstream API quota headroom—under free-tier rate limits, batch evaluation fails fast cleanly instead of hanging indefinitely.)*

---

## Security & Deployment Notice

> **Important Production Notice:**  
> Foundry Workbench binds to `127.0.0.1` locally by default and **does not include built-in user login/RBAC or per-IP rate limiting**. The Render URL (**https://forgeai-732n.onrender.com**) is provided as a public product showcase. Before deploying ForgeAI internally for multi-user teams, place it behind an authenticated HTTPS reverse proxy enforcing login, rate limits, and upstream upload size limits (`server.py` enforces a `10 MB` cap per file after reading into memory).

- **More Technical Docs:** [System Architecture](docs/ARCHITECTURE.md) • [Demo Runbook](docs/DEMO_RUNBOOK.md) • [Security Audit](audit-artifacts/SECURITY_AUDIT.md) • [Release Readiness](audit-artifacts/RELEASE_READINESS_REPORT.md)
