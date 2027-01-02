"""Closing a consumer returns its sessions and locks to a caller-owned pool."""

import json
import time
from contextlib import ExitStack
from uuid import uuid4

import psycopg
import pytest
from dramatiq import Message
from psycopg import sql
from psycopg.conninfo import make_conninfo
from psycopg.pq import TransactionStatus
from psycopg_pool import ConnectionPool, PoolTimeout

from iddqueue import PostgresBroker, generate_init_sql
from iddqueue.broker import PostgresConsumer, message_lock

SQL_TIMEOUTS = "-c statement_timeout=3000 -c lock_timeout=3000"


@pytest.fixture
def area():
    schema, prefix = "pool_close_" + uuid4().hex, "tasks_"
    queue = "close-" + uuid4().hex
    with ExitStack() as cleanup:
        controller = cleanup.enter_context(psycopg.connect(
            "", autocommit=True, connect_timeout=3, options=SQL_TIMEOUTS,
            application_name=schema + ".controller"))
        controller.execute(generate_init_sql(schema, prefix))
        cleanup.callback(controller.execute, sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
        pool = ConnectionPool(make_conninfo(application_name=schema + ".pool", connect_timeout=3,
                                           options=SQL_TIMEOUTS), min_size=3, max_size=3, timeout=3,
                              kwargs={"autocommit": False}, open=False)
        cleanup.callback(pool.close)
        pool.open(wait=True, timeout=5)
        broker = PostgresBroker(pool=pool, schema=schema, prefix=prefix, results=False, middleware=[])
        cleanup.callback(broker.close)
        consumers, raw_connections = [], []
        original_close = PostgresConsumer.close

        def cleanup_consumers():
            # Private fault controls may omit a close branch or clear its reference.
            for consumer in consumers:
                raw_connections.extend(conn for conn in (consumer._listen_conn, consumer._consume_conn)
                                       if conn is not None)
            try:
                for consumer in reversed(consumers):
                    original_close(consumer)
            finally:
                for connection in raw_connections:
                    connection.close()

        cleanup.callback(cleanup_consumers)

        def consumer():
            result = broker.consume(queue, prefetch=3, timeout=3000)
            consumers.append(result)
            return result

        yield controller, broker, pool, queue, consumer, raw_connections


def assert_locks_available(controller, locks):
    for lock in locks:
        # A blocking, bounded acquisition also handles asynchronous backend exit.
        controller.execute("SELECT pg_advisory_lock(%s)", (lock,))
        assert controller.execute("SELECT pg_advisory_unlock(%s)", (lock,)).fetchone() == (True,)


def assert_departed(controller, pids):
    deadline = time.monotonic() + 3
    while True:
        # Autocommit gives every observation a fresh pg_stat_activity snapshot.
        remaining = controller.execute(
            "SELECT pid FROM pg_stat_activity WHERE pid = ANY(%s)", (list(pids),)).fetchall()
        if not remaining:
            return
        assert time.monotonic() < deadline, f"Closed consumer sessions are still present: {remaining}"


def inspect_capacity(pool):
    sessions = []
    with ExitStack() as release:
        for _ in range(3):
            try:
                connection = pool.getconn(timeout=3)
            except PoolTimeout:
                pytest.fail("Consumer close did not return all three external pool slots")
            release.callback(pool.putconn, connection)
            assert connection.info.transaction_status == TransactionStatus.IDLE
            assert connection.autocommit is False
            with connection.transaction():
                channels = connection.execute("SELECT * FROM pg_listening_channels()").fetchall()
            assert channels == [], "Consumer LISTEN subscription remains in the external pool"
            assert connection.info.transaction_status == TransactionStatus.IDLE
            sessions.append(connection.info.backend_pid)
        assert len(set(sessions)) == 3
    return sessions


@pytest.mark.timeout(30)
@pytest.mark.parametrize("listener_state", ["alive", "disconnected"])
def test_consumer_close_releases_external_pool_resources(area, capsys, listener_state):
    controller, broker, pool, queue, consumer, raw_connections = area
    schema, prefix = broker.queries.schema, broker.queries.prefix
    with controller.transaction():
        messages = [broker.enqueue_in_transaction(
            Message(queue, "unused", (number,), {"payload": "ж" * 1024}, {"number": number}),
            connection=controller) for number in range(3)]
    expected = {message.message_id: message for message in messages}
    owner = consumer()
    claimed = [next(owner) for _ in messages]
    assert all(message is not None for message in claimed)
    assert {message.message_id for message in claimed} == set(expected)
    assert owner.in_processing == set(expected)
    listener, consume = owner._listen_conn, owner._consume_conn
    raw_connections.extend((listener, consume))
    old_pids = listener.info.backend_pid, consume.info.backend_pid
    assert len(set(old_pids)) == 2
    for name, connection in (("listen", listener), ("consume", consume)):
        with connection.transaction():
            connection.execute("SELECT set_config('application_name', %s, false)", (schema + "." + name,))
    locks = [message_lock(message, schema=schema, prefix=prefix) for message in messages]
    assert len(set(locks)) == 3
    for lock in locks:
        assert controller.execute("SELECT pg_try_advisory_lock(%s)", (lock,)).fetchone() == (False,)
    if listener_state == "disconnected":
        terminated = controller.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE pid = %s AND datname = current_database() AND usename = current_user "
            "AND application_name = %s AND pid <> pg_backend_pid()",
            (old_pids[0], schema + ".listen")).fetchall()
        assert terminated == [(True,)]
        with pytest.raises(psycopg.OperationalError):
            listener.execute("SELECT 1")
    with consume.transaction():
        assert consume.execute("SELECT pg_backend_pid()").fetchone() == (old_pids[1],)

    owner.close()
    assert owner._listen_conn is None, "Consumer close did not return its LISTEN session"
    assert owner._consume_conn is None, "Consumer close did not return its claim session"
    assert consume.closed, "Consumer close left its claim session open"
    assert listener.closed, "Consumer close left its LISTEN session open"
    owner.close()
    assert not pool.closed, "Consumer close closed the caller-owned pool"
    assert_locks_available(controller, locks)
    assert_departed(controller, old_pids)
    capacity_pids = inspect_capacity(pool)
    assert set(capacity_pids).isdisjoint(old_pids)
    table = sql.Identifier(schema, prefix + "queue")
    assert controller.execute(sql.SQL("SELECT state::text FROM {}").format(table)).fetchall() == [("consumed",)] * 3

    fresh = consumer()
    reclaimed = [next(fresh) for _ in messages]
    assert all(message is not None for message in reclaimed), "Fresh consumer missed an abandoned task"
    assert {message.message_id for message in reclaimed} == set(expected)
    raw_connections.extend((fresh._listen_conn, fresh._consume_conn))
    fresh_pids = fresh._listen_conn.info.backend_pid, fresh._consume_conn.info.backend_pid
    assert len(set(fresh_pids)) == 2 and set(fresh_pids).isdisjoint(old_pids)
    for message in reclaimed:
        original = expected[message.message_id]
        assert (message.queue_name, message.actor_name, message.args, message.kwargs, message.options) == (
            original.queue_name, original.actor_name, original.args, original.kwargs, original.options)
        fresh.ack(message)
    fresh.purge_locks()
    assert fresh.in_processing == set() and fresh.unlock_q.empty()
    assert controller.execute(sql.SQL("SELECT state::text FROM {}").format(table)).fetchall() == [("done",)] * 3
    assert_locks_available(controller, locks)
    fresh.close()
    broker.close()
    assert not pool.closed, "Broker close closed the caller-owned pool"
    with pool.connection(timeout=3) as connection:
        assert connection.execute("SELECT 1").fetchone() == (1,)
    proof = dict(listener_state=listener_state, message_ids=sorted(expected),
                 old_listen_pid=old_pids[0], old_consume_pid=old_pids[1],
                 capacity_pids=capacity_pids, fresh_listen_pid=fresh_pids[0], fresh_consume_pid=fresh_pids[1],
                 prefetched=3, initial_locks_held=3, old_sessions_gone=True, pool_slots=3,
                 capacity_idle=True, capacity_listening_channels=[], locks_released_on_close=3,
                 reclaimed_ids=sorted(message.message_id for message in reclaimed), done=3,
                 final_locks_released=3, external_pool_open=True)
    with capsys.disabled():
        print("\nCONSUMER_EXTERNAL_POOL_CLOSE " + json.dumps(proof, sort_keys=True), flush=True)
