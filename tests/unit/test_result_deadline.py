from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from dramatiq import Message
from dramatiq.results import ResultTimeout
from psycopg import OperationalError
from psycopg_pool import PoolTimeout

from iddqueue import PostgresBackend, ResultCancelled
from iddqueue import results as module


@pytest.fixture
def setup(monkeypatch):
    clock = SimpleNamespace(value=0.0, sleeps=[])

    def sleep(seconds):
        clock.sleeps.append(seconds)
        clock.value += seconds

    monkeypatch.setattr(module, "time", SimpleNamespace(monotonic=lambda: clock.value, sleep=sleep))
    pool = Mock(closed=False)
    backend = PostgresBackend(pool=pool)
    message = Message("q", "unused", ("private",), {}, {})
    with patch("iddqueue.results.transaction") as transaction:
        cursor = transaction.return_value.__enter__.return_value
        cursor.fetchone.return_value = None
        yield clock, pool, backend, message, cursor


def test_pool_wait_reduces_notification_budget(setup, monkeypatch):
    clock, pool, backend, message, cursor = setup

    def acquire(**kwargs):
        clock.value += 0.6
        return Mock()

    def wait(connection, *, timeout):
        assert timeout == pytest.approx(0.4)
        clock.value += timeout

    pool.getconn.side_effect = acquire
    monkeypatch.setattr(module, "wait_for_notifies", wait)
    with pytest.raises(ResultTimeout, match=message.message_id):
        backend.get_result(message, block=True, timeout=1000)
    pool.getconn.assert_called_once_with(timeout=1.0)
    assert pool.putconn.call_count == 1
    assert cursor.execute.call_count == 1


def test_reconnect_backoff_is_clipped_to_original_deadline(setup, monkeypatch):
    clock, pool, backend, message, _ = setup
    pool.getconn.side_effect = OperationalError("offline")
    monkeypatch.setattr(backend._get_result.retry, "wait", lambda state: 30)
    with pytest.raises(ResultTimeout, match=message.message_id):
        backend.get_result(message, block=True, timeout=100)
    assert clock.sleeps == [pytest.approx(0.1)]
    pool.getconn.assert_called_once_with(timeout=pytest.approx(0.1))
    pool.putconn.assert_not_called()


def test_reconnect_uses_remaining_acquisition_budget(setup, monkeypatch):
    clock, pool, backend, message, cursor = setup
    monkeypatch.setattr(backend._get_result.retry, "wait", lambda state: 0.2)
    calls = []

    def execute(*args):
        calls.append(args)
        if len(calls) == 1:
            clock.value += 0.3
            raise OperationalError("disconnected")

    cursor.execute.side_effect = execute
    cursor.fetchone.return_value = ({"ok": True}, "done")
    monkeypatch.setattr(backend, "unwrap_result", lambda value: value)
    assert backend.get_result(message, block=True, timeout=1000) == {"ok": True}
    assert [call.kwargs["timeout"] for call in pool.getconn.call_args_list] == [1, pytest.approx(0.5)]
    assert pool.putconn.call_count == 2


@pytest.mark.parametrize("timeout", [0, -1])
def test_nonpositive_timeout_never_acquires_connection(setup, timeout):
    _, pool, backend, message, _ = setup
    with pytest.raises(ResultTimeout, match=message.message_id):
        backend.get_result(message, block=True, timeout=timeout)
    pool.getconn.assert_not_called()


def test_expired_acquisition_returns_connection_without_query(setup):
    clock, pool, backend, message, cursor = setup
    connection = Mock()

    def acquire(**kwargs):
        clock.value += 1
        return connection

    pool.getconn.side_effect = acquire
    with pytest.raises(ResultTimeout):
        backend.get_result(message, block=True, timeout=100)
    pool.putconn.assert_called_once_with(connection)
    cursor.execute.assert_not_called()


def test_pool_timeout_becomes_safe_result_timeout(setup):
    _, pool, backend, message, _ = setup
    pool.getconn.side_effect = PoolTimeout("private DSN")
    with pytest.raises(ResultTimeout) as error:
        backend.get_result(message, block=True, timeout=100)
    assert error.value.args == (message.message_id,)
    assert error.value.__suppress_context__
    pool.getconn.assert_called_once()


def test_cancellation_remains_terminal(setup):
    _, pool, backend, message, cursor = setup
    cursor.fetchone.return_value = (None, "cancelled")
    with pytest.raises(ResultCancelled):
        backend.get_result(message, block=True, timeout=100)
    assert pool.putconn.call_count == 1


def test_default_timeout_keeps_five_minute_budget(setup):
    _, pool, backend, message, cursor = setup
    cursor.fetchone.return_value = ("result", "done")
    backend.unwrap_result = lambda value: value
    assert backend.get_result(message, block=True) == "result"
    pool.getconn.assert_called_once_with(timeout=300)


def test_query_completion_after_deadline_does_not_return_late_result(setup):
    clock, pool, backend, message, cursor = setup

    def execute(*args):
        clock.value += 1

    cursor.execute.side_effect = execute
    cursor.fetchone.return_value = ("late", "done")
    with pytest.raises(ResultTimeout):
        backend.get_result(message, block=True, timeout=100)
    assert pool.putconn.call_count == 1


def test_backoff_rechecks_budget_after_logging_hook(setup, monkeypatch):
    clock, pool, backend, message, _ = setup
    pool.getconn.side_effect = OperationalError("offline")
    monkeypatch.setattr(backend._get_result.retry, "wait", lambda state: 30)

    def slow_hook(state):
        clock.value += 0.2

    monkeypatch.setattr(backend._get_result.retry, "before_sleep", slow_hook)
    with pytest.raises(ResultTimeout):
        backend.get_result(message, block=True, timeout=100)
    assert clock.sleeps == []
    pool.getconn.assert_called_once()


def test_repeated_disconnects_do_not_restart_budget(setup, monkeypatch):
    clock, pool, backend, message, cursor = setup
    monkeypatch.setattr(backend._get_result.retry, "wait", lambda state: 0.03)

    def disconnect(*args):
        clock.value += 0.02
        raise OperationalError("lost LISTEN connection")

    cursor.execute.side_effect = disconnect
    with pytest.raises(ResultTimeout):
        backend.get_result(message, block=True, timeout=80)
    assert clock.value == pytest.approx(0.08)
    assert clock.sleeps == pytest.approx([0.03, 0.01])
    assert [c.kwargs["timeout"] for c in pool.getconn.call_args_list] == pytest.approx([0.08, 0.03])
    assert pool.putconn.call_count == 2


def test_connection_attempt_limit_is_preserved(setup, monkeypatch):
    _, pool, backend, message, _ = setup
    pool.getconn.side_effect = OperationalError("offline")
    monkeypatch.setattr(backend._get_result.retry, "wait", lambda state: 0)
    with pytest.raises(OperationalError, match="offline"):
        backend.get_result(message, block=True, timeout=10000)
    assert pool.getconn.call_count == 10
    pool.putconn.assert_not_called()
