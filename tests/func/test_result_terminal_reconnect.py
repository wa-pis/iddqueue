"""Terminal results committed without a live LISTEN session survive reconnect."""

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from uuid import uuid4

import psycopg
import pytest
from dramatiq import Message
from dramatiq.results import ResultFailure
from psycopg import sql
from psycopg.conninfo import make_conninfo
from psycopg.pq import TransactionStatus
from psycopg_pool import ConnectionPool

from iddqueue import PostgresBackend, PostgresBroker, ResultCancelled, generate_init_sql

SQL_TIMEOUTS = "-c statement_timeout=3000 -c lock_timeout=3000"


@pytest.fixture
def area():
    token = uuid4().hex
    schema, prefix = "result_terminal_" + token, "tasks_"
    application = schema + ".waiter"
    with ExitStack() as cleanup:
        controller = cleanup.enter_context(psycopg.connect(
            "", autocommit=True, connect_timeout=3, options=SQL_TIMEOUTS,
            application_name=schema + ".controller"))
        controller.execute(generate_init_sql(schema, prefix))
        cleanup.callback(controller.execute, sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
        writer = PostgresBroker(schema=schema, prefix=prefix, middleware=[],
            url=make_conninfo(application_name=schema + ".writer", connect_timeout=3, options=SQL_TIMEOUTS))
        cleanup.callback(writer.close)
        pool = ConnectionPool(make_conninfo(application_name=application, connect_timeout=3, options=SQL_TIMEOUTS),
                              min_size=1, max_size=1, kwargs={"autocommit": False}, open=False)
        cleanup.callback(pool.close)
        backend = PostgresBackend(pool=pool, schema=schema, prefix=prefix)
        cleanup.callback(backend.close)
        pool.open(wait=True, timeout=5)
        yield controller, writer, backend, pool, application, "terminal-" + token


def assert_clean(pool, expected_pid):
    connection = pool.getconn(timeout=2)
    try:
        assert connection.info.backend_pid == expected_pid
        assert connection.autocommit is False, "External pool autocommit was not restored"
        assert connection.info.transaction_status == TransactionStatus.IDLE
        with connection.transaction():
            channels = connection.execute("SELECT * FROM pg_listening_channels()").fetchall()
        assert channels == [], "Result LISTEN subscription remains in the external pool"
        assert connection.info.transaction_status == TransactionStatus.IDLE
        return connection.info.backend_pid
    finally:
        pool.putconn(connection)


@pytest.mark.timeout(20)
@pytest.mark.parametrize("outcome", ["success", "cancel", "failure"])
def test_terminal_result_committed_during_listener_gap(area, monkeypatch, capsys, outcome):
    from iddqueue import results

    controller, writer, backend, pool, application, queue = area
    task = writer.enqueue(Message(queue, "unused", (), {}, {}))
    first_wait = threading.Event()
    reconnecting = threading.Event()
    release_checkout = threading.Event()
    checkouts, waits = [], []
    getconn = pool.getconn
    wait_for_notifies = results.wait_for_notifies

    def checkout(*args, **kwargs):
        if len(checkouts) == 1:
            reconnecting.set()
            assert release_checkout.wait(6), "Controller did not release the second checkout"
        connection = getconn(*args, **kwargs)
        checkouts.append(connection.info.backend_pid)
        return connection

    def observe_wait(connection, timeout):
        assert not waits, "Reconnected waiter missed the committed terminal outcome and waited again"
        waits.append(connection.info.backend_pid)
        first_wait.set()
        return wait_for_notifies(connection, timeout=timeout)

    monkeypatch.setattr(pool, "getconn", checkout)
    monkeypatch.setattr(results, "wait_for_notifies", observe_wait)
    monkeypatch.setattr(backend._get_result.retry, "wait", lambda state: 0)
    executor = ThreadPoolExecutor(max_workers=1)
    try:
        future = executor.submit(backend.get_result, task, block=True, timeout=10000)
        assert first_wait.wait(3), "Waiter did not finish LISTEN and its initial empty GET"
        old_pid = waits[0]
        assert checkouts == [old_pid]
        # Match our exact session, database, role and application before termination.
        terminated = controller.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE pid = %s AND datname = current_database() AND usename = current_user "
            "AND application_name = %s AND pid <> pg_backend_pid()", (old_pid, application)).fetchall()
        assert terminated == [(True,)]
        assert reconnecting.wait(3), "Waiter did not reach its gated replacement checkout"
        assert checkouts == [old_pid], "Replacement connection escaped the gate before the commit"

        # Each public writer call returns after committing, before a new LISTEN can exist.
        if outcome == "success":
            writer.backend.store_result(task, {"terminal": "success"}, ttl=60000)
        elif outcome == "cancel":
            assert writer.cancel(task.message_id) == {"status": "cancelled", "state": "cancelled"}
        else:
            writer.backend.store_exception(task, RuntimeError("terminal reconnect failure"), ttl=60000)
        release_checkout.set()

        # No writer activity occurs until the terminal outcome and cleanup are verified.
        if outcome == "success":
            assert future.result(timeout=12) == {"terminal": "success"}
        else:
            expected = ResultCancelled if outcome == "cancel" else ResultFailure
            with pytest.raises(expected) as caught:
                future.result(timeout=12)
            assert type(caught.value) is expected
            if outcome == "cancel":
                assert str(caught.value) == task.message_id
            else:
                assert caught.value.orig_exc_type == "RuntimeError"
                assert caught.value.orig_exc_msg == "terminal reconnect failure"
        assert waits == [old_pid]
        assert len(checkouts) == 2
        replacement_pid = checkouts[1]
        assert replacement_pid != old_pid
        reuse_pid = assert_clean(pool, replacement_pid)

        fresh = Message(queue, "unused", (), {}, {})
        writer.backend.store_result(fresh, {"fresh": True}, ttl=60000)
        assert backend.get_result(fresh, block=True, timeout=2000) == {"fresh": True}
        assert assert_clean(pool, replacement_pid) == reuse_pid
        backend.close()
        assert not pool.closed, "Backend closed a caller-owned pool"
        proof = dict(outcome=outcome, old_pid=old_pid, replacement_pid=replacement_pid, reuse_pid=reuse_pid,
                     notify_waits=len(waits), autocommit_restored=True, idle=True, listening_channels=[],
                     fresh_result=True, external_pool_open=True)
        with capsys.disabled():
            print("\nRESULT_TERMINAL_RECONNECT " + json.dumps(proof, sort_keys=True), flush=True)
    finally:
        # Release before joining, including when a controller or writer assertion fails.
        release_checkout.set()
        executor.shutdown(wait=True, cancel_futures=True)
