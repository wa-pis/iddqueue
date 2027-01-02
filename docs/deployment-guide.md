# Deployment Guide

## Connections

Use a writable PostgreSQL primary. LISTEN/NOTIFY and session advisory locks require persistent sessions: PgBouncer transaction pooling is unsuitable; use session pooling if deployed. Notifications are wakeup hints and are not replicated. Keep broker pools separate from business transactions, and create pools after process creation rather than sharing open pools across fork.

Each consumer retains two connections (listener and claim/locks). Count normal and delayed consumers. Add concurrent ACK/result/producer operations and any scheduler/exporter connections. Sum all per-process pool limits and business connections when setting PostgreSQL max_connections. URL maxconn defaults to 16; measure actual workload and keep capacity headroom. Close broker-created pools on shutdown; callers close supplied pools.

When managing consumers directly, close each consumer before closing its broker
or the caller-owned pool. Consumer close releases its LISTEN session and message
locks, including after a lost listener, and returns both connection slots. It
does not ACK or requeue unfinished tasks: a new consumer can claim the abandoned
`consumed` rows. Closing a broker leaves a supplied pool open for its caller.

## Graceful restart and shutdown

Use the standard Dramatiq supervisor. On Unix, send **SIGTERM** (or Ctrl+C /
SIGINT) to stop, and **SIGHUP** to reload worker processes. Send signals to the
supervisor, not individual child processes. During shutdown workers stop taking
new work, wait for active actors within the configured budget, and requeue
remaining prefetched work. Broker-owned pools close during worker exit.

For example, run from the application directory with its database settings:

```sh
dramatiq myrecipe.worker --processes 2 --threads 4 --worker-shutdown-timeout 120000 &
worker_pid=$!
# Reload after code/settings available to the process have changed:
kill -HUP "$worker_pid"
# Later, stop and wait for the supervisor:
kill -TERM "$worker_pid"
wait "$worker_pid"
```

The shutdown timeout is in **milliseconds**; Dramatiq 2.2.1 defaults to
600000 (ten minutes). The example uses two minutes, not a universal recommended
limit. Choose a budget longer than your expected actor completion and cleanup.
A reload starts new process-local brokers and pools. Pending messages stay in
PostgreSQL, so stop/restart is also available if SIGHUP is unsupported.

