# SQLings implementation plan

## Recommendation and scope

Build an offline, terminal-based SQL learning tool in Python, managed with uv.
Learners edit ordinary `.sql` files in their preferred editor and get immediate,
specific feedback. Support two equally important exercise modes from the first
release:

- **Fix:** repair supplied SQL, including queries that execute but give wrong results.
- **Write:** implement a query from a task description, schema, and result contract.

Use DuckDB as the initial engine and teach its dialect explicitly. Keep most early
lessons portable, label dialect-specific syntax, and defer PostgreSQL and SQLite
backends. A single supported engine makes installation, fixtures, and grading much
easier to reason about. Python is a good choice for this runner and its authoring
tools; database execution remains in the SQL engine.

The first release focuses on SELECT queries, including CTEs and window functions.
DDL, mutations, transactions, performance exercises, and dataframe lessons follow
later because they require different grading contracts.

## What the local Rustlings repository does

Inspected source: `../../rust/rustlings` relative to this document's directory
(absolute path `/home/patryk/dev/rust/rustlings`). Its Cargo workspace declares
version **6.5.0**. This checkout has learner edits; observations describe the local
source rather than claiming its exercise files are pristine upstream templates.
There was no usable Git HEAD for identifying an upstream revision.

| Mechanism | Evidence in Rustlings | SQLings adaptation |
| --- | --- | --- |
| Ordered exercise manifest | `rustlings-macros/info.toml`, `src/info_file.rs`: names, directories, hints, test flags, format version | Versioned TOML catalog with mode, dataset cases, output contract, and hints |
| Installable exercise bundle | `src/embedded.rs`, `src/init.rs`: embedded starter files, READMEs, inputs, and solutions | Package curriculum resources; copy editable starters into a learner workspace |
| Default interactive loop | `src/main.rs`, `src/watch/state.rs`: run current exercise, show progress and hints, wait for explicit next | Watch SQL files; retain a passing result on screen until the learner moves on |
| Verification pipeline | `src/exercise.rs`: build, optional tests, Clippy, run binary | Parse and validate submission, execute against isolated cases, compare results |
| Save detection | `src/watch/notify_event.rs`: debounced events (200 ms), filename-to-exercise mapping | Debounced path-based watching, including editors that save by replacing files |
| Resumable progress | `src/app_state.rs`: current exercise and done names in `.rustlings-state.txt` | Versioned local state with input fingerprints to detect stale passes |
| One-shot commands | `src/cli.rs`, `src/run.rs`: init, run, check-all, reset, hint | Scriptable commands plus SQL-specific schema and data inspection |
| Navigation and comparison | `src/list/`, `src/watch/state.rs`: list, reset, hints, solution link after success | Filterable list, progressive hints, explicit solution command |
| Content quality checks | `src/dev/check.rs`: validate manifest, reject accidentally solved starters, check solutions | Catalog validation, reference checks, known-wrong query checks |
| Integration tests | `tests/integration_tests.rs` | Verify real CLI behavior, failures, initialization, and state updates |

Rustlings is not limited to repairing broken code. For example,
`exercises/11_hashmaps/hashmaps3.rs` leaves the score-table implementation to the
learner and supplies tests. SQLings should make this distinction explicit in its
metadata and curriculum instead of relying on the shape of the starter file.

SQL cannot use execution success as its correctness criterion. A valid query can
silently omit unmatched rows, multiply rows through a join, or mishandle NULLs.
Result verification is the core new component, not a direct compiler replacement.

## Learner experience

Proposed source-checkout workflow after implementation:

```bash
uv sync
uv run sqlings init ./practice
cd practice
uv run --project .. sqlings
```

The runner discovers the learner workspace from the current directory and its
parents, independently of the Python project path. For a distributed release,
`uv tool install <published-package>` would provide the same `sqlings` executable;
check package-name availability before publishing.

On startup, show the current task, mode, editable path, relevant tables, and
progress. Run immediately and rerun on save. On success, show the result and offer
next; let the learner experiment before advancing. Keep editor launching optional.
Outside a terminal, require/use one-shot commands rather than entering an
interactive prompt.

Proposed command surface:

| Command | Behavior |
| --- | --- |
| `sqlings` / `sqlings watch` | Resume current exercise and watch saves |
| `sqlings run [id]` | Grade current or named exercise; persist status |
| `sqlings next` | Advance after a current, verified pass |
| `sqlings list [--topic ...] [--mode fix\|write]` | Show paths and completion state |
| `sqlings hint [id] [--level N]` | Reveal progressively stronger guidance |
| `sqlings schema [id]` | Show tables, column types, keys, and relationships |
| `sqlings data [id] [--table NAME]` | Preview a bounded amount of public fixture data |
| `sqlings check-all` | Regrade every exercise, including completed exercises |
| `sqlings reset <id>` | Back up edits, restore packaged starter, invalidate pass |
| `sqlings solution [id]` | Explicitly reveal a reference solution; record reveal |
| `sqlings dev check` | Validate curriculum, starters, solutions, and negative cases |

