"""Logical restore rehearsal on two owned databases, never on existing storage."""

import os
import re
import shutil
import subprocess
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import dramatiq
import psycopg
import pytest
from dramatiq import Message
from dramatiq.results import ResultMissing
from dramatiq.worker import Worker
from psycopg import sql
from psycopg.conninfo import make_conninfo

from iddqueue import (
    PostgresBroker,
    PostgresRateLimiterBackend,
    ResultCancelled,
    generate_init_sql,
)
from iddqueue.broker import message_lock
from iddqueue.history import list_attempts
from iddqueue.scheduler import PostgresScheduler

DAY = 86_400_000
TABLE_KEYS = {
    "queue": ("message_id",),
    "coordination": ("key",),
    "deduplication": ("queue_name", "key"),
    "queue_control": ("queue_name",),
    "attempts": ("attempt_id",),
    "schedules": ("schedule_id",),
}


@contextmanager
def owned_databases():
    if os.getenv("IDDQUEUE_TEST_DATABASE") != "dedicated":
        raise RuntimeError("Backup smoke requires IDDQUEUE_TEST_DATABASE=dedicated")
    token = uuid4().hex
    created = []
    with psycopg.connect("", autocommit=True) as admin:
        owner, allowed = admin.execute(
            "SELECT oid, rolsuper OR rolcreatedb FROM pg_roles WHERE rolname = current_user"
        ).fetchone()
        if not allowed:
            raise RuntimeError("Backup smoke requires CREATEDB on the dedicated instance")
        try:
            for label in ("source", "target"):
                name = f"iddqueue_backup_{label}_{token}"
                marker = f"iddqueue backup smoke {token} {label}"
                admin.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(name)))
                created.append((name, marker))
                admin.execute(sql.SQL("COMMENT ON DATABASE {} IS {}").format(
                    sql.Identifier(name), sql.Literal(marker)))
            yield admin, [name for name, _ in created]
        finally:
            errors = []
            for name, marker in reversed(created):
                try:
                    actual = admin.execute(
                        "SELECT datdba, shobj_description(oid, 'pg_database') "
                        "FROM pg_database WHERE datname = %s", (name,)).fetchone()
                    if actual != (owner, marker) or not name.endswith(token):
                        raise RuntimeError(f"Refusing to drop database with changed ownership/marker: {name}")
                    deadline = time.monotonic() + 2
                    while True:
                        clients = admin.execute(
                            "SELECT pid, application_name FROM pg_stat_activity WHERE datname = %s", (name,)).fetchall()
                        if not clients:
                            break
                        if time.monotonic() >= deadline:
                            raise RuntimeError(f"Refusing to drop database with remaining clients: {name}: {clients}")
                        time.sleep(0.02)
                    admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
                except Exception as error:
                    errors.append(str(error))
            if errors:
                raise RuntimeError("Owned backup database cleanup failed: " + "; ".join(errors))


def run_tool(tool, *options, stdin=None, stdout=subprocess.PIPE):
    container = os.getenv("IDDQUEUE_TEST_POSTGRES_CONTAINER")
    if container:
        command = ["docker", "exec", "-i", "-e", "PGHOST=127.0.0.1", "-e", "PGPORT=5432",
                   "-e", "PGUSER", "-e", "PGPASSWORD", container, tool]
    else:
        executable = shutil.which(tool)
        if executable is None:
            raise RuntimeError(f"Backup smoke requires matching PostgreSQL {tool} on PATH")
        command = [executable]
    return subprocess.run([*command, *options], stdin=stdin, stdout=stdout,
                          stderr=subprocess.PIPE, check=True, timeout=30)


def matching_tools(server_major):
    versions = {}
    for tool in ("pg_dump", "pg_restore"):
        output = run_tool(tool, "--version").stdout.decode()
        match = re.search(r"\(PostgreSQL\) (\d+)", output)
        if match is None or int(match[1]) != server_major:
            raise RuntimeError(f"Backup smoke needs {tool} major {server_major}; got {output.strip()}")
        versions[tool] = int(match[1])
    return versions


def table(broker, name):
    return sql.Identifier(broker.queries.schema, broker.queries.prefix + name)


