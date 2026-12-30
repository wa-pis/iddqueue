# Compatibility and support

IDDQueue is pre-1.0. This checkout keeps all six original CI combinations and
adds three compatibility boundaries, for nine mandatory full release gates:

| Python | PostgreSQL 14 | PostgreSQL 18 | PostgreSQL 19 |
| --- | --- | --- | --- |
| 3.10 | Yes | Yes | Yes |
| 3.13 | Yes | Yes | — |
| 3.14 | Yes | Yes | — |
| 3.15 | Yes | — | Yes |

Only cells marked Yes are covered. Python 3.11/3.12, other PostgreSQL
releases, free-threaded Python and other platforms are outside this Linux CI
matrix. Broad dependency ranges are installation constraints, not evidence of
compatibility with every version. CI checks the actual interpreter/server
versions before the same tests, docs, build, license and installed-wheel gate.
Published-release evidence remains separate from this checkout's matrix.
Current checkout: Python >=3.10,<4; Dramatiq >=2.2.1,<3; Psycopg >=3.3.11,<4;
psycopg-pool >=3.3.3,<4; Tenacity >=9,<10. Use synchronous Psycopg 3 pools.
Base installs require libpq; binary and monitoring are optional extras.
For SQLAlchemy use 2.0.59+ on the 2.0 branch or 2.1.10+ on the 2.1 branch.
The FastAPI example requires Python 3.11+. Python 3.10 and PostgreSQL 14
remain in compatibility tests. Choose upstream-supported versions for deployment.
The docs group requires PyYAML 6.0.5+ for Python 3.15 wheels and its parser fix;
PyYAML is not a broker runtime dependency. No API or schema migration is needed
for this compatibility expansion.

Documented supported surfaces: PostgresBroker, PostgresBackend,
PostgresRateLimiterBackend, ResultCancelled, schema SQL generators exported
by iddqueue; transactional enqueue, result storage, namespaces and standard
Dramatiq middleware/composition. The newer deduplication/batch, queue controls,
cancellation, attempt history and fixed interval scheduler APIs are experimental
pre-1.0 extensions. They are tested, but may change with documented migration.
Private helpers, query templates and direct table mutation are implementation
details. See [API](docs/api.md) and [limitations](docs/user-guide.md).

Documented CLI commands and JSON fields are integration surfaces. Use global
storage flags before commands. UUID pagination is not chronological ordering;
missing objects return documented missing states/nonzero exit codes. Consumers
should tolerate additional JSON fields; removed/renamed fields, changed types
or semantics require release notes and migration guidance. Help text/log wording
is not a machine-readable contract. Raw SQL layouts are managed by init/upgrade;
custom queries must be reviewed against the installed schema version.

No blanket 1.x semantic-versioning guarantee is made. Breaking changes to
Python requirements, supported API/CLI/JSON or storage must be explicit in
[CHANGELOG](CHANGELOG.md), with migration steps and updated tests/docs. Stop
participants for SQL or namespace migrations, back up data and upgrade every
producer/worker/result reader/scheduler together. Code rollback does not undo
DDL; use a compatible backup or a planned reverse migration.

The prepared, unpublished [0.14.0 release](docs/release-0.14.0.md) documents
the Results transition from 0.13.0: exception `.message` and `args[0]` contain a UUID string,
and blocking reads with `timeout <= 0` immediately raise `ResultTimeout`.
For snapshot reads use `block=False`. This transition requires no DDL change.

Delivery remains at least once. Deduplication is publication suppression;
cancellation of started actors is cooperative; history is diagnostic;
scheduler coalesces missed fixed intervals. These limits are part of the API.

Report reproducible issues via [GitHub](https://github.com/wa-pis/iddqueue/issues)
(public repository), including versions, namespace/configuration,
expected/actual behavior and sanitized reproduction. Maintainer support has no
response-time SLA. Upstream integrations need separate compatibility validation.
