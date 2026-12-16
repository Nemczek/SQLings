"""Load the bundled, versioned curriculum."""

import re
import tomllib
from dataclasses import dataclass
from importlib.resources import files
from pathlib import PurePosixPath


def resource_text(path: str) -> str:
    parts = PurePosixPath(path)
    if parts.is_absolute() or ".." in parts.parts or "\\" in path:
        raise ValueError(f"Invalid curriculum path: {path}")
    return files("sqlings").joinpath("curriculum", *parts.parts).read_text("utf-8")


@dataclass(frozen=True)
class Exercise:
    id: str
    topic: str
    mode: str
    prompt: str
    dataset: str
    cases: tuple[str, ...]
    columns: tuple[str, ...]

    @property
    def path(self) -> str:
        return f"{self.topic}/{self.id}.sql"

    def starter(self) -> str:
        return resource_text(f"starters/{self.path}")

    def solution(self) -> str:
        return resource_text(f"solutions/{self.path}")

    def setup(self, case: str) -> str:
        return resource_text(f"datasets/{self.dataset}/schema.sql") + resource_text(
            f"datasets/{self.dataset}/{case}.sql"
        )


def load_catalog() -> tuple[Exercise, ...]:
    data = tomllib.loads(resource_text("catalog.toml"))
    if data["format_version"] != 1:
        raise ValueError("Unsupported curriculum format version")
    exercises = []
    seen = set()
    for entry in data["exercises"]:
        exercise = Exercise(
            **{k: entry[k] for k in ("id", "topic", "mode", "prompt", "dataset")},
            cases=tuple(entry["cases"]),
            columns=tuple(entry["columns"]),
        )
        for name in (exercise.id, exercise.topic, exercise.dataset, *exercise.cases):
            if not re.fullmatch(r"[a-z0-9_]+", name):
                raise ValueError(f"Invalid catalog identifier: {name}")
        if exercise.id in seen or exercise.mode not in {"fix", "write"}:
            raise ValueError(f"Invalid or duplicate exercise: {exercise.id}")
        if not exercise.prompt.strip() or not exercise.cases or not exercise.columns:
            raise ValueError(f"Incomplete exercise: {exercise.id}")
        seen.add(exercise.id)
        exercise.starter()
        exercise.solution()
        for case in exercise.cases:
            exercise.setup(case)
        exercises.append(exercise)
    if not exercises:
        raise ValueError("The curriculum is empty")
    return tuple(exercises)
