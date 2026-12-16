"""Phase 1 uses exact scalar types and unordered, duplicate-aware results."""

from collections import Counter

from sqlings.engine import QueryResult


def difference(expected: QueryResult, actual: QueryResult) -> str | None:
    if actual.columns != expected.columns:
        return f"Expected columns {expected.columns}; got {actual.columns}."
    if actual.types != expected.types:
        return f"Expected types {expected.types}; got {actual.types}."
    try:
        expected_rows = Counter(expected.rows)
        actual_rows = Counter(actual.rows)
    except TypeError:
        return "Only scalar result values are supported in this phase."
    if expected_rows == actual_rows:
        return None
    missing = list((expected_rows - actual_rows).items())[:3]
    extra = list((actual_rows - expected_rows).items())[:3]
    return (
        f"Expected {len(expected.rows)} rows; got {len(actual.rows)}. "
        f"Missing rows (row, count): {missing!r}. Extra rows: {extra!r}."
    )
