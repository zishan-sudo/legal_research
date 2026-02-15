"""CLI entry point for the Legal Research Agent."""

import sys

import click
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.agent.orchestrator import AgentOrchestrator
from src.context.manager import ContextManager
from src.llm.client import OpenAIClient
from src.tools.registry import ToolRegistry
from src.utils.validators import validate_goal

console = Console()


def _build_orchestrator(model: str, max_replanning: int) -> AgentOrchestrator:
    """Build and return a configured AgentOrchestrator."""
    llm_client = OpenAIClient(model=model)
    context_manager = ContextManager()
    tool_registry = ToolRegistry()
    return AgentOrchestrator(
        llm_client=llm_client,
        context_manager=context_manager,
        tool_registry=tool_registry,
        max_replanning=max_replanning,
    )


@click.group()
def cli() -> None:
    """Legal Research Assistant - AI-powered deep research agent."""
    pass


@cli.command()
@click.argument("goal")
@click.option("--model", default="gpt-5.2", help="LLM model to use.")
@click.option("--max-replanning", default=2, help="Max replanning rounds.")
@click.option("--verbose", is_flag=True, help="Enable verbose output.")
def research(goal: str, model: str, max_replanning: int, verbose: bool) -> None:
    """Run a research session with the given GOAL."""
    try:
        validated_goal = validate_goal(goal)
    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        sys.exit(1)

    console.print(Panel(
        f"[bold blue]Research Goal:[/bold blue] {validated_goal}",
        title="⚖️ Legal Research Assistant",
    ))

    try:
        orchestrator = _build_orchestrator(model, max_replanning)
    except ValueError as e:
        console.print(f"[red]Initialization failed:[/red] {e}")
        sys.exit(1)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Researching...", total=None)

        try:
            result = orchestrator.research(validated_goal)
            progress.update(task, description="[green]Research completed!")
        except Exception as e:
            progress.update(task, description=f"[red]Failed: {e}")
            console.print(f"\n[red]Error:[/red] {e}")
            sys.exit(1)

    # Display results
    console.print()
    stats = result["session"]["stats"]
    console.print(Panel(
        f"Tasks: {stats['total_tasks']} | "
        f"Completed: {stats['completed_tasks']} | "
        f"Findings: {stats['total_findings']} | "
        f"Replanning: {stats['replanning_count']}",
        title="📊 Session Statistics",
    ))

    console.print()
    console.print(Markdown(result["final_report"]))

    console.print(f"\n[dim]Session ID: {result['session']['session_id']}[/dim]")
    console.print(f"[dim]LangFuse Session: {result['session']['langfuse_session_id']}[/dim]")


@cli.command()
@click.option("--model", default="gpt-5.2", help="LLM model to use.")
@click.option("--max-replanning", default=2, help="Max replanning rounds.")
def interactive(model: str, max_replanning: int) -> None:
    """Start an interactive research session."""
    console.print(Panel(
        "[bold]Interactive Legal Research Assistant[/bold]\n"
        "Type your research goal and press Enter.\n"
        "Type 'quit' or 'exit' to stop.",
        title="⚖️ Legal Research Assistant",
    ))

    while True:
        console.print()
        goal = console.input("[bold blue]Research Goal>[/bold blue] ").strip()

        if goal.lower() in ("quit", "exit", "q"):
            console.print("[dim]Goodbye![/dim]")
            break

        if not goal:
            continue

        try:
            validated_goal = validate_goal(goal)
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")
            continue

        try:
            orchestrator = _build_orchestrator(model, max_replanning)
            result = orchestrator.research(validated_goal)

            console.print()
            console.print(Markdown(result["final_report"]))

        except Exception as e:
            console.print(f"[red]Research failed:[/red] {e}")


if __name__ == "__main__":
    cli()
