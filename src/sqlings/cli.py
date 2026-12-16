"""The phase 1 CLI: initialize a workspace and grade a named exercise."""

from pathlib import Path

import typer

from sqlings.catalog import load_catalog
from sqlings.runner import run as grade
from sqlings.workspace import find_workspace, initialize

app = typer.Typer(no_args_is_help=True, pretty_exceptions_enable=False)


@app.command()
def init(destination: Path) -> None:
    """Copy the two starter exercises into an empty directory."""
    try:
        exercises = load_catalog()
        root = initialize(destination, exercises)
    except (OSError, ValueError, KeyError) as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(2) from error
    typer.echo(f"Created SQLings workspace: {root}")
    for exercise in exercises:
        typer.echo(f"  {exercise.id} [{exercise.mode}]: exercises/{exercise.path}")
    typer.echo("Edit an exercise, then run: sqlings run <id> from the workspace.")


@app.command()
def run(exercise_id: str) -> None:
    """Check a named exercise against both datasets."""
    try:
        exercises = load_catalog()
        exercise = next((item for item in exercises if item.id == exercise_id), None)
        if exercise is None:
            names = ", ".join(item.id for item in exercises)
            raise ValueError(f"Unknown exercise '{exercise_id}'. Choose: {names}")
        root = find_workspace(Path.cwd())
        path = root / "exercises" / exercise.path
        query = path.read_text("utf-8")
        typer.echo(f"{exercise.id} [{exercise.mode}] — {exercise.prompt}")
        typer.echo(f"File: {path}")
        result = grade(exercise.id, query)
    except (OSError, ValueError, KeyError) as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(2) from error
    typer.echo(f"{result['status'].upper()}: {result['message']}")
    raise typer.Exit({"pass": 0, "fail": 1, "error": 2}[result["status"]])


def main() -> None:
    app()
