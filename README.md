# SQLings

Learn SQL by fixing broken queries and writing new ones. Python and uv manage the
CLI; DuckDB runs the SQL locally, without a database server.

## Phase 1: a working first slice

This phase provides workspace initialization and one-shot grading for two exercises:

- `select_columns` — write a query from scratch.
- `filter_customers` — fix a query that runs but returns the wrong customers.

Each query is checked against two datasets. Row order is ignored, duplicate counts
are preserved, and column names, column order, and SQL types must match exactly.
Edit the ordinary `.sql` files with any editor and run the checker manually.

### Try it

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run from
this repository with Python 3.12 or newer:

```bash
uv sync --locked
uv run sqlings init ./practice
cd practice
uv run --project .. sqlings run select_columns
# Edit exercises/01_select/select_columns.sql, then run the same command again.
uv run --project .. sqlings run filter_customers
```

An unsolved starter is expected to fail. The checker shows the failing dataset and
differences between expected and actual results. Initialization requires an empty
directory and refuses to overwrite existing work. You can run from a subdirectory
of your practice workspace too. There is no progress state yet, so name the exercise
explicitly each time.

Only a single SELECT query (including WITH) is accepted. Each attempt uses a new
worker and fresh in-memory databases, with external reads disabled, a 10-second
attempt timeout, a 256 MB DuckDB memory limit, and a 10,000-row result limit.
This is a local learning tool; the worker is not a security sandbox.

Exit codes: `0` passed, `1` incorrect/incomplete, `2` configuration or runner error.
Dependencies need an initial download; the exercises run offline afterward.

### Development

GitHub Actions runs lint, formatting checks, and all tests on pushes and pull
requests using Ubuntu and Python 3.14. You can also start the **Tests** workflow
manually from the repository's **Actions** tab.

```bash
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ruff format --check .
```

See the [implementation plan](docs/implementation-plan.md). Phase 2 strengthens the
grader and adds a six-exercise pilot. Watch mode, hints, saved progress, and the full
curriculum come in subsequent phases.
