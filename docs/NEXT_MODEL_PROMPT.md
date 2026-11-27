# Next Model Continuation Prompt

Before making any changes in `d:\oceanai`, read:
1. `docs/AI_HANDOFF.md`
2. `docs/IMPLEMENTATION_STATUS.md`
3. `docs/DECISIONS.md`
4. `FORGEAI_MASTER_PROMPT.md`

Verify the workspace state by running:
- `pytest tests/ --cov=forgeai --cov-fail-under=90 -v` (on this Windows host, keep `TMP`/`TEMP` on `D:\oceanai\.tmp` since `C:` has 0 bytes free).
- `python -m forgeai.cli validate --run-dir runs/hr_policy_demo`

Optional next enhancements if a live LLM (Ollama or OpenAI-compatible key) becomes available:
- Re-run `scripts/run_demos_and_baseline.py` with live cross-family models (e.g., `qwen2.5:7b` agent + `llama3.1:8b` judge) to populate live Tier-2 semantic judge outputs alongside Tier-1 deterministic checks.
- Initialize git and deploy `app/streamlit_app.py` to Streamlit Community Cloud if public hosting is desired.

