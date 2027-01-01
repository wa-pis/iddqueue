# Contributing

Use OpenSpec for proposed behavior: read [AGENTS](AGENTS.md),
[roadmap](openspec/roadmap.md) and relevant specs/change artifacts first.
Keep each change small; reuse existing SQL/helpers and synchronous Psycopg 3.
Preserve [LICENSE](LICENSE) and contributor attribution.
Agent skills in `.agents/` are optional local tooling and are not committed;
OpenSpec plans/specifications and `AGENTS.md` remain project sources.

Functional worker actors live in `tests/func/actors.py`. User-facing examples
are in `examples/` and `docs/quickstart.py`; optional local PostgreSQL starts with
`docker compose -f examples/postgres/compose.yml up -d postgres`.

Use uv 0.14.0 (the CI version). Install development tools with `uv sync --locked --extra binary --extra monitoring --group fastapi-example --group docs`.
Use Python 3.11+ to include the FastAPI example. Python 3.10 runs the broker
and adapter tests without the two FastAPI test modules. After dependency
changes, check `uv lock --check` and run the [dependency audit](docs/dependencies.md)
with network access. It covers the universal lock and the selected build tools.
Functional tests crash workers and terminate their PostgreSQL sessions. Both
`pytest tests/func` and `tests/perf.py` **truncate the queue**. Use a dedicated,
disposable instance. Set `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD` and `PGDATABASE`
for it. Verify the destination before preparing a fresh database. Both commands
require explicit `PGHOST`, `PGDATABASE`, `IDDQUEUE_TEST_DATABASE=dedicated` and
the `functest.witness` table created below. Keep this opt-in local to the test shell.

The [backup/restore smoke](docs/backup-restore.md#repository-smoke) also creates
two temporary databases on that instance. Its test role needs `CREATEDB`, and
local `pg_dump`/`pg_restore` on `PATH` must match the server major. It fails on
missing prerequisites rather than skipping coverage. Use these test credentials
only with the disposable instance.

The opt-in [startup scan benchmark](docs/performance.md) uses the same explicit
connection variables, dedicated-instance opt-in and witness. It creates its own
marked schema and requires schema creation privileges, Linux or macOS, Python's
`resource` module and `ps` on `PATH`. Run it separately from tests/release checks;
its measurements and timing thresholds are not CI requirements.

The separate [claim and ACK controls](docs/performance.md#claim-and-ack-controls)
require PostgreSQL 19 statistics privileges and can issue instance-wide
CHECKPOINT. Use a wholly disposable instance with no other clients.

```sh
uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs iddqueue init
uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs python tests/pypsql < tests/func/schema.sql
export IDDQUEUE_TEST_DATABASE=dedicated
uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs sh scripts/check_release.sh
```

Preparation is for fresh storage; do not rerun CREATE SCHEMA functest over an
existing schema. The release command includes Ruff, unit/functional tests,
strict docs/local links, OpenSpec, build/LICENSE and isolated wheel/quickstart.
It needs libpq, uv, OpenSpec 1.12.0 and package-index access for clean installs.
Individual checks and release evidence: [guide](docs/release.md).

For bugs, reproduce first, add a meaningful regression check, then implement.
For public behavior, update API/operations docs, migration guidance and
[CHANGELOG](CHANGELOG.md). Keep internal bookkeeping out of user release notes.
Update task boxes only after checks run; distinguish local results from GitHub CI.

A PR should explain the problem/result, list actual checks, note compatibility
or migration effects, and link its OpenSpec change. A bug report needs a minimal
sanitized reproduction, expected/actual behavior and versions; a feature request
needs a concrete use case and limits.
Commit completed features separately; verify every configured compatibility job
and Documentation before completion; dependency PRs also require Dependency audit.
See the exact matrix in [SUPPORT](SUPPORT.md). Dependabot proposes grouped updates;
maintainers review and merge them manually, with no auto-merge workflow.
Package upload and release tags require a separate explicit request.
