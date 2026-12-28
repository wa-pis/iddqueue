import json
import subprocess
from uuid import UUID, uuid4

import psycopg
from dramatiq import Message
from psycopg import sql

from iddqueue import PostgresBroker
from iddqueue.broker import _message_lock_key


def cli(*args, timeout=30):
    return subprocess.run(
        ["iddqueue", *args], capture_output=True, text=True, check=True, timeout=timeout
    )


def test_stats():
    assert "done: " in cli("stats").stdout


def test_purge():
    assert "Deleted" in cli("purge", "--maxage", "1 second").stderr


def test_recover():
    schema = "recover_" + uuid4().hex[:12]
    flags = ("--schemaname", schema)
    with psycopg.connect("", autocommit=True) as conn:
        try:
            cli(*flags, "init")
            conn.execute(sql.SQL(
                "INSERT INTO {} (message_id, state, mtime) "
                "SELECT gen_random_uuid(), 'consumed', now()-interval '1 hour' FROM generate_series(1, 101)"
            ).format(sql.Identifier(schema, "queue")))
            out = cli(*flags, "recover", "--minage", "1 minute")
            assert "Recovered 101 messages" in out.stderr
            assert conn.execute(sql.SQL(
                "SELECT count(*) FROM {} WHERE state = 'queued'"
            ).format(sql.Identifier(schema, "queue"))).fetchone() == (101,)
        finally:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def test_recover_preserves_active_claim_and_wakes_abandoned_queue():
    schema, prefix = "recover_" + uuid4().hex[:12], "jobs_"
    flags = ("--schemaname", schema, "--prefix", prefix)
    table = sql.Identifier(schema, prefix + "queue")
    broker = PostgresBroker(schema=schema, prefix=prefix, queue_control=True, middleware=[], results=False)
    active = broker.consume("jobs", timeout=100)
    delayed = broker.consume("jobs.DQ", timeout=100)
    with psycopg.connect("", autocommit=True) as conn:
        try:
            cli(*flags, "init")
            broker.enqueue(Message("jobs", "unused", (), {}, {}))
            claimed = next(active)
            broker.emit_before("process_message", claimed)
            task = broker.enqueue(Message("jobs", "unused", (), {}, {}), delay=60000)
            assert next(delayed).message_id == task.message_id
            delayed.close()
            conn.execute(sql.SQL("UPDATE {} SET mtime = now()-interval '1 hour'").format(table))
            channel = broker.queries.channel(task.queue_name, "enqueue")
            conn.execute(sql.SQL("LISTEN {}").format(sql.Identifier(channel)))
            assert "Recovered 1 messages" in cli(*flags, "recover").stderr
            notices = list(conn.notifies(timeout=1, stop_after=1))
            assert [json.loads(n.payload) for n in notices] == [{"message_id": task.message_id}]
            status = sql.SQL("SELECT state, started FROM {} WHERE message_id = %s").format(table)
            assert conn.execute(status, (task.message_id,)).fetchone() == ("queued", False)
            assert conn.execute(status, (claimed.message_id,)).fetchone() == ("consumed", True)
            active.ack(claimed)
            active.purge_locks()
            assert conn.execute(status, (claimed.message_id,)).fetchone()[0] == "done"
        finally:
            active.close()
            delayed.close()
            broker.close()
            conn.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema)))


def test_recover_advances_past_active_batch_and_skips_row_locks():
    schema = "recover_" + uuid4().hex[:12]
    flags = ("--schemaname", schema)
    table = sql.Identifier(schema, "queue")
    # UUID ordering puts a full active batch before the abandoned task.
    ids = [UUID(int=index) for index in range(1, 103)]
    locks = [_message_lock_key("default", message_id, schema=schema, prefix="")
             for message_id in ids[:100]]
    with psycopg.connect("", autocommit=True) as owner, psycopg.connect("", autocommit=True) as locker:
        try:
            cli(*flags, "init")
            with owner.cursor() as cursor:
                cursor.executemany(sql.SQL(
                    "INSERT INTO {} (message_id, state, started, mtime) "
                    "VALUES (%s, 'consumed', TRUE, now()-interval '1 hour')"
                ).format(table), [(message_id,) for message_id in ids])
                cursor.executemany("SELECT pg_advisory_lock(%s)", [(lock,) for lock in locks])
            with locker.transaction():
                locker.execute(sql.SQL("SELECT 1 FROM {} WHERE message_id = %s FOR UPDATE").format(table),
                               (ids[-1],))
                assert "Recovered 1 messages" in cli(*flags, "recover", timeout=10).stderr
                assert owner.execute(sql.SQL(
                    "SELECT state, started FROM {} WHERE message_id = %s"
                ).format(table), (ids[-2],)).fetchone() == ("queued", False)
                assert owner.execute(sql.SQL(
                    "SELECT count(*) FROM {} WHERE state = 'consumed' AND started"
                ).format(table)).fetchone() == (101,)
            owner.execute("SELECT pg_advisory_unlock_all()")
            assert "Recovered 101 messages" in cli(*flags, "recover").stderr
            assert owner.execute(sql.SQL(
                "SELECT count(*) FROM {} WHERE state = 'queued' AND NOT started"
            ).format(table)).fetchone() == (102,)
        finally:
            owner.execute("SELECT pg_advisory_unlock_all()")
            owner.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema)))


def test_flush():
    assert "Flushed" in cli("flush").stderr


def test_custom_schema_maintenance():
    schema = 'cli"' + uuid4().hex[:12]
    prefix = 'jobs"_'
    flags = ("--schemaname", schema, "--prefix", prefix)
    table = sql.Identifier(schema, prefix + "queue")
    states = ["queued", "consumed", "done", "rejected", "cancelled"]
    with psycopg.connect("", autocommit=True) as connection:
        # A second storage area must survive every operation on the first.
        control_schema = schema + "control"
        try:
            cli(*flags, "init")
            cli("--schemaname", control_schema, "init")
            for state in states:
                connection.execute(sql.SQL(
                    "INSERT INTO {} (message_id, state, mtime) VALUES (%s, %s, now()-interval '2 hours')"
                ).format(table), (uuid4(), state))
            control_id = uuid4()
            connection.execute(sql.SQL(
                "INSERT INTO {} (message_id, state, mtime) VALUES (%s, 'consumed', now()-interval '2 hours')"
            ).format(sql.Identifier(control_schema, "queue")), (control_id,))
            assert cli(*flags, "stats").stdout.splitlines() == [state + ": 1" for state in states]
            assert "Recovered 1 messages" in cli(*flags, "recover", "--minage", "1 hour").stderr
            assert "queued: 2" in cli(*flags, "stats").stdout
            assert "Deleted 3 messages" in cli(*flags, "purge", "--maxage", "1 hour").stderr
            assert "Flushed 2 messages" in cli(*flags, "flush").stderr
            assert cli(*flags, "stats").stdout.splitlines() == [state + ": 0" for state in states]
            assert connection.execute(sql.SQL("SELECT state FROM {} WHERE message_id = %s").format(
                sql.Identifier(control_schema, "queue")
            ), (control_id,)).fetchone() == ("consumed",)
        finally:
            for name in (schema, control_schema):
                connection.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(name)))