For Docker keep the exec-form CMD used by the
[domain example](https://github.com/wa-pis/iddqueue/blob/main/examples/domains/Dockerfile)
so the supervisor receives signals. Allow the container more time than the
worker shutdown budget:

```sh
# Existing container named iddqueue-worker, configured with the 120000ms budget:
docker stop --time 150 iddqueue-worker
# Reload the running supervisor instead:
docker kill --signal=HUP iddqueue-worker
```

These are alternative actions: HUP requires a running container. In Compose set
`stop_grace_period: 150s` on the worker service. Keep the same principle for your
service manager: deliver SIGTERM and wait before forcing termination. To deploy
an immutable new image, gracefully stop/replace a replica and start its
replacement; SIGHUP alone does not install another image. Multiple replicas can
keep processing while one restarts. Database upgrades still require the
[coordinated procedure below](#upgrades).

A second termination signal or an expired container/service-manager grace period
can force interruption. Arbitrary blocking actor I/O is not guaranteed to finish
within the budget. After interruption a task may run again; make side effects
idempotent. Graceful shutdown does not mean flushing/deleting the queue. Callers
remain responsible for pools they supply, and for stopping their own producers,
exporters and schedulers. Native Prometheus multiprocess files need a replica
lifecycle policy after a hard kill; see [debugging](debugging.md).

A historical, one-off installed development-wheel acceptance check on PostgreSQL
14 verified eight tasks spanning SIGHUP and an active three-second task spanning
SIGTERM, with results preserved and no remaining application database sessions.
Its [archived evidence](https://github.com/wa-pis/iddqueue/blob/main/openspec/changes/archive/2026-10-07-document-graceful-worker-lifecycle/evidence.md)
records that run; it was not a regular regression test.

Regular
[native worker regressions](https://github.com/wa-pis/iddqueue/blob/main/tests/func/test_worker_lifecycle.py)
run as part of the functional suite. They use a committed actor-start marker
and an advisory-lock gate, released only after the
old worker has logged shutdown following TERM or HUP. They check
the active task's result and `done` state, supervisor exit 0, replacement worker
PID and preserved backlog after HUP, and release of the test worker's database
sessions and locks. SIGKILL is reserved for cleanup after a failed test.
These are bounded native CLI checks, not an exactly-once guarantee or validation
of every container or service manager's termination policy.

## Upgrades

Use the [backup and restore runbook](backup-restore.md) to rehearse recovery into
a new database and check ownership, TTL and optional storage before an upgrade.

Back up storage, stop producers, gracefully stop workers, result waiters and schedulers, then run the matching namespace upgrade:

    iddqueue --schemaname myapp --prefix jobs_ upgrade

Restart all participants together with matching schema/prefix and queue_control configuration. Version 0.13 uses Psycopg 3 pools and the iddqueue import/CLI names. Non-default areas and long queue names use bounded notification channels and namespace-aware locks; mixed old/new processes can miss wakeups or share locks incorrectly. Persisted UUIDs and queue rows remain in place. Do not drop storage to upgrade. The migration adds enum values/columns and tables: rolling back code alone does not reverse DDL; restore a compatible backup or plan an explicit migration after stopping participants. See [support policy](https://github.com/wa-pis/iddqueue/blob/main/SUPPORT.md).

## Operations

Global --dsn, --schemaname and --prefix flags precede commands. The CLI also reads libpq PG\* environment variables. Start with help and snapshots:

    iddqueue --help
    iddqueue stats --json
    iddqueue failed list --limit 50
    iddqueue failed show MESSAGE_ID
    iddqueue retry MESSAGE_ID
    iddqueue queue-status emails

Monitor ready/scheduled counts, oldest_ready_seconds, rejected/cancelled rows, DB connections, storage size and autovacuum. Install the monitoring extra and register PostgresQueueCollector in a separate exporter for SQL queue gauges; Dramatiq's built-in execution metrics are a separate surface. Large retained payloads increase aggregation cost; measure scrape frequency and retention.

Crash recovery is at least once. Session loss releases locks, restart scans queued/abandoned messages, and idle consumers occasionally scan storage. The idle recovery scan is probabilistic, not a five-minute SLA. Notifications may be stale or absent; claims read authoritative rows and enforce consumer queue. Make actor side effects idempotent and choose a service manager restart policy.

An idle consumer may recover a consumed row it previously skipped because
another session held its lock. After that session disappears, a later idle
recovery scan can claim the row without a new notification or consumer restart.

In **Unreleased main after 0.14.0**, restoring an enqueue listener first
resubscribes, then checks the durable queue before waiting for new hints.
Messages published during the gap do not need another notification or a random
scan to become available. If only the listener was lost, the separate live
processing session and its locks stay intact. This is not a fixed recovery
deadline during continued database outages. Published 0.14.0 does not include
this catch-up fix; consult the [changelog](https://github.com/wa-pis/iddqueue/blob/main/CHANGELOG.md)
before choosing a version.

## Retention and maintenance

The [backup and restore runbook](backup-restore.md) describes the data retained
by each storage surface and the limits of restoring an older snapshot.

`iddqueue purge --maxage '30 days'` removes old terminal queue rows, including Results and cancellation markers. Consumers occasionally purge with a 30-day policy when idle; there is no deterministic daily cleanup guarantee. Queue purge does not remove live dedup keys, schedules or attempt history. Schedule explicit maintenance for predictable retention:

    iddqueue history purge --maxage '30 days'
    iddqueue schedule list
    iddqueue schedule disable reports

Purge expired coordination rows through PostgresRateLimiterBackend.purge(). Delete deduplication rows only after expires_at \<= clock_timestamp(); they retain the original message payload. History retention uses start time and may remove old incomplete records. Disabled schedules remain stored. Configure autovacuum and monitor bloat; retain terminal rows long enough for Results readers.

`iddqueue recover --minage '1 min'` requeues old consumed tasks and wakes their queues.
It skips rows locked by another transaction and tasks held by a live consumer.
Recovery commits up to 100 tasks per batch. If interrupted, rerun it to pick up
remaining eligible tasks. A manual `retry` can be cancelled before the new attempt starts.

`iddqueue flush` deletes queued/consumed tasks, including active work's rows. Use it only when intentionally discarding tasks. Pausing stops new actor starts. Cancellation of running work requires actor cooperation. Schedule operations publish without importing actors, so workers must register every scheduled actor.