Use exit code 0 for successful checks, 1 for an incorrect/incomplete submission,
and 2 for usage, configuration, or runner failures. Add structured JSON output to
one-shot grading commands for CI and future editor integrations.

## Stack and boundaries

- **Python 3.12+ and uv:** `pyproject.toml`, committed `uv.lock`, console entry point,
  `src/` layout, dependency groups, and locked CI installation.
- **DuckDB:** embedded database with fresh in-memory connections; no server or Docker
  required for the initial curriculum.
- **Typer and Rich:** command parsing and readable tables/errors. Start with a simple
  terminal loop; a full-screen TUI is unnecessary for the first release.
- **watchfiles:** save detection and debounce, with a manual-run fallback.
- **Standard library:** `tomllib`, dataclasses, JSON, decimal/datetime handling,
  subprocesses, hashing, and atomic state replacement.
- **pytest and Ruff:** regression tests, formatting, and linting. Add a type checker
  when the core data contracts stabilize.

Do not require pandas, Polars, SQLAlchemy, or an ORM for query execution or grading.
Native rows and DuckDB type metadata preserve SQL semantics without dataframe
conversion rules. Later optional pandas/Polars tracks can teach equivalent data
transformations and CSV/Parquet workflows. Those tracks execute Python and need a
separate submission contract; they should not complicate the SQL MVP.

## Package and workspace layout

```text
pyproject.toml
uv.lock
src/sqlings/
  cli.py                 # Commands and exit codes
  catalog.py             # Manifest models, loading, validation
  workspace.py           # Init, discovery, reset, packaged resources
  runner.py              # Coordinate grading and worker lifecycle
  worker.py              # Execute one bounded grading job
  engine.py              # DuckDB connections and statement policy
  comparison.py          # Typed rows and contract-aware differences
  feedback.py            # Human and JSON rendering
  progress.py            # State versioning and fingerprints
  watch.py               # Save events and interactive navigation
  curriculum/
    catalog.toml
    topics/01_select/README.md
    starters/01_select/select_columns.sql
    datasets/shop/schema.sql
    datasets/shop/basic.sql
    datasets/shop/edge_cases.sql
    solutions/01_select/select_columns.sql
    checks/                # Wrong queries and small independent expectations
tests/
  unit/
  integration/
docs/
  implementation-plan.md
  authoring.md

# Created by `sqlings init`, outside the installed package:
practice/
  sqlings.toml             # Workspace and curriculum version
  exercises/01_select/select_columns.sql
  .sqlings/state.json
  .sqlings/backups/
```

Package data must be included in both wheels and source distributions. Use
`importlib.resources` so execution does not depend on running inside this repo.
Starter resources are authoritative for reset; edited learner files are separate.

## Exercise contract and examples

Use one catalog as the source of curriculum order. Require unique stable IDs,
valid paths contained within the curriculum, supported format versions, known
datasets, nonempty prompts/hints, and explicit comparison rules.

Illustrative catalog entry; exact model names can be finalized during phase 1:

```toml
format_version = 1

[[exercises]]
id = "select_columns"
topic = "01_select"
mode = "write"
starter = "starters/01_select/select_columns.sql"
solution = "solutions/01_select/select_columns.sql"
dataset = "shop"
cases = ["basic", "edge_cases"]
prompt = "Return every customer's id and name, in that column order."
hints = ["Choose columns explicitly.", "Read from the customers table."]

[exercises.result]
columns = ["id", "name"]
ordering = "unordered"
types = "compatible"
float_absolute_tolerance = 0.0
float_relative_tolerance = 0.0
```

A **write** starter contains only task comments, schema context, and `-- TODO:`.
A comments-only file is reported as incomplete, rather than as an engine crash.
A **fix** starter contains an actual defective query, for example:

```sql
-- Return customers without orders, including customers with no match.
-- TODO: Fix the NULL comparison.
SELECT c.id, c.name
FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.id
WHERE o.id = NULL;
```

Both modes use the same grader; mode describes the learning task, not a different
standard of correctness. Broken syntax is appropriate early, but logical repair
exercises should be common. Never compare a learner's SQL text with the reference.
Alternative correct formulations must pass.

## Grading design

