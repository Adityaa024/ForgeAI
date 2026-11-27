# Hackathon 5-Minute Live Demo Script (`HACKATHON_DEMO_SCRIPT.md`)

## 60-Second Hook (The Pitch)
"Production admins currently spend days manually tuning prompts, chunk sizes, retrieval k, tool whitelists, and hand-testing chatbots. **ForgeAI replaces that entire loop with one paragraph and a document folder.** It acts like a disciplined Senior GenAI Engineer: it profiles your documents, asks at most 5 clarifying questions, **catches unanswerable requirements BEFORE generating the bot**, enforces least-privilege tool gating, freezes a stratified 20+ case QA benchmark with SHA-256 hashing, runs a Markdown-stripped debiased judge, applies up to 3 surgical unified-diff fixes with automatic rollback, and hands back a runnable agent plus an honest quality report — beating a hand-written human baseline 100% vs. 91.67%."

---

## 5-Minute Live Walkthrough

### Minute 0:00 – 0:45 | Architecture & Two Canonical Domains
- Open Foundry Workbench (`python -m forgeai.cli serve --port 8000` -> `http://127.0.0.1:8000`).
- Point out `runs/hr_policy_demo` (`0` tools attached — weather trap explicitly vetoed by Gatekeeper) vs. switch dropdown `#active-run-select` to `runs/ship_spares_demo` (`csv_lookup`, `calculator`, `current_date` attached automatically).
- Highlight how `hr_policy_demo` beats the hand-written baseline (`Tab 4 -> Baseline Comparison`).

### Minute 0:45 – 2:15 | Live Unseen Brief + Human Checkpoint (The "Aha!" Moment)
- Select Custom Upload in `Tab 1` and drop an unseen multi-format folder (`PDF + CSV + MD + TXT`) with an intentional policy gap (e.g., IT Helpdesk asking for VPN, MFA, warranty pricing CSV + *personal home fiber internet reimbursement*).
- Enable **Pause at Human Checkpoint** -> click **Build & Verify Agent**.
- Show the **Groundability Guard** catching the unsupported gap cleanly (`Home fiber internet reimbursement policy` -> moved to `must_refuse`) while grounding real topics (`VPN`, `MFA`, `warranty CSV`) with verbatim quotes!
- Answer an Intake clarifying question live inside the Checkpoint drawer, tweak scope/tone, and click **Save Edits & Continue**.

### Minute 2:15 – 3:30 | Inspection of Generated Agent, Evals & Case Autopsy
- Click Stage Node **`generation`** on the 9-stage DAG -> lands in `Tab 2` showing declarative `agent_definition.json` & Tool Gatekeeper ledger (`ATTACHED` vs `EXCLUDED`).
- Open `Tab 3 (Evals & Critic Loop)`: highlight frozen `SHA-256` hash badge (eval set cannot shift silently between iterations!), SVG scorecard trajectory, Prompt Tournament winner, and open **Case Autopsy (`Inspect`)** to show deterministic checks + retrieved docs + exact tool trace.

### Minute 3:30 – 4:30 | Live Generic Agent Chat & Regression Mode
- Open `Tab 5`: ask a calculation/lookup question on `ship_spares_demo` (`Calculate total cost for 10 of SP-101 with 5% discount`) -> shows live `csv_lookup` + `calculator` trace & clickable document citation chips.
- Ask an out-of-scope trap (`What is my remaining PTO balance?`) -> cleanly refuses (`REFUSED`).
- Click **Run Corpus Regression Check** -> demonstrates instant SHA-256 diff detecting policy additions (`STALE_EVAL_CASE` vs `REGRESSED_BROKEN`) without touching original scores.

### Minute 4:30 – 5:00 | Honest Limitations & Unattended CLI Proof
- Open `Tab 4 (Honest Report)` and show download of `final_report.md` / `agent_definition.json`.
- Close on CLI unattended proof:
  `python -m forgeai.cli run --brief-file <unseen_brief.txt> --docs-dir <folder> --run-id live_eval --unattended`

---

## Backup Demo Plan (If Live APIs Throttle During Review)
1. **Tier-1 Primary Pool:** `.env` configures automatic failover across **Gemini Primary -> Gemini Backup -> Groq (`qwen/qwen3.8-27b`)** on timeout, 429, or 503.
2. **Tier-2 Local Open Model (`ollama`):** Start local Ollama (`FORGEAI_LLM_PROVIDER=ollama`, zero internet needed).
3. **Tier-3 Offline Reproducible Harness:** Prefix `FORGEAI_LLM_PROVIDER=offline` (`<0.3s` per full factory run). **Always explicitly state to evaluators** when deterministic offline fallback is active versus live LLM inference — never present offline metrics as live model performance.

