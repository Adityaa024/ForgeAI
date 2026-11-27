"""ForgeAI CLI — unified entry point for factory runs, chat, reporting, validation, regression, and UI."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel

console = Console()


@click.group()
@click.version_option(version="1.0.0", prog_name="ForgeAI")
def cli():
    """ForgeAI — The Agent That Builds Agents."""
    pass


@cli.command()
@click.option("--brief-file", "-b", type=click.Path(exists=True), required=True, help="Path to brief text file")
@click.option("--docs", "-d", type=click.Path(exists=True), required=True, help="Path to documents folder")
@click.option("--run-dir", "-r", type=click.Path(), required=True, help="Output run directory")
@click.option("--interactive/--non-interactive", default=True, help="Interactive or unattended mode")
@click.option("--unattended", is_flag=True, default=False, help="Alias for --non-interactive")
@click.option("--max-iterations", type=int, default=3, help="Max optimizer iterations (1-3)")
@click.option("--tournament/--no-tournament", default=True, help="Run prompt tournament before optimization")
@click.option("--max-tokens", type=int, default=500000, help="Token budget ceiling")
@click.option("--max-minutes", type=float, default=30.0, help="Wall-clock budget ceiling in minutes")
def run(
    brief_file: str,
    docs: str,
    run_dir: str,
    interactive: bool,
    unattended: bool,
    max_iterations: int,
    tournament: bool,
    max_tokens: int,
    max_minutes: float,
):
    """Run the ForgeAI factory end-to-end."""
    from forgeai.config import ForgeAIConfig
    from forgeai.orchestrator import run_factory

    is_interactive = interactive and not unattended and sys.stdin.isatty()
    cfg = ForgeAIConfig.from_env()
    cfg.budget.max_tokens = max_tokens
    cfg.budget.max_minutes = max_minutes

    console.print(Panel.fit(
        "[bold blue]ForgeAI — The Agent That Builds Agents[/bold blue]\n"
        f"Brief: {brief_file}\n"
        f"Docs: {docs}\n"
        f"Mode: {'Interactive' if is_interactive else 'Non-interactive (Unattended)'}",
        title="Factory Run",
    ))

    result = run_factory(
        brief_file=Path(brief_file),
        docs_dir=Path(docs),
        run_dir=Path(run_dir),
        interactive=is_interactive,
        max_iterations=min(max_iterations, 3),
        config=cfg,
        use_tournament=tournament,
    )
    console.print(f"\n[bold green]Run complete: {result.final_status.value}[/bold green]")
    console.print(f"Artifacts saved to: {run_dir}")


@cli.command()
@click.option("--agent", "-a", type=click.Path(exists=True), required=True, help="Path to agent_definition.json/yaml")
@click.option("--docs", "-d", type=click.Path(exists=True), required=False, help="Docs folder (auto-resolved if omitted)")
@click.option("--question", "-q", type=str, required=False, help="Single question (non-interactive)")
def chat(agent: str, docs: str | None, question: str | None):
    """Chat with any generated ForgeAI agent."""
    from forgeai.runtime.agent_runner import AgentRunner

    runner = AgentRunner.from_definition(Path(agent), docs_dir=Path(docs) if docs else None)

    if question:
        response = runner.answer(question)
        console.print(json.dumps(response, indent=2, default=str))
        return

    console.print(Panel.fit(f"[bold blue]Loaded agent:[/bold blue] {runner.definition.agent_name}", title="Agent Chat"))
    console.print("[green]Type 'quit' to exit.[/green]\n")
    while True:
        q = console.input("[bold cyan]You:[/bold cyan] ")
        if q.strip().lower() in ("quit", "exit", "q"):
            break
        response = runner.answer(q)
        console.print(f"\n[bold green]Agent:[/bold green] {response['answer']}")
        if response.get("citations"):
            for c in response["citations"]:
                console.print(f"  [dim]Citation: {c.get('document_id')} p.{c.get('page')} row={c.get('row')}[/dim]")
        if response.get("abstained"):
            console.print(f"[yellow]Abstained: {response.get('abstention_reason')}[/yellow]")
        console.print()


@cli.command()
@click.option("--run-dir", "-r", type=click.Path(exists=True), required=True, help="Run directory to report on")
def report(run_dir: str):
    """Display the honest quality report for a completed run."""
    report_path = Path(run_dir) / "report" / "final_report.json"
    if not report_path.exists():
        console.print(f"[red]No report found at {report_path}[/red]")
        sys.exit(1)
    from forgeai.schemas.report import FinalReport
    rpt = FinalReport.model_validate_json(report_path.read_text(encoding="utf-8"))
    console.print(rpt.to_markdown())


@cli.command()
@click.option("--run-dir", "-r", type=click.Path(exists=True), required=True, help="Run directory to validate")
def validate(run_dir: str):
    """Validate a run's artifacts are complete and consistent."""
    run_path = Path(run_dir)
    required = {
        "input/brief.txt": "Brief file",
        "input/source_manifest.json": "Source manifest",
        "requirements/requirements.json": "Requirements",
        "grounding/evidence_map.json": "Evidence map",
        "agent/agent_definition.json": "Agent definition",
        "evaluation/eval_set.jsonl": "Evaluation set",
        "evaluation/eval_set.sha256": "Eval set SHA-256",
        "report/final_report.json": "Final report",
        "run_manifest.json": "Run manifest",
    }
    all_ok = True
    for path, name in required.items():
        full = run_path / path
        if full.exists():
            console.print(f"  [green]OK[/green] {name}: {path}")
        else:
            console.print(f"  [red]MISSING[/red] {name}: {path}")
            all_ok = False
    if not all_ok:
        sys.exit(1)
    console.print("\n[bold green]All artifacts present.[/bold green]")


@cli.command()
@click.option("--prev-run", type=click.Path(exists=True), required=True, help="Previous run directory")
@click.option("--new-docs", type=click.Path(exists=True), required=True, help="Updated documents directory")
@click.option("--out", type=click.Path(), required=False, help="Output directory for regression report")
def regress(prev_run: str, new_docs: str, out: str | None):
    """Run corpus regression check against updated documents."""
    from forgeai.optimization.regression import RegressionRunner

    runner = RegressionRunner()
    res = runner.run_regression(Path(prev_run), Path(new_docs), out_dir=Path(out) if out else None)
    console.print(json.dumps(res["summary_counts"], indent=2))


@cli.command()
@click.option("--host", default="127.0.0.1", help="Bind host")
@click.option("--port", default=8501, type=int, help="Bind port")
def ui(host: str, port: int):
    """Launch the Foundry Workbench web application."""
    import uvicorn
    console.print(f"[bold blue]Launching ForgeAI Foundry Workbench at http://{host}:{port}[/bold blue]")
    uvicorn.run("forgeai.web.server:app", host=host, port=port, log_level="info")


if __name__ == "__main__":
    cli()