1. Load and validate the catalog and read a stable snapshot of the learner file.
2. Recognize an empty/comments-only submission using engine tokenization or parsing.
3. Use DuckDB's statement extraction API, verified against the locked release, to
   require exactly one query statement, including WITH queries. Reject mutations,
   session commands, file operations, extension commands, and multiple statements.
   Do not split SQL on semicolons or classify it using its first word.
4. For each dataset case, create independent fresh databases for the learner and
   reference. Apply trusted schema and fixture scripts before applying submission
   restrictions. Never carry database changes across attempts or cases.
5. Execute the reference and learner query with resource bounds, collect names,
   types, and bounded rows, and compare under the exercise contract.
6. Require every case to pass. Publish a structured result and update progress only
   if the learner file still matches the graded snapshot.

Comparison rules must be explicit and tested:

- Columns: check count and positional order; require documented aliases where the
  task names them. Do not silently sort or rename columns.
- Rows: unordered **multiset** comparison by default, preserving duplicate counts.
  A set comparison would incorrectly accept queries with missing duplicates.
- Ordering lessons: compare sequences. Prompts must specify total ordering and tie
  breakers, including NULL placement where relevant; incidental engine order does
  not establish query correctness.
- NULL: represent it distinctly; NULL equals NULL for result comparison purposes.
- Types: define compatible numeric families explicitly; reject string/number
  coercions. Keep Decimal exact, distinguish booleans from integers, and define
  date, timestamp, and timezone normalization. Require strict types only when taught.
- Floating point: exact by default; opt into documented absolute/relative tolerance
  for floating calculations. Tolerant unordered comparison needs duplicate-aware
  matching, not rounded hash keys. Define NaN/infinity handling explicitly.
- Reject or explicitly support nested values; the initial curriculum uses scalar
  results. Never truncate a large result and then declare it correct.

Execute workers in separate processes with a wall-clock timeout, bounded output,
configured memory/threads, and cleanup on cancellation. Disable external access,
extension autoload/install, and Python replacement scans for learner execution;
verify the effective settings against the selected DuckDB release. A SELECT can
still call a file-reading function, so statement classification alone is insufficient.
Workers provide cancellation and resilience, not a secure sandbox for hostile code.
Hosted multi-user execution is outside the initial scope.

Use multiple deterministic cases per task: public examples plus local validation
cases for NULLs, duplicates, ties, empty inputs, and unmatched relationships as
relevant. Validation cases are inspectable package resources, not secret tests.
Avoid nondeterministic functions and implicit current dates. A reference query can
also be wrong: independently assert small expected results and reject curated wrong
queries, such as COUNT(*) versus COUNT(column) or an incorrect join type.

Feedback should distinguish incomplete SQL, syntax/binding error, disallowed
statement, timeout/resource limit, incorrect result, and internal/reference error.
For mismatches show case, expected/actual columns and row counts, plus a bounded
sample of missing/extra rows. For order failures show the first differing position.
Never expose a reference SQL solution automatically on failure.

## Progress and watch behavior

Persist state by stable ID with curriculum version, selected exercise, last outcome,
solution reveal, and fingerprints for the graded SQL and verification inputs.
Changed SQL, reference, fixtures, contract, engine, or grading version makes a pass
stale until rechecked. Write state through a temporary file and atomic replacement;
handle corrupt state with a clear recovery message and preserve learner files.
Detect concurrent sessions so state cannot be silently overwritten.

Watch resolved exercise paths, handle rename-based saves, and debounce bursts.
Queue the newest edit if a run is in progress; never record a stale result as a
pass for newer content. Keep execution outside the UI process. Ctrl-C terminates
the worker and restores the terminal. Reset creates a timestamped backup before
restoring a starter. Initialization must refuse to overwrite existing exercises.

## Curriculum proposal

Start with a small shop dataset reused across topics, plus a second dataset for
transfer exercises. Each topic README explains concepts, dialect, and schema.

| Stage | Topics | Exercise approach |
| --- | --- | --- |
| Pilot: 6 exercises | Projection, filtering, NULL, sorting | Three fix and three write exercises, including one logical bug |
| MVP: 24 total | SELECT/aliases; WHERE/boolean logic/NULL; ORDER BY/LIMIT/DISTINCT; aggregates/GROUP BY/HAVING; INNER/LEFT JOIN | Approximately half fix and half write; finish with a query written from a business requirement |
| Expansion | CASE/COALESCE; subqueries/EXISTS; CTEs; UNION/INTERSECT/EXCEPT; windows; dates/strings | Repair/write pairs followed by independent challenges |
| Later tracks | DDL/DML, constraints, transactions, PostgreSQL, pandas/Polars | Separate contracts and engine-specific capabilities |

