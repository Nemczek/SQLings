"""Execute a single read query in a fresh database."""

from dataclasses import dataclass
from typing import Any

import duckdb

MAX_ROWS = 10_000


class SubmissionError(Exception):
    """SQL is incomplete or outside the supported query contract."""


@dataclass
class QueryResult:
    columns: tuple[str, ...]
    types: tuple[str, ...]
    rows: list[tuple[Any, ...]]


def execute(setup: str, query: str) -> QueryResult:
    with duckdb.connect(
        ":memory:",
        config={
            "enable_external_access": "false",
            "autoload_known_extensions": "false",
            "autoinstall_known_extensions": "false",
            "python_enable_replacements": "false",
            "memory_limit": "256MB",
            "threads": "1",
        },
    ) as connection:
        statements = connection.extract_statements(query)
        if not statements:
            raise SubmissionError("Incomplete: write a SQL query in the exercise file.")
        if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
            raise SubmissionError(
                "Submit exactly one SELECT query (WITH is supported)."
            )
        connection.execute(setup)
        cursor = connection.execute(query)
        description = cursor.description
        rows = cursor.fetchmany(MAX_ROWS + 1)
        if len(rows) > MAX_ROWS:
            raise SubmissionError(f"Result exceeds the {MAX_ROWS:,}-row limit.")
        return QueryResult(
            tuple(column[0] for column in description),
            tuple(str(column[1]) for column in description),
            rows,
        )
