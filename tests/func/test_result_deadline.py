import threading
import time
from concurrent.futures import ThreadPoolExecutor
from queue import Queue

import psycopg
import pytest
from dramatiq import Message
from dramatiq.results import ResultTimeout
from psycopg_pool import ConnectionPool

from iddqueue import PostgresBackend


def message():
    return Message("deadline", "unused", (), {}, {})


@pytest.fixture
def pool():
    # The default 30-second pool timeout must not replace the Results budget.
    pool = ConnectionPool("", min_size=1, max_size=1, timeout=30, open=False)
    pool.open(wait=True)
    try:
        yield pool
    finally:
        pool.close()


def assert_clean(pool):
    conn = pool.getconn(timeout=1)
    try:
        assert not conn.autocommit
        with conn.transaction():
            assert conn.execute("SELECT * FROM pg_listening_channels()").fetchall() == []
    finally:
        pool.putconn(conn)


@pytest.mark.timeout(3)
def test_exhausted_pool_uses_result_timeout(pool):
    backend = PostgresBackend(pool=pool)
    task = message()
    held = pool.getconn(timeout=1)
    try:
        started = time.monotonic()
        with pytest.raises(ResultTimeout) as caught:
            backend.get_result(task, block=True, timeout=100)
        elapsed = time.monotonic() - started
        assert 0.08 <= elapsed < 0.8
        assert str(caught.value) == task.message_id
    finally:
        pool.putconn(held)
    assert_clean(pool)
    backend.store_result(task, "after saturation", ttl=60000)
    assert backend.get_result(task, block=True, timeout=1000) == "after saturation"
    assert_clean(pool)


@pytest.mark.timeout(4)
def test_pool_wait_consumes_notification_budget(pool, monkeypatch):
    from iddqueue import results

    backend = PostgresBackend(pool=pool)
    acquiring = threading.Event()
    original_getconn = pool.getconn
    original_wait = results.wait_for_notifies
    waits = []

    def getconn(*args, **kwargs):
        acquiring.set()
        return original_getconn(*args, **kwargs)

    def wait(conn, timeout):
        waits.append(timeout)
        return original_wait(conn, timeout=timeout)

    held = original_getconn(timeout=1)
    monkeypatch.setattr(pool, "getconn", getconn)
    monkeypatch.setattr(results, "wait_for_notifies", wait)
    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            started = time.monotonic()
            future = executor.submit(backend.get_result, message(), block=True, timeout=400)
            assert acquiring.wait(1)
            time.sleep(0.2)
            pool.putconn(held)
            held = None
            with pytest.raises(ResultTimeout):
                future.result(timeout=1)
            elapsed = time.monotonic() - started
        assert waits and 0 < waits[0] < 0.3, "Pool acquisition restarted the result budget"
        assert 0.35 <= elapsed < 0.9
    finally:
        if held is not None:
            pool.putconn(held)
    assert_clean(pool)


@pytest.mark.timeout(3)
def test_pool_check_retries_share_result_timeout():
    healthy = threading.Event()
    checks = []

    def check(conn):
        checks.append(conn.info.backend_pid)
        if not healthy.is_set():
            raise psycopg.OperationalError("Controlled connection check failure")
        ConnectionPool.check_connection(conn)

    pool = ConnectionPool("", min_size=1, max_size=1, timeout=30, check=check, open=False)
    pool.open(wait=True)
    try:
        backend = PostgresBackend(pool=pool)
        started = time.monotonic()
        with pytest.raises(ResultTimeout):
            backend.get_result(message(), block=True, timeout=100)
        elapsed = time.monotonic() - started
        assert 0.08 <= elapsed < 0.8
        assert len(checks) >= 2, "The connection check retry path was not exercised"
        healthy.set()
        assert_clean(pool)
        task = message()
        backend.store_result(task, "after failed checks", ttl=60000)
        assert backend.get_result(task, block=True, timeout=1000) == "after failed checks"
        assert_clean(pool)
    finally:
        healthy.set()
        pool.close()


@pytest.mark.timeout(8)
def test_listen_reconnect_returns_result_and_releases_connection(pool, monkeypatch):
    from iddqueue import results

    backend = PostgresBackend(pool=pool)
    writer = PostgresBackend()
    task = message()
    listeners = Queue()
    original_wait = results.wait_for_notifies

    def observe(conn, timeout):
        listeners.put(conn.info.backend_pid)
        return original_wait(conn, timeout=timeout)

    monkeypatch.setattr(results, "wait_for_notifies", observe)
    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(backend.get_result, task, block=True, timeout=5000)
            first = listeners.get(timeout=1)
            with psycopg.connect("", autocommit=True) as controller:
                assert controller.execute("SELECT pg_terminate_backend(%s)", (first,)).fetchone() == (True,)
            second = listeners.get(timeout=3)
            assert second != first
            writer.store_result(task, {"reconnected": True}, ttl=60000)
            assert future.result(timeout=1) == {"reconnected": True}
        assert_clean(pool)
        assert backend.get_result(task, block=True, timeout=1000) == {"reconnected": True}
        assert_clean(pool)
    finally:
        writer.close()


@pytest.mark.parametrize("timeout", [0, -1])
def test_nonpositive_blocking_timeout_does_not_read_stored_result(pool, monkeypatch, timeout):
    backend = PostgresBackend(pool=pool)
    task = message()
    backend.store_result(task, "already stored", ttl=60000)
    original_getconn = pool.getconn

    def no_connection(*args, **kwargs):
        pytest.fail("A nonpositive blocking timeout requested a connection")

    monkeypatch.setattr(pool, "getconn", no_connection)
    with pytest.raises(ResultTimeout):
        backend.get_result(task, block=True, timeout=timeout)
    monkeypatch.setattr(pool, "getconn", original_getconn)
    assert backend.get_result(task, block=False, timeout=timeout) == "already stored"
    assert_clean(pool)