Increase difficulty through requirements and data shape, not obscure syntax.
Include join multiplicity, filtering after LEFT JOIN, COUNT and NULL, top-N ties,
and duplicate preservation as deliberate learning objectives. Do not require a
particular construct solely because it appears in the reference solution; add an
explicit, parser-based teaching constraint only if the task truly needs one.

## Implementation phases and acceptance criteria

### 1. Vertical slice: prove grading first

Create the uv package, console entry point, catalog models, packaged resources,
workspace initialization, DuckDB worker, basic result comparator, and `run`.
Ship one fix and one write exercise with at least two fixture cases each.

Acceptance: a fresh workspace runs both tasks; incorrect starters fail; reference
and alternative correct SQL pass; a syntactically valid wrong query fails;
initialization preserves existing edits; no database survives between attempts.

### 2. Reliable checker and six-exercise pilot

Complete statement policy, process cancellation, resource limits, typed comparison,
edge cases, diagnostic output, and JSON results. Add catalog author checks and
independent expected results. Select and lock dependencies after verifying needed
DuckDB APIs and settings.

Acceptance: regressions cover duplicate counts, NULL, ordered ties, numeric types,
tolerances, multiple statements, external reads, timeouts, and worker cleanup.
Every reference passes every case; every starter and known-wrong query fails for
the intended reason, not because of broken fixture setup.

### 3. Rustlings-style learning loop

Add progress persistence/invalidation, watch mode, next/list/hint/schema/data,
check-all, solution reveal, and backed-up reset. Add optional editor integration
only after the basic loop is usable.

Acceptance: saves rerun reliably, restart resumes progress, failed edits invalidate
passes, replacement saves work, edits during execution are regraded, and Ctrl-C
leaves the terminal usable. One-shot commands work without a TTY.

### 4. Complete and review the 24-exercise MVP

Write topic introductions, balanced fix/write tasks, progressive hints, reference
solutions, adversarial fixtures, and business-requirement challenges. Document
DuckDB differences and the exercise authoring contract.

Acceptance: `dev check` validates the entire curriculum and reports actionable
errors; all 24 tasks have explicit outcomes and checked solutions; a learner can
complete the sequence using prompts, schema previews, and hints.

### 5. Distribution and CI

Build wheel and source distribution, test installation into a clean environment,
and verify all curriculum resources are included. Run Ruff, regression tests,
curriculum checks, and packaging smoke tests with locked dependencies. Test Linux,
macOS, and Windows before claiming cross-platform support. Document installation,
offline operation after dependency installation, authoring, and supported dialect.

Acceptance: an installed CLI initializes and grades exercises outside the source
checkout; CI is reproducible; README instructions work from a clean environment.

## Deferred decisions and risks

- Keep a narrow execution interface but avoid a general plugin/backend framework
  until a second engine has concrete requirements.
- PostgreSQL needs server lifecycle and separate dialect/transaction semantics;
  SQLite is simple to embed but has different typing and SQL behavior. Neither is
  a transparent replacement for the initial DuckDB curriculum.
- DML grading should compare resulting database state on independent fixtures;
  DDL should inspect schemas/constraints. Do not force them through SELECT grading.
- Multiple fixture cases reduce hardcoding and accidental passes; they cannot prove
  equivalence for all possible databases. This is a learning tool, not a SQL prover.
- Start without accounts, cloud sync, telemetry, browser UI, adaptive AI hints, or
  performance benchmarks. These are separate product decisions.
- Reimplement the learning workflow independently. If Rustlings code or text is
  copied later, preserve its MIT copyright and license requirements.

## External references

- [uv project workflow](https://docs.astral.sh/uv/guides/projects/)
- [uv lock and sync behavior](https://docs.astral.sh/uv/concepts/projects/sync/)
- [DuckDB Python API](https://duckdb.org/docs/stable/clients/python/overview)
- [DuckDB security guidance](https://duckdb.org/docs/stable/operations_manual/securing_duckdb/overview)
- [DuckDB order preservation](https://duckdb.org/docs/current/sql/dialect/order_preservation)

Phase 1 is implemented: uv package and lockfile, packaged two-exercise curriculum,
workspace initialization/discovery, disposable DuckDB workers, and one-shot grading.
Both exercises use two fixture cases and exact scalar types with unordered multiset
comparison. Basic statement restrictions, external-access settings, memory/row
bounds, and a worker timeout are included so the first slice is usable.

The next step is phase 2: strengthen comparison contracts, cancellation/resource
diagnostics, curriculum author checks, structured CLI output, and a six-exercise
pilot. Interactive watch mode and persistent progress remain phase 3 work.
