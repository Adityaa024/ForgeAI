# ForgeAI — The Assistant That Builds AI Assistants

Imagine you need a helpful AI chatbot for your team — for example, an **HR policy helper** or a **parts ordering assistant** — and all your company rules live inside a messy folder of PDFs, spreadsheets, and text notes.

Normally, an engineer has to spend days writing instructions, wiring up search, picking tools, writing tests, and checking whether the bot makes things up.

**ForgeAI does that entire job for you automatically.**  
You simply give ForgeAI **one short paragraph** describing what you want and point it to your **folder of documents**. ForgeAI reads everything, builds a custom AI assistant, tests it like a strict QA engineer, fixes its mistakes, and hands you a **ready-to-use chat bot** along with an **honest report card**.

---

## How ForgeAI Works (In 7 Simple Steps)

Think of ForgeAI like hiring a careful builder + a tough quality inspector working together:

1. **Asks Smart Questions First (`Intake Interview`)**  
   Before building anything, ForgeAI peeks inside your folder and asks up to 5 short clarifying questions (like *"Who is this for?"* or *"What topics should it refuse to answer?"*). If you run it in automatic mode, it figures this out by itself.

2. **Checks What Your Files Actually Cover (`Reality Check / Groundability Guard`)**  
   If you ask for something your documents **don't** contain (for example, *"check tomorrow's weather"* or *"look up someone's personal leave balance"*), ForgeAI catches the gap up front and teaches the assistant to **politely refuse** instead of guessing or lying.

3. **Picks Only the Tools Needed (`Agent Builder + Safety Lock`)**  
   ForgeAI writes the assistant's instructions and attaches *only* the safe tools your task genuinely requires:
   - **Spreadsheet Search (`csv_lookup`)** — only if you have CSV price lists or catalogues.
   - **Safe Calculator (`calculator`)** — only for math like discounts or order totals (locked down so no unsafe code can ever run).
   - **Today's Date (`current_date`)** — only if questions depend on today's date.
   - **Public Web Lookup (`public_http_get`)** — blocked unless your task explicitly needs public weather/web info (for example, an HR bot or a ship "weather deck" manual will **not** accidentally get web access).

4. **Writes Its Own Exam From Your Documents (`Eval Generator`)**  
   ForgeAI automatically creates **20+ realistic test questions** directly from your files — including easy questions, questions combining two documents, math questions, tricky wording, and "trap" questions it is supposed to refuse. Then it locks the exam so the bot can't cheat by changing the test.

5. **Grades Every Answer Honestly (`Hybrid Judge`)**  
   Every answer is checked for:
   - Did it answer using facts actually found in your files?
   - Did it show **where** the answer came from (file name, page, or spreadsheet row)?
   - Did it refuse out-of-scope questions instead of making things up?
   - Did it accidentally refuse something it *could* have answered?

6. **Fixes Weak Spots Automatically — And Undoes Bad Edits (`Critic-Optimizer`)**  
   If the assistant scores below target, ForgeAI diagnoses *why* (e.g., search missed a page, or the bot was too shy and refused a valid question) and makes targeted improvements up to **3 rounds**. If an edit ever makes things worse or causes made-up answers, ForgeAI **automatically rolls it back** to the better version.

7. **Hands Over the App + an Honest Report Card (`Honest Reporting & Workbench UI`)**  
   You get a clean summary showing what works well, what still has limitations, which tools were allowed or blocked, and a live web dashboard where anyone on your team can test and chat with the finished assistant.

---

## Foundry Workbench (Visual Web App)

ForgeAI includes an easy web interface (**Foundry Workbench**) so non-technical users don't have to touch a terminal to build, inspect, or chat with an assistant.

| Factory Console & Live Provider Monitor | Honest Report Card & Baseline Comparison | Live Agent Chat with Citations |
|---|---|---|
| ![Factory Console](audit-artifacts/screenshots/factory_console.png) | ![Honest Report and Baseline](audit-artifacts/screenshots/report_and_baseline.png) | ![Agent Chat Runner](audit-artifacts/screenshots/agent_chat_runner.png) |