def storage_snapshot(dsn, areas):
    snapshot = {}
    with psycopg.connect(dsn) as conn:
        conn.execute("SET TIME ZONE 'UTC'")
        for schema, prefix in areas:
            inventory = {row[0] for row in conn.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = %s", (schema,))}
            assert inventory == {prefix + name for name in TABLE_KEYS}, "Update backup coverage for new storage tables"
            rows = {}
            for name, keys in TABLE_KEYS.items():
                description = conn.execute(sql.SQL("SELECT * FROM {} LIMIT 0").format(
                    sql.Identifier(schema, prefix + name))).description
                # PostgreSQL JSON preserves coordination's '-infinity' timestamps.
                cursor = conn.execute(sql.SQL("SELECT to_jsonb(storage) FROM {} AS storage ORDER BY {}").format(
                    sql.Identifier(schema, prefix + name), sql.SQL(", ").join(map(sql.Identifier, keys))))
                rows[name] = (tuple(column.name for column in description), [row[0] for row in cursor])
            states = conn.execute(
                "SELECT enumlabel FROM pg_enum JOIN pg_type ON enumtypid = pg_type.oid "
                "JOIN pg_namespace ON typnamespace = pg_namespace.oid "
                "WHERE nspname = %s AND typname = %s ORDER BY enumsortorder", (schema, prefix + "state")
            ).fetchall()
            snapshot[(schema, prefix)] = (states, rows)
    return snapshot


def register_actor(broker):
    @dramatiq.actor(broker=broker, queue_name="restore", actor_name="restore_echo",
                    store_results=True, result_ttl=DAY, max_retries=0)
    def echo(value):
        return {"value": value}

    return echo


@contextmanager
def running_worker(broker):
    worker = Worker(broker, queues=["restore"], worker_threads=1, worker_timeout=20)
    worker.start()
    try:
        yield
    finally:
        worker.stop(timeout=5000)


def seed_source(broker, dsn):
    echo = register_actor(broker)
    with running_worker(broker):
        completed = echo.send("stored result")
        assert completed.get_result(backend=broker.backend, block=True, timeout=5000) == {"value": "stored result"}
    queued = broker.enqueue(echo.message("queued"), deduplication_key="live", deduplication_ttl=DAY)
    abandoned = broker.enqueue(echo.message("abandoned"))
    consumer = broker.consume("restore", timeout=10)
    try:
        assert consumer.consume_one(abandoned).message_id == abandoned.message_id
    finally:
        # Leave consumed durable state, releasing its session owner without requeue.
        consumer.close()
    cancelled = broker.enqueue(echo.message("cancelled"))
    assert broker.cancel(cancelled.message_id)["status"] == "cancelled"
    expired_result = Message("archive", "restore_echo", ("expired",), {}, {})
    broker.backend.store_result(expired_result, "expired result", ttl=-DAY)
    broker.pause_queue("held")
    broker.enqueue(echo.message("expired dedup").copy(queue_name="held"),
                   deduplication_key="expired", deduplication_ttl=DAY)
    coordination = PostgresRateLimiterBackend(pool=broker.pool, schema=broker.queries.schema,
                                             prefix=broker.queries.prefix)
    assert coordination.add("live", 7, DAY)
    assert coordination.add("expired", 9, DAY)
    coordination.wait_notify("live-event", DAY)
    coordination.wait_notify("expired-event", DAY)
    scheduler = PostgresScheduler(broker)
    future = datetime.now(timezone.utc) + timedelta(days=1)
    scheduler.create("enabled", echo.message("scheduled"), interval_ms=60_000, start_at=future)
    scheduler.create("disabled", echo.message("disabled"), interval_ms=120_000, start_at=future)
    assert scheduler.disable("disabled")
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(sql.SQL("UPDATE {} SET expires_at = clock_timestamp() - interval '1 day' "
                             "WHERE key = 'expired'").format(table(broker, "coordination")))
        conn.execute(sql.SQL("UPDATE {} SET event_expires_at = clock_timestamp() - interval '1 day' "
                             "WHERE key = 'expired-event'").format(table(broker, "coordination")))
        conn.execute(sql.SQL("UPDATE {} SET expires_at = clock_timestamp() - interval '1 day' "
                             "WHERE key = 'expired'").format(table(broker, "deduplication")))
        conn.execute(sql.SQL("UPDATE {} SET started = TRUE WHERE message_id = %s").format(
            table(broker, "queue")), (abandoned.message_id,))
        conn.execute(sql.SQL("INSERT INTO {} (attempt_id, message_id, queue_name, actor_name) "
                             "VALUES (%s, %s, 'restore', 'restore_echo')").format(table(broker, "attempts")),
                     (uuid4(), abandoned.message_id))
        lock = message_lock(abandoned, schema=broker.queries.schema, prefix=broker.queries.prefix)
        assert conn.execute("SELECT pg_try_advisory_lock(%s)", (lock,)).fetchone() == (True,)
        assert conn.execute("SELECT pg_advisory_unlock(%s)", (lock,)).fetchone() == (True,)
    return dict(completed=completed, queued=queued, abandoned=abandoned,
                cancelled=cancelled, expired_result=expired_result)


def assert_restored_apis(broker, messages):
    schema, prefix = broker.queries.schema, broker.queries.prefix
    assert broker.backend.get_result(messages["completed"]) == {"value": "stored result"}
    with pytest.raises(ResultMissing):
        broker.backend.get_result(messages["expired_result"])
    with pytest.raises(ResultCancelled):
        broker.backend.get_result(messages["cancelled"])
    assert broker.cancellation_status(messages["cancelled"].message_id) == {"state": "cancelled", "requested": True}
    completed = list_attempts(broker.pool, messages["completed"].message_id, schema=schema, prefix=prefix)["items"]
    assert len(completed) == 1 and completed[0]["outcome"] == "successful"
    incomplete = list_attempts(broker.pool, messages["abandoned"].message_id, schema=schema, prefix=prefix)["items"]
    assert len(incomplete) == 1 and incomplete[0]["outcome"] == "incomplete"
    coordination = PostgresRateLimiterBackend(pool=broker.pool, schema=schema, prefix=prefix)
    assert not coordination.add("live", 99, DAY)
    assert coordination.add("expired", 11, DAY)
    assert coordination.wait("live-event", 0)
    assert not coordination.wait("expired-event", 0)
    assert broker.queue_is_paused("held") and not broker.queue_is_paused("restore")
    scheduler = PostgresScheduler(broker)
    assert {row["name"]: row["enabled"] for row in scheduler.list()} == {"enabled": True, "disabled": False}
    assert scheduler.tick() == []
    duplicate = broker.enqueue(messages["queued"].copy(message_id=str(uuid4())),
                               deduplication_key="live", deduplication_ttl=DAY)
    assert duplicate.message_id == messages["queued"].message_id
    replacement = Message("held", "restore_echo", ("new dedup",), {}, {})
    assert broker.enqueue(replacement, deduplication_key="expired", deduplication_ttl=DAY) == replacement


@pytest.mark.timeout(90)
def test_current_schema_backup_restore(tmp_path, capsys):
    with owned_databases() as (admin, databases):
        server = admin.info.server_version // 10000
        clients = matching_tools(server)
        source_dsn, target_dsn = [make_conninfo(dbname=name, application_name=name) for name in databases]
        token = uuid4().hex[:12]
        areas = [("backup_" + token, "jobs_"), ("decoy_" + token, "other_")]
        with psycopg.connect(source_dsn, autocommit=True) as conn:
            for schema, prefix in areas:
                conn.execute(generate_init_sql(schema, prefix))
        source = PostgresBroker(url=source_dsn, schema=areas[0][0], prefix=areas[0][1],
                                queue_control=True, attempt_history=True)
        decoy = PostgresBroker(url=source_dsn, schema=areas[1][0], prefix=areas[1][1])
        target = None
        try:
            messages = seed_source(source, source_dsn)
            decoy.enqueue(messages["queued"].copy(args=("decoy",)),
                          deduplication_key="live", deduplication_ttl=DAY)
            decoy.backend.store_result(messages["completed"], "decoy result", ttl=DAY)
            decoy.pause_queue("restore")
            source.close()
            decoy.close()
            baseline = storage_snapshot(source_dsn, areas)
            archive = tmp_path / "backup.dump"
            with archive.open("wb") as stream:
                run_tool("pg_dump", "--format=custom", "--no-owner", "--no-privileges",
                         "--dbname", databases[0], stdout=stream)
            assert archive.read_bytes()[:5] == b"PGDMP"
            with archive.open("rb") as stream:
                run_tool("pg_restore", "--single-transaction", "--exit-on-error", "--no-owner",
                         "--no-privileges", "--dbname", databases[1], stdin=stream)
            assert storage_snapshot(target_dsn, areas) == baseline
            target = PostgresBroker(url=target_dsn, schema=areas[0][0], prefix=areas[0][1],
                                    queue_control=True, attempt_history=True)
            register_actor(target)
            assert_restored_apis(target, messages)
            with running_worker(target):
                for name in ("queued", "abandoned"):
                    assert messages[name].get_result(backend=target.backend, block=True, timeout=5000) == {"value": name}
            with psycopg.connect(target_dsn) as conn:
                for name in ("queued", "abandoned"):
                    assert conn.execute(sql.SQL("SELECT state::text FROM {} WHERE message_id = %s").format(
                        table(target, "queue")), (messages[name].message_id,)).fetchone() == ("done",)
            attempts = list_attempts(target.pool, messages["abandoned"].message_id,
                                     schema=areas[0][0], prefix=areas[0][1])["items"]
            assert len(attempts) == 2 and {row["outcome"] for row in attempts} == {"incomplete", "successful"}
            assert storage_snapshot(target_dsn, [areas[1]]) == {areas[1]: baseline[areas[1]]}
        finally:
            source.close()
            decoy.close()
            if target is not None:
                target.close()
    mode = "container" if os.getenv("IDDQUEUE_TEST_POSTGRES_CONTAINER") else "local"
    with capsys.disabled():
        print(f"Backup/restore verified: server={server} pg_dump={clients['pg_dump']} "
              f"pg_restore={clients['pg_restore']} mode={mode} tables={len(TABLE_KEYS)}")
