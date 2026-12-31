from uuid import uuid4

import pytest


@pytest.fixture
def polling_consumer(mocker):
    from iddqueue.broker import PostgresConsumer

    consumer = PostgresConsumer(pool=mocker.Mock(), queue_name="jobs", prefetch=1, timeout=250)
    consumer._listen_conn = mocker.sentinel.listener
    get_listener = mocker.patch.object(consumer, "get_listen_conn", return_value=consumer._listen_conn)

    def connect():
        consumer._listen_conn = get_listener.return_value
        return consumer._listen_conn

    get_listener.side_effect = connect
    mocker.patch.object(consumer, "fetch_pending_notifies", return_value=[])
    wait = mocker.patch("iddqueue.broker.wait_for_notifies", return_value=[])
    return consumer, wait


def test_steady_listener_waits_without_queue_scan(polling_consumer, mocker):
    consumer, wait = polling_consumer
    listener = consumer._listen_conn
    wait.return_value = [mocker.sentinel.hint]

    consumer.poll_for_notify()

    consumer.fetch_pending_notifies.assert_not_called()
    wait.assert_called_once_with(listener, consumer.timeout)
    assert consumer.notifies == [mocker.sentinel.hint]


def test_replaced_listener_scans_without_waiting_when_pending(polling_consumer, mocker):
    consumer, wait = polling_consumer
    consumer.get_listen_conn.return_value = mocker.sentinel.replacement
    consumer.fetch_pending_notifies.return_value = [mocker.sentinel.pending]

    consumer.poll_for_notify()

    consumer.fetch_pending_notifies.assert_called_once_with()
    wait.assert_not_called()
    assert consumer.notifies == [mocker.sentinel.pending]


def test_replaced_listener_waits_when_queue_scan_is_empty(polling_consumer, mocker):
    consumer, wait = polling_consumer
    consumer.get_listen_conn.return_value = mocker.sentinel.replacement
    wait.return_value = [mocker.sentinel.hint]

    consumer.poll_for_notify()

    consumer.fetch_pending_notifies.assert_called_once_with()
    wait.assert_called_once_with(mocker.sentinel.replacement, consumer.timeout)
    assert consumer.notifies == [mocker.sentinel.hint]


def test_empty_queue_scan_waits_on_listener_replaced_during_scan(polling_consumer, mocker):
    consumer, wait = polling_consumer
    consumer.get_listen_conn.return_value = mocker.sentinel.replacement

    def scan():
        consumer._listen_conn = mocker.sentinel.second_replacement
        return []

    consumer.fetch_pending_notifies.side_effect = scan

    consumer.poll_for_notify()

    consumer.fetch_pending_notifies.assert_called_once_with()
    wait.assert_called_once_with(mocker.sentinel.second_replacement, consumer.timeout)


def test_message_lock(monkeypatch, mocker):
    from iddqueue.broker import message_lock

    for _ in range(20):
        message = mocker.Mock(message_id=uuid4(), queue_name="default")
        assert message_lock(message).bit_length() <= 64

    class MockSha256:
        value = None

        def __init__(self, value):
            pass

        def hexdigest(self):
            return self.value

    monkeypatch.setattr("iddqueue.broker.sha256", MockSha256)
    MockSha256.value = "0" * 64
    message = mocker.Mock(message_id=uuid4(), queue_name="default")
    assert message_lock(message) == -(2**63)
    MockSha256.value = "f" * 64
    assert message_lock(message) == 2**63 - 1


def test_broker_schema_isolation():
    from iddqueue import PostgresBroker

    first = PostgresBroker(schema="first", prefix="one_")
    second = PostgresBroker(schema="second", prefix="two_")
    try:
        assert '"first"."one_queue"' in first.queries.ENQUEUE
        assert '"second"."two_queue"' in second.queries.ENQUEUE
        assert '"first"."one_queue"' in first.backend.queries.GET
        assert '"second"."two_queue"' in second.backend.queries.GET
    finally:
        first.close()
        second.close()