Inside the Workbench you can:
- Pick a built-in example or **drag-and-drop your own PDF, CSV, TXT, and Markdown files** (even **scanned PDFs** with OCR reading enabled when Tesseract is installed).
- Answer clarifying questions and **approve or edit the plan** before building (**Human Checkpoint**).
- Watch the 9 build steps light up in real time and inspect **Multi-Provider API Health** (see how many requests each AI key handled, response speed, and cache savings — with zero exposed passwords/keys).
- Inspect every passing or failing test case side-by-side (**Case Autopsy**), download all reports, test what breaks when documents change (**Regression Check**), or chat directly with your new assistant.

---

## Built-In Backup AI Keys (No More Single-Provider Failures)

Free AI APIs often slow down, hit per-minute limits, or throw temporary busy errors (`429` or `503`). ForgeAI handles this gracefully behind the scenes:

- **Automatic Failover Across Multiple Keys & Providers:** Supports two separate Google Gemini projects (`primary` + `gemini_backup`) plus fast Groq failover (`qwen/qwen3.8-27b`), balancing requests automatically across healthy keys.
- **Smart Cooldown Waiting & Caching:** Instead of crashing when an API asks to wait a few seconds, ForgeAI pauses briefly, reuses cached identical answers (`temperature=0.0`), trims overly long prompts, and recovers smoothly.
- **Total Honesty:** Live AI runs never secretly fake answers using offline templates — and the dashboard clearly labels whether usage numbers come from live provider headers or internal tracking.

---

## Real Tested Results (Measured Evidence)

### 1. Live Multi-Provider Test (`IT Helpdesk` Real API Run)
Tested across all three configured live credentials (`Gemini Primary`, `Gemini Backup`, and `Groq Backup`) on the IT Helpdesk knowledge base:
- **Accidental ("Wrongful") Refusals:** Dropped from **`68.4%–100%` down to `0.0%`** (the assistant stopped refusing valid questions).
- **Overall Live Score:** Improved from `0.48 -> 0.24` (before repairs) up to **`0.875` (Round 0) -> `0.9583` (`23/24` passed, Round 1)**.
- **Made-Up Facts (Hallucinations):** **`0.0%`** (`100%` grounded answers with citations and `100%` correct refusal on out-of-scope traps).
- **Provider Comparison on the Exact Same 25 Frozen Questions:**
  - `Gemini Primary` (`gemini-3.1-flash-lite-preview`): **`92.0%`** (`23/25`, `0` provider errors, `0%` hallucinations)
  - `Gemini Backup` (`gemini-3.1-flash-lite-preview`): **`92.0%`** (`23/25`, `0` provider errors, `0%` hallucinations)
  - `Groq Backup` (`qwen/qwen3.8-27b`): **`84.0%`** (`21/25`, **4–5x faster responses** at `~1.7s` each, `0` provider errors, `0%` hallucinations — scored slightly lower only because it gives shorter answers without repeating extra spreadsheet columns)

### 2. Ready-Made Examples Included in This Repository
You can open and inspect all generated files inside [`runs/`](runs/):
- **HR Policy Assistant** ([`runs/hr_policy_demo/`](runs/hr_policy_demo/)) — Reads 3 HR PDF manuals (`100%` vs. a hand-written human baseline of `91.67%`; correctly blocks web tools and catches leave-balance/weather traps).
- **Ship-Spares Procurement Assistant** ([`runs/ship_spares_demo/`](runs/ship_spares_demo/)) — Reads a parts CSV catalogue + 2 supplier PDFs (`100%` score; safely attaches spreadsheet lookup, calculator, and date tools).
- **Unseen IT Onboarding Review** ([`runs/unseen_review_demo/`](runs/unseen_review_demo/)) — Fresh IT onboarding folder built completely hands-free (`100%`).
- **Additional Tested Scenarios (`data/holdouts/`):** IT Helpdesk (`25/25`), Finance Operations (`24/24`), and Maritime Safety (`20/20`, accurately answering *"weather deck lashings"* without wrongly triggering weather-forecast blocks).

