"""Streamlit UI for ForgeAI (Stretch Goal S6 — Streamlit Community Cloud compatible)."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile

import streamlit as st

from forgeai.orchestrator import run_factory
from forgeai.runtime.agent_runner import AgentRunner

st.set_page_config(page_title="ForgeAI — Foundry Workbench", layout="wide")
st.title("ForgeAI — The Agent That Builds Agents")

tab_factory, tab_explorer, tab_chat = st.tabs(["Factory Runner", "Artifact Explorer", "Generic Agent Chat"])

with tab_factory:
    st.subheader("Launch Factory Run")
    brief = st.text_area(
        "One-paragraph brief",
        value="I need an assistant that answers HR policy questions for store staff across leave, travel, and remote-work handbooks.",
    )
    preset = st.selectbox("Corpus Folder", ["data/demos/hr_policy/source", "data/demos/ship_spares/source"])
    max_iters = st.slider("Max Optimizer Iterations", 0, 3, 2)
    if st.button("Build & Verify Agent"):
        with tempfile.TemporaryDirectory() as tmp:
            bp = Path(tmp) / "brief.txt"
            bp.write_text(brief, encoding="utf-8")
            out_dir = Path("runs") / "streamlit_run"
            manifest = run_factory(bp, Path(preset), out_dir, interactive=False, max_iterations=max_iters)
            st.success(f"Completed: {manifest.final_status.value}")

with tab_explorer:
    runs_root = Path("runs")
    run_dirs = sorted([d.name for d in runs_root.iterdir() if d.is_dir()]) if runs_root.exists() else []
    if run_dirs:
        sel = st.selectbox("Select Run", run_dirs)
        rep = runs_root / sel / "report" / "final_report.md"
        if rep.exists():
            st.markdown(rep.read_text(encoding="utf-8"))
    else:
        st.info("No runs found yet.")

with tab_chat:
    runs_root = Path("runs")
    run_dirs = sorted([d.name for d in runs_root.iterdir() if d.is_dir() and (d / "agent" / "agent_definition.json").exists()]) if runs_root.exists() else []
    if run_dirs:
        sel = st.selectbox("Select Agent Run", run_dirs, key="chat_run")
        q = st.text_input("Ask a question")
        if st.button("Ask") and q:
            runner = AgentRunner.from_definition(runs_root / sel / "agent" / "agent_definition.json")
            st.json(runner.answer(q))

