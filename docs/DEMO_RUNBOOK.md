# ForgeAI — Live Review & Demo Runbook

## 1. Environment Setup (Fresh Clone)

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
```

Optional LLM configuration (works offline in deterministic mode even without keys, or set keys / Ollama):
```bash
cp .env.example .env
# For Ollama:
# FORGEAI_LLM_PROVIDER=ollama
# FORGEAI_LLM_MODEL=qwen2.5:7b
# FORGEAI_JUDGE_MODEL=llama3.1:8b
```

## 2. Live Review Unseen Brief (Unattended, Zero Input Blocking)

```bash
python -m forgeai.cli run \
  --brief-file /path/to/unseen_brief.txt \
  --docs /path/to/unseen_documents \
  --run-dir runs/live_review \
  --non-interactive
```

## 3. Chat with Any Generated Agent

```bash
python -m forgeai.cli chat --agent runs/hr_policy_demo/agent/agent_definition.json
python -m forgeai.cli chat --agent runs/ship_spares_demo/agent/agent_definition.json
```

## 4. Validate & Inspect Reports

```bash
python -m forgeai.cli validate --run-dir runs/hr_policy_demo
python -m forgeai.cli report --run-dir runs/hr_policy_demo
python -m forgeai.cli regress --prev-run runs/hr_policy_demo --new-docs /path/to/updated_hr_docs
```

## 5. Launch Foundry Workbench UI

```bash
python -m forgeai.cli ui --port 8501
# Open http://127.0.0.1:8501
```