### 3. Automated Quality, Safety & Accessibility Checks
- **Automated Test Suite:** **`163 / 163` tests pass** (`0` failures).
- **Code Coverage:** **`100.00%`** across all 36 Python files (`4,453 / 4,453` lines of logic, `1,470 / 1,470` decision branches, and `246 / 246` functions tested).
- **Browser & Mobile Testing (Playwright):** All 25 user journeys verified end-to-end across 6 screen sizes (large desktop `1440px` down to small phone `360px`) with **`0` accessibility violations** (`WCAG 2.2 AA`) and **`0` console or page errors**.

---

## Quick Start (Run It Yourself)

### 1. Install
Make sure Python `3.11+` is installed, then run:
```bash
pip install -e ".[dev]"
```

### 2. Add Your API Keys (Optional — Works Offline Too!)
Copy `.env.example` to `.env` and add your Gemini and/or Groq key(s). Never commit `.env` to GitHub.  
*(If you don't add any keys, or set `FORGEAI_LLM_PROVIDER=offline`, ForgeAI still runs end-to-end using its built-in deterministic offline mode so you can try everything free.)*

### 3. Open the Visual Web App (Easiest Way)
```bash
python -m forgeai.cli ui --port 8501
```
Then open `http://localhost:8501` in your browser.

### 4. Or Use Simple Terminal Commands
```bash
# Build & test a new assistant automatically from a brief + folder of files
python -m forgeai.cli run \
  --brief-file data/demos/hr_policy/brief.txt \
  --docs data/demos/hr_policy/source \
  --run-dir runs/hr_demo_local \
  --non-interactive

# Chat with your finished assistant
python -m forgeai.cli chat --agent runs/hr_policy_demo/agent/agent_definition.json

# Print the honest report card & verify all output files exist
python -m forgeai.cli report --run-dir runs/hr_policy_demo
python -m forgeai.cli validate --run-dir runs/hr_policy_demo

# Re-test when your company documents are updated
python -m forgeai.cli regress --prev-run runs/hr_policy_demo --new-docs /path/to/updated_docs
```

---

## Project Folder Map (Where Everything Lives)

- `forgeai/` — Core engine (intake questions, groundability guard, search, tools, judge, optimizer, multi-provider router, web server).
- `runs/` — Complete saved outputs from the HR Policy, Ship-Spares Procurement, and Unseen IT runs.
- `data/` — Sample briefs, PDFs, CSV catalogues, and unseen test folders (`demos/` and `holdouts/`).
- `tests/` — All `163` automated unit, integration, security, and Playwright browser tests.
- `audit-artifacts/` — Detailed engineering reports, coverage proof, UI accessibility scans, and live provider benchmarks:
  - [`FINAL_QUALITY_REPORT.md`](audit-artifacts/FINAL_QUALITY_REPORT.md) — Overall summary of fixes, live runs, and test gates.
  - [`LIVE_WRONGFUL_REFUSAL_ANALYSIS.md`](audit-artifacts/LIVE_WRONGFUL_REFUSAL_ANALYSIS.md) — Plain case-by-case breakdown of why refusals happened and how they were fixed.
  - [`MODEL_BEHAVIOUR_COMPARISON.md`](audit-artifacts/MODEL_BEHAVIOUR_COMPARISON.md) — Gemini Primary vs. Gemini Backup vs. Groq Qwen vs. Offline mode on identical questions.
  - [`COVERAGE_REPORT.md`](audit-artifacts/COVERAGE_REPORT.md) — Full `100.00%` statement, branch, and function coverage table.

---

## Run All Tests Yourself

```bash
python -m pytest tests/ --cov=forgeai --cov-branch --cov-report=term-missing --cov-fail-under=100 -v --tb=short
```
