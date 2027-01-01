# Backup and restore

Rehearse a logical database restore before relying on it. This guide preserves
current IDDQueue storage; it does not migrate it or provide a complete cluster
recovery/PITR procedure. Keep the matching package environment, actor modules,
encoder, schema/prefix, feature settings and PostgreSQL configuration.

## Choose the snapshot

Back up the whole database when business data and transactional task publishing
share it. A single `pg_dump` takes a consistent database snapshot; filtering by
schema or table can omit dependencies and related business rows. The current
storage contains a state enum and six tables: queue (including Results and
cancellation), coordination, deduplication, queue_control, attempts and schedules.
Names use the configured schema and prefix.
See [PostgreSQL pg_dump](https://www.postgresql.org/docs/19/app-pgdump.html).

For a coordinated recovery point, stop producers and schedulers, then
[gracefully stop workers and result waiters](deployment-guide.md#graceful-restart-and-shutdown).
Check remaining application sessions before taking the final dump. Queue pause
alone does not stop publishers or external actor side effects.

Database dumps do not include cluster roles or tablespaces. Arrange their
provisioning with the database administrator; `pg_dumpall --globals-only` is a
separate cluster-level export. Required extension installation files must be
available on the target. Preserve ownership/grants and record database settings;
the test described below does not validate production ACLs.
See [pg_dumpall](https://www.postgresql.org/docs/19/app-pg-dumpall.html).

## Restore into a new database

Use client tools matching the source server major and a compatible target
version; this rehearsal is not a PostgreSQL downgrade test. Have the database
administrator create a **new, empty target database from `template0`**, with the
required roles, tablespaces and extension prerequisites. Keep its participants
stopped. Do not initialize IDDQueue tables before restoring the archive.

Set `BACKUP_SOURCE_DSN` and `RESTORE_TARGET_DSN` to explicit libpq connection
strings containing host, port and database. Verify that the target is the new
rehearsal database and is different from the source; do not rely on inherited
`PGDATABASE` to choose either destination. Use a passfile or libpq service for
credentials instead of putting passwords in command arguments or shell history.
Choose a new archive filename; the archive contains task data.

```sh
set -eu
: "${BACKUP_SOURCE_DSN:?Set explicit source DSN}"
: "${RESTORE_TARGET_DSN:?Set explicit target DSN}"
umask 077
psql --dbname="$BACKUP_SOURCE_DSN" --no-psqlrc --command='SELECT current_database(), current_user, inet_server_addr(), inet_server_port();'
psql --dbname="$RESTORE_TARGET_DSN" --no-psqlrc --command='SELECT current_database(), current_user, inet_server_addr(), inet_server_port();'
pg_dump --dbname="$BACKUP_SOURCE_DSN" --format=custom --file=iddqueue-backup.dump
pg_restore --list iddqueue-backup.dump
pg_restore --dbname="$RESTORE_TARGET_DSN" --single-transaction --exit-on-error iddqueue-backup.dump
```

Check each command's exit status and diagnostics. Inspect the archive contents
before restoring. The example preserves object owners and grants, so those roles
and the required restore privileges must exist. Provision database-level settings
and grants separately when creating the target. It deliberately omits `--clean`
and `--create`: the former drops objects, while the latter restores into the
database name recorded in the archive. `--single-transaction` makes this small
rehearsal atomic; large database recovery needs its own tested procedure.
See [PostgreSQL pg_restore](https://www.postgresql.org/docs/19/app-pgrestore.html).

## Verify before switching participants

Compare table contents, UUIDs, payloads, timestamps, enum values, indexes and
grants before changing restored data. Check Results, cancellation and paused
queues, history (including incomplete attempts), deduplication, coordination,
and enabled/disabled schedules. Use the same schema/prefix on all components.

Start an isolated worker with test-safe actor integrations. Check a known queued
task, an abandoned consumed task, their results and ACKs before resuming traffic.
Keep producers and the scheduler stopped until acceptance; a restored due
schedule may publish when the scheduler starts. LISTEN subscriptions,
notifications, connections and session locks are not restored task state.
New sessions re-read storage; an abandoned task may execute again. Delivery
remains at least once, so external side effects require idempotency/reconciliation.

Absolute expiry timestamps are not extended by backup or restore. Results,
dedup keys and coordination events/counters can expire while the database is
offline. An expired dedup key no longer suppresses publication; missed schedule
intervals coalesce under the existing scheduler contract. Queue purge removes
terminal rows, Results and cancellation markers; history purge is separate and
uses attempt start time, including old incomplete attempts. See
[retention and maintenance](deployment-guide.md#retention-and-maintenance).
Do not run purge or flush as restore steps.

Restoring an older snapshot loses later database writes and does not undo actor
side effects. Reconcile them deliberately; see the [migration rollback limits](migration.md#rollback).

## Repository smoke

The [functional smoke](https://github.com/wa-pis/iddqueue/blob/main/tests/func/test_backup_restore.py)
creates two UUID databases
from `template0` on a dedicated test instance, performs a full-database custom
dump/restore, compares all six tables and a separate namespace, then checks
restored Results and queued/abandoned task processing.

Only on the prepared disposable instance from
[CONTRIBUTING](https://github.com/wa-pis/iddqueue/blob/main/CONTRIBUTING.md), with
matching `pg_dump`/`pg_restore` on `PATH` and a test role with `CREATEDB`:

```sh
export IDDQUEUE_TEST_DATABASE=dedicated
uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs pytest tests/func/test_backup_restore.py
```

The smoke uses `--no-owner --no-privileges` for its disposable databases;
successful row restoration does not establish production role/ownership/ACL,
tablespace, extension, external integration or large-database recovery coverage.
Cleanup is restricted to its own marked databases after pools/workers close and
connection checks pass. No automatic production deletion or new backup API is
introduced.
