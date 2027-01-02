"""A steady reader recovers a consumed task after its owner's session dies."""

import json
from contextlib import ExitStack
from uuid import uuid4

import psycopg
import pytest
from dramatiq import Message
from psycopg import sql
from psycopg.conninfo import make_conninfo

from iddqueue import PostgresBroker, generate_init_sql
from iddqueue.broker import message_lock

SQL_TIMEOUTS = "-c statement_timeout=3000 -c lock_timeout=3000"


@pytest.fixture(params=["normal", "dq"])
def area(request):
    schema, prefix = "abandoned_scan_" + uuid4().hex, "tasks_"
    queue = "jobs.DQ" if request.param == "dq" else "jobs"
    with ExitStack() as cleanup:
        controller = cleanup.enter_context(psycopg.connect(
            "", autocommit=True, connect_timeout=3, options=SQL_TIMEOUTS,
            application_name=schema + ".controller"))
        controller.execute(generate_init_sql(schema, prefix))
        cleanup.callback(controller.execute, sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
        broker = PostgresBroker(schema=schema, prefix=prefix, results=False, middleware=[],
            url=make_conninfo(application_name=schema + ".broker", connect_timeout=3, options=SQL_TIMEOUTS))
        cleanup.callback(broker.close)
        owner, reader = (broker.consume(queue, timeout=3000) for _ in range(2))
        cleanup.callback(owner.close)
        cleanup.callback(reader.close)
        for role, consumer in (("owner", owner), ("reader", reader)):
            for kind, connection in (("listen", consumer.get_listen_conn()),
                                     ("consume", consumer.get_consume_conn())):
                with connection.transaction():
                    connection.execute("SELECT set_config('application_name', %s, false)",
                                       (schema + "." + role + "." + kind,))
        yield controller, broker, owner, reader, request.param


def reader_pids(reader):
    return reader._consume_conn.info.backend_pid, reader._listen_conn.info.backend_pid


@pytest.mark.timeout(20)
def test_steady_reader_recovers_abandoned_consumed_task(area, monkeypatch, capsys):
    controller, broker, owner, reader, variant = area
    schema, prefix = broker.queries.schema, broker.queries.prefix
    scans = []
    scan_enabled = False
    fetch_pending = reader.fetch_pending_notifies

    def observe_scan():
        scans.append(True)
        return fetch_pending()

    def choose_random(lower, upper):
        if (lower, upper) == (0, 300):
            return 0 if scan_enabled else 1
        assert (lower, upper) == (0, 100_000)
        return 1  # Keep unrelated automatic purging disabled.

    monkeypatch.setattr(reader, "fetch_pending_notifies", observe_scan)
    monkeypatch.setattr("iddqueue.broker.randint", choose_random)
    before = reader_pids(reader)
    owner_connection = owner._consume_conn
    owner_pid = owner_connection.info.backend_pid
    owner_listener_pid = owner._listen_conn.info.backend_pid
    assert len({owner_pid, owner_listener_pid, *before}) == 4
    message = broker.enqueue(Message("jobs", "unused", ("payload",), {"value": "ж" * 1024},
                                     {"custom": "preserved"}), delay=60000 if variant == "dq" else None)
    claimed = next(owner)
    assert claimed is not None and claimed.message_id == message.message_id

    # Drain the real enqueue NOTIFY before losing the owner: a late hint must not rescue the test.
    reader.poll_for_notify()
    assert [json.loads(notify.payload)["message_id"] for notify in reader.notifies] == [message.message_id]
    reader.timeout = 0.01
    assert next(reader) is None
    assert reader.notifies == [] and reader.in_processing == set() and scans == []
    lock = message_lock(message, schema=schema, prefix=prefix)
    assert controller.execute("SELECT pg_try_advisory_lock(%s)", (lock,)).fetchone() == (False,)

    terminated = controller.execute(
        "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
        "WHERE pid = %s AND datname = current_database() AND usename = current_user "
        "AND application_name = %s AND pid <> pg_backend_pid()",
        (owner_pid, schema + ".owner.consume")).fetchall()
    assert terminated == [(True,)]
    # Termination is asynchronous; acquiring this exact lock proves the session released it.
    controller.execute("SELECT pg_advisory_lock(%s)", (lock,))
    assert controller.execute("SELECT pg_advisory_unlock(%s)", (lock,)).fetchone() == (True,)
    assert owner._consume_conn is owner_connection  # Never reconnect the abandoned owner.
    assert owner._listen_conn.execute("SELECT pg_backend_pid()").fetchone() == (owner_listener_pid,)

    # No new NOTIFY, reconnect or reader can supply the abandoned task.
    assert next(reader) is None
    assert reader.notifies == [] and reader.in_processing == set() and scans == []
    assert reader_pids(reader) == before
    scan_enabled = True
    reclaimed = next(reader)
    assert reclaimed is not None, "Idle fallback scan missed the abandoned consumed message"
    assert reclaimed.message_id == message.message_id
    assert (reclaimed.queue_name, reclaimed.actor_name, reclaimed.args, reclaimed.kwargs, reclaimed.options) == (
        message.queue_name, message.actor_name, message.args, message.kwargs, message.options)
    assert reader.in_processing == {message.message_id} and scans == [True]
    after = reader_pids(reader)
    assert after == before
    assert owner._listen_conn.execute("SELECT pg_backend_pid()").fetchone() == (owner_listener_pid,)

    reader.ack(reclaimed)
    reader.purge_locks()
    state = controller.execute(sql.SQL("SELECT state::text FROM {} WHERE message_id = %s").format(
        sql.Identifier(schema, prefix + "queue")), (message.message_id,)).fetchone()
    assert state == ("done",)
    assert reader.in_processing == set() and reader.unlock_q.empty()
    assert controller.execute("SELECT pg_try_advisory_lock(%s)", (lock,)).fetchone() == (True,)
    assert controller.execute("SELECT pg_advisory_unlock(%s)", (lock,)).fetchone() == (True,)
    assert reader_pids(reader) == after
    proof = dict(queue=variant, actual_queue=message.queue_name, durable_id=message.message_id,
                 owner_consume_pid=owner_pid, owner_listen_pid=owner_listener_pid,
                 reader_consume_pid_before=before[0], reader_listen_pid_before=before[1],
                 reader_consume_pid_after=after[0], reader_listen_pid_after=after[1],
                 original_hint_skipped=True, no_hint_control=True, scans=len(scans),
                 owner_listener_alive=True, done=True, lock_released=True)
    with capsys.disabled():
        print("\nABANDONED_CONSUMER_SCAN " + json.dumps(proof, sort_keys=True), flush=True)
