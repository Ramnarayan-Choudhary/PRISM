"""PRISM CLI.

    python -m prism.cli run --topic "low-resource scientific code gen" --rollouts 4 --depth 3
    python -m prism.cli serve --port 8000
    python -m prism.cli list
    python -m prism.cli pack <quest_id>
"""

from __future__ import annotations

from pathlib import Path

import typer
from dotenv import load_dotenv

from prism.mcts.tree import MCTSConfig
from prism.pipeline.runner import run_quest
from prism.utils.io import load_quest, quest_dir

load_dotenv()
app = typer.Typer(add_completion=False, no_args_is_help=True, help="PRISM command line.")


@app.command()
def run(
    topic: str = typer.Option(..., "--topic", "-t", help="Seed research topic."),
    rollouts: int = typer.Option(4, "--rollouts", "-r"),
    depth: int = typer.Option(3, "--depth", "-d"),
    c_uct: float = typer.Option(1.414, "--c-uct"),
    quest_id: str | None = typer.Option(None, "--quest-id", help="Override auto quest id."),
) -> None:
    """Run one PRISM quest end-to-end (synchronous)."""
    cfg = MCTSConfig(n_rollouts=rollouts, max_depth=depth, c_uct=c_uct)
    quest = run_quest(topic, cfg=cfg, quest_id=quest_id)
    typer.echo(f"\nQuest {quest.quest_id} -> {quest.status.value}")
    if quest.root:
        best = quest.root.best_leaf()
        typer.echo(f"Best node: {best.prsm_id} (15-D mean {round(best.state.mean_15d(), 2)})")
    pack = quest_dir(quest.quest_id) / "discovery_pack.md"
    if pack.exists():
        typer.echo(f"Discovery Pack: {pack}")


@app.command("list")
def list_quests() -> None:
    from prism.utils.io import results_root

    root = results_root()
    any_found = False
    for child in sorted(root.iterdir()):
        if not child.is_dir():
            continue
        data = load_quest(child.name)
        if data:
            any_found = True
            typer.echo(f"{data['quest_id']:40s}  {data['status']:8s}  {data['topic'][:60]}")
    if not any_found:
        typer.echo("(no quests in results/)")


@app.command()
def pack(quest_id: str) -> None:
    """Print the Discovery Pack for a completed quest."""
    path: Path = quest_dir(quest_id) / "discovery_pack.md"
    if not path.exists():
        typer.echo(f"no pack at {path}")
        raise typer.Exit(1)
    typer.echo(path.read_text(encoding="utf-8"))


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1"),
    port: int = typer.Option(8000),
    reload: bool = typer.Option(False, "--reload"),
) -> None:
    """Launch the FastAPI backend."""
    import uvicorn

    uvicorn.run("prism.server:app", host=host, port=port, reload=reload)


if __name__ == "__main__":
    app()
