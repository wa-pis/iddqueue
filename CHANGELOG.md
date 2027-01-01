# Changelog

User-facing IDDQueue changes. [Historical upstream releases](docs/changelog.rst)
remain preserved with upstream credits. Unreleased entries are not publication.

## Unreleased

### Added

- Add opt-in A/A and fresh A/B claim/ACK controls, with separate WAL/I/O diagnostics and a fixed observed-noise criterion. Preserve all samples and distinguish measurement variability from a confirmed runtime regression. See the [protocol and results](docs/performance.md#claim-and-ack-aa-controls).

### Changed

- Scan pending consumer work as UUID-only hints and read the complete current message when claiming it. This reduces startup memory and first-claim latency on measured large queues without changing queue storage or returned messages. See the [reproducible A/B results and limitations](docs/performance.md), including slower subsequent claim/ACK rates in the largest case.

### Fixed

- Scan the durable queue after reconnecting an enqueue listener, so messages published during the disconnect can be claimed without another notification or a random recovery scan. Preserve the separate active processing session and its locks.

## 0.14.0 — stable release — 2026-12-30

See [release notes and upgrade guidance](docs/release-0.14.0.md).

### Fixed

- Skip active tasks during `recover`, restore abandoned tasks and wake their queues. Preserve cancellation requests when resetting a task for manual retry.
- Apply one Results deadline to blocking pool acquisition, reconnect backoff and notification waits; reconnects no longer restart the timeout budget.
- Use one result channel for equivalent UUID spellings and keep task arguments out of Results diagnostics.

### Changed

- Support Python 3.15 and PostgreSQL 19 in the nine documented compatibility combinations while retaining Python 3.10 and PostgreSQL 14.
- Refresh reviewed lock versions for retries (Tenacity 9.2.1), optional monitoring (Prometheus Client 0.27.0), examples and development tools.
- Require Python 3.11+ for the optional FastAPI example; the broker still supports Python 3.10.

### Security

- Require Psycopg 3.3.11+ and, when selected, SQLAlchemy 2.0.59+ or 2.1.10+ on their respective branches; use reviewed fixes in optional HTTP/example dependencies.
- Omit potentially sensitive exception details from the FastAPI example's publication log. Update docs-only PyYAML to 6.0.5+ for its parser security fix and Python 3.15 wheels.

### Migration

- **BREAKING:** `ResultMissing.message`, `ResultTimeout.message` and the first exception argument (`args[0]`) now contain the canonical UUID string instead of a Dramatiq message. Keep the original message at the call site. `ResultCancelled` also reports only the UUID.
- **BREAKING:** blocking `timeout <= 0` immediately raises `ResultTimeout`, including for stored results; use `block=False` for snapshot reads and a positive budget for blocking reads.
- No schema migration is required from 0.13.0. Review dependency pins and update participants consistently. Delivery remains at least once.

## 0.13.0 — stable release — 2026-10-07

- Promote the verified RC5 runtime to the first stable IDDQueue release; no runtime, dependency or database schema changes from RC5.
- Include Psycopg 3 broker/results, PostgreSQL coordination, domain actors/queues, sync/async transactional publication, deduplication and batches, task operations, scheduling and optional monitoring/SQLAlchemy integration.
- Publish complete release notes and stable installation/upgrade instructions; preserve the upstream PostgreSQL license and credits.
- Pre-1.0 extension APIs remain subject to the documented support policy; stable release does not change at-least-once delivery or require automatic schema migration.

## 0.13.0rc5 — release candidate — 2026-10-07

- Add explicit awaitable single/batch transactional publication using caller-owned Psycopg AsyncConnection, with delay, deduplication, savepoints and cancellation propagation.
- Preserve synchronous consumers/results/hooks and optional synchronous SQLAlchemy adapter; no database migration from RC4.
- Add runnable async business transaction/actor recipe to release checks and update installation/API guides.
- Complete static security diff review of all 20 changed paths after RC4; no new security findings. Dependency advisory feeds and deployed privileges are outside that review.

## 0.13.0rc4 — release candidate — 2026-10-07

- Discard malformed PostgreSQL notification hints without restarting consumers or releasing active locks; use a consistent UUID identity for claim/ACK.
- Acquire each claim advisory lock once regardless of PostgreSQL scan plan, preventing reentrant lock leaks after ACK/NACK.
- Bind the local PostgreSQL example to loopback.
- Fix Grafana dotted/multiple domain interpolation, use deterministic retry/delay/crash tests and document fresh Prometheus directories after hard restarts.
- Add external schema management, custom recipe and graceful worker restart/shutdown guides with installed acceptance evidence.

- Add optional debugging metrics guide, storage exporter example and Grafana dashboard using native metrics.

- Add optional synchronous SQLAlchemy Connection/Session transactional enqueue adapter on Psycopg 3.

- Add domain queue snapshots and optional Prometheus domain gauges, combining main/delayed queues.

## 0.13.0rc3 — release candidate — 2026-10-07

- Add Domain actors with domain-derived queues, qualified actor names and explicit late broker registration; framework-independent worker/container example.

## 0.13.0rc2 — release candidate — 2026-10-06

- Publish searchable documentation with step-by-step manual and CLI guides.
- Refresh migration/API/upstream comparison documentation.
- Move test actors and PostgreSQL Compose out of the repository root; remove agent skills from Git.
- Remove unused Dramatiq watch extra and redundant argparse defaults.

- Remove obsolete Poetry test runner, unused upstream logo files and stale tooling configs; use the uv release gate.
- Optional development Compose starts fresh PostgreSQL; initialize complete storage with `iddqueue init` and prepare functional-test schema explicitly.

## 0.13.0rc1 — release candidate — published 2026-10-05

- Send only message IDs in enqueue/ACK/NACK notifications to prevent task-payload disclosure to other database roles. Update all publishers/workers; no DDL change.

### Added

- Runnable FastAPI lifespan/async publication example with a separate worker and PostgreSQL acceptance tests.

- PostgreSQL transactional enqueue and atomic batches (up to 1000 messages).
- PostgreSQL rate limiters, barriers and group completion callbacks.
- Publication deduplication with queue-scoped keys and millisecond TTLs.
- Opt-in pause/resume, cancellation before start and cooperative requests.
- Failed-task inspection/retry CLI, SQL queue statistics and optional Prometheus.
- Opt-in attempt history and retention CLI; fixed interval PostgreSQL scheduler.
- Storage isolation through schema/prefix, including Results and notifications.

### Changed

- Distribution, imports and CLI are named `iddqueue`.
- Synchronous Psycopg 3 pools and Dramatiq 2.2.1+; pools open lazily.

### Fixed

- Consumers use authoritative stored payloads, enforce queue ownership and skip
  stale/deleted notification hints; ACK/NACK locks drain with continuous backlog.

### Deprecated

None.

### Removed

Psycopg 2 pool support.

### Migration

- Update imports/CLI and `iddqueue_queue_` metric names; close owned pools on shutdown.
- Stop participants, back up storage and run `iddqueue upgrade` for optional
  tables/cancellation columns; raw schema.sql alone is incomplete.
- Restart all participants together for non-default namespace/long-channel changes.
- Enable queue_control on every worker using pause/cancellation; enable history
  explicitly. Delivery remains at least once; actors must be idempotent.

Keep entries under Added/Changed/Fixed/Deprecated/Removed/Migration, describing
user behavior and required actions. Add Security only for actual security fixes.
Do not list CI/OpenSpec bookkeeping as user changes. When releasing, move agreed
entries to a version/date section; the release itself requires separate authorization.
