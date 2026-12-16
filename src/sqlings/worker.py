"""Private subprocess entry point; stdout carries one JSON response."""

import json
import sys

import duckdb

from sqlings.catalog import load_catalog
from sqlings.comparison import difference
from sqlings.engine import SubmissionError, execute


def grade(exercise_id: str, query: str) -> dict:
    exercise = next(item for item in load_catalog() if item.id == exercise_id)
    for case in exercise.cases:
        setup = exercise.setup(case)
        # A broken reference or fixture is a runner error, not a learner failure.
        expected = execute(setup, exercise.solution())
        if expected.columns != exercise.columns:
            raise ValueError(f"Reference columns violate the contract: {exercise.id}")
        try:
            actual = execute(setup, query)
        except (SubmissionError, duckdb.Error) as error:
            return {"status": "fail", "message": f"{case}: {error}"[:4000]}
        message = difference(expected, actual)
        if message:
            return {"status": "fail", "message": f"{case}: {message}"[:4000]}
    return {"status": "pass", "message": f"Passed all {len(exercise.cases)} cases."}


def main() -> None:
    try:
        request = json.load(sys.stdin)
        result = grade(request["exercise_id"], request["query"])
    except Exception as error:
        result = {"status": "error", "message": f"Grading failed: {error}"[:4000]}
    print(json.dumps(result))


if __name__ == "__main__":
    main()
