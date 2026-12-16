"""Keep learner files separate from packaged starters."""

import tomllib
from pathlib import Path

from sqlings.catalog import Exercise

MARKER = "sqlings.toml"


def initialize(destination: Path, exercises: tuple[Exercise, ...]) -> Path:
    destination = destination.resolve()
    # Refuse nonempty directories so initialization never replaces learner work.
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.iterdir()):
        raise ValueError(f"Destination must be empty: {destination}")
    for exercise in exercises:
        target = destination / "exercises" / exercise.path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8") as file:
            file.write(exercise.starter())
    with (destination / MARKER).open("x", encoding="utf-8") as file:
        file.write('format_version = 1\ncurriculum = "core-v1"\n')
    return destination


def find_workspace(start: Path) -> Path:
    for directory in (start.resolve(), *start.resolve().parents):
        marker = directory / MARKER
        if marker.is_file():
            data = tomllib.loads(marker.read_text("utf-8"))
            if data.get("format_version") != 1 or data.get("curriculum") != "core-v1":
                raise ValueError(f"Unsupported workspace configuration: {marker}")
            return directory
    raise ValueError("No SQLings workspace found. Run: sqlings init ./practice")
