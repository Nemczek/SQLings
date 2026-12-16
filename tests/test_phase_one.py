"""Acceptance tests for the first implementation phase."""

import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest
from typer.testing import CliRunner

from sqlings.catalog import load_catalog
from sqlings.cli import app
from sqlings.comparison import difference
from sqlings.engine import QueryResult, SubmissionError, execute
from sqlings.runner import run
from sqlings.workspace import find_workspace, initialize


@pytest.mark.parametrize("exercise", load_catalog(), ids=lambda item: item.id)
def test_starters_fail_and_references_pass(exercise):
    assert run(exercise.id, exercise.starter())["status"] == "fail"
    assert run(exercise.id, exercise.solution())["status"] == "pass"


@pytest.mark.parametrize(
    ("exercise_id", "query"),
    [
        (
            "select_columns",
            "WITH people AS (SELECT * FROM customers) "
            "SELECT id, name FROM people ORDER BY id DESC;",
        ),
        (
            "filter_customers",
            "SELECT id, name FROM customers WHERE country IN ('PL') ORDER BY id DESC;",
        ),
    ],
)
def test_alternative_correct_queries(exercise_id, query):
    assert run(exercise_id, query)["status"] == "pass"


def test_multiple_cases_reject_hardcoded_public_answer():
    result = run(
        "select_columns",
        "SELECT * FROM (VALUES (1, 'Anna'), (2, 'Ben'), (3, 'Celina')) AS t(id, name)",
    )
    assert result["status"] == "fail"
    assert "edge_cases" in result["message"]


def test_reference_results_have_independent_expectations():
    exercises = {item.id: item for item in load_catalog()}
    expected = {
        "select_columns": {
            "basic": [(1, "Anna"), (2, "Ben"), (3, "Celina")],
            "edge_cases": [
                (10, "Alex"),
                (11, "Alex"),
                (12, "Sam"),
                (13, "Jo"),
                (14, "Pat"),
            ],
        },
        "filter_customers": {
            "basic": [(1, "Anna"), (3, "Celina")],
            "edge_cases": [(10, "Alex"), (11, "Alex")],
        },
    }
    for exercise_id, cases in expected.items():
        exercise = exercises[exercise_id]
        for case, rows in cases.items():
            actual = execute(exercise.setup(case), exercise.solution())
            assert actual.columns == exercise.columns
            assert Counter(actual.rows) == Counter(rows)


def test_comparison_preserves_duplicates_and_nulls():
    expected = QueryResult(("value",), ("VARCHAR",), [(None,), ("Alex",), ("Alex",)])
    reordered = QueryResult(
        expected.columns, expected.types, list(reversed(expected.rows))
    )
    assert difference(expected, reordered) is None
    missing_duplicate = QueryResult(
        expected.columns, expected.types, [(None,), ("Alex",)]
    )
    assert "Missing rows" in difference(expected, missing_duplicate)
    wrong_type = QueryResult(expected.columns, ("INTEGER",), [(1,)])
    assert "Expected types" in difference(expected, wrong_type)


@pytest.mark.parametrize("query", ["DELETE FROM customers", "SELECT 1; SELECT 2"])
def test_rejects_non_query_or_multiple_statements(query):
    assert run("select_columns", query)["status"] == "fail"


def test_rejects_external_reads(tmp_path):
    data = tmp_path / "data.csv"
    data.write_text("id,name\n1,Anna\n", encoding="utf-8")
    result = run("select_columns", f"SELECT * FROM read_csv('{data}')")
    assert result["status"] == "fail"
    assert "disabled" in result["message"].lower()


def test_attempts_and_cases_use_fresh_databases():
    exercise = load_catalog()[0]
    for _ in range(2):
        assert run(exercise.id, exercise.solution())["status"] == "pass"
    with pytest.raises(SubmissionError):
        execute(exercise.setup("basic"), "DROP TABLE customers")
    assert len(execute(exercise.setup("basic"), exercise.solution()).rows) == 3


def test_init_preserves_edits_and_discovers_parent(tmp_path):
    root = initialize(tmp_path / "practice", load_catalog())
    target = root / "exercises" / load_catalog()[0].path
    target.write_text("-- my work", encoding="utf-8")
    with pytest.raises(ValueError, match="empty"):
        initialize(root, load_catalog())
    assert target.read_text("utf-8") == "-- my work"
    assert find_workspace(target.parent) == root


def test_cli_workflow_and_exit_codes(tmp_path, monkeypatch):
    runner = CliRunner()
    root = tmp_path / "practice"
    assert runner.invoke(app, ["init", str(root)]).exit_code == 0
    monkeypatch.chdir(root)
    assert runner.invoke(app, ["run", "select_columns"]).exit_code == 1
    assert runner.invoke(app, ["run", "filter_customers"]).exit_code == 1
    assert runner.invoke(app, ["run", "unknown"]).exit_code == 2
    exercise = load_catalog()[0]
    (root / "exercises" / exercise.path).write_text(
        exercise.solution(), encoding="utf-8"
    )
    result = runner.invoke(app, ["run", exercise.id])
    assert result.exit_code == 0, result.output
    assert "Passed all 2 cases" in result.output


def test_installed_console_entry_point_from_workspace(tmp_path):
    root = initialize(tmp_path / "practice", load_catalog())
    command = Path(sys.executable).parent / "sqlings"
    result = subprocess.run(
        [str(command), "run", "filter_customers"],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 1
    assert "Missing rows" in result.stdout
