"""The causal benchmark keeps guards, pairing and measurement windows explicit."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID

import pytest
from dramatiq import Message, MessageProxy


@pytest.fixture
def control(monkeypatch):
    scripts = Path(__file__).resolve().parents[2] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    spec = importlib.util.spec_from_file_location("claim_ack_benchmark", scripts / "benchmark_claim_ack.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setenv("IDDQUEUE_TEST_DATABASE", "dedicated")
    monkeypatch.setenv("PGHOST", "test.invalid")
    monkeypatch.setenv("PGDATABASE", "test")
    return module


@pytest.mark.parametrize("entry", ["benchmark", "child"])
@pytest.mark.parametrize("variable,value", [
    ("IDDQUEUE_TEST_DATABASE", "yes"), ("PGHOST", " "), ("PGDATABASE", None),
])
def test_missing_opt_in_prevents_every_connection(control, monkeypatch, entry, variable, value):
    if value is None:
        monkeypatch.delenv(variable)
    else:
        monkeypatch.setenv(variable, value)
    connect = Mock(side_effect=AssertionError("Database connection must not be attempted"))
    monkeypatch.setattr(control.psycopg, "connect", connect)
    with pytest.raises(RuntimeError, match="dedicated"):
        if entry == "benchmark":
            control.benchmark(SimpleNamespace())
        else:
            control.child("iddqueue_startup_" + "a" * 32, "id", "raw", 1000, 256)
    connect.assert_not_called()


def test_sequence_digest_preserves_order_and_rejects_missing_ids(control):
    assert control.validate_sequence([1, 2, 3], 3) != control.validate_sequence([3, 2, 1], 3)
    for sequence in ([1, 2], [1, 2, 2], [1, 2, 4]):
        with pytest.raises(ValueError, match="every fixture ID exactly once"):
            control.validate_sequence(sequence, 3)


def paired_samples():
    samples = []
    for pair, (full, identifier) in enumerate([(100, 200), (1000, 500), (200, 800)]):
        for mode, rate in [("full", full), ("id", identifier)]:
            samples.append(dict(condition="raw", mode=mode, warmup=False, pair=pair,
                                scan_order_sha256="same order", claimed_ids=[1, 2, 3],
                                block499_per_second=rate, block500_per_second=rate,
                                total_per_second=rate))
    for mode, rate in [("full", 1e9), ("id", 1e-9)]:
        samples.append(dict(condition="raw", mode=mode, warmup=True, pair=-1,
                            scan_order_sha256="same order", claimed_ids=[1, 2, 3],
                            block499_per_second=rate, block500_per_second=rate,
                            total_per_second=rate))
    return samples


def test_paired_effect_is_not_ratio_of_unpaired_medians(control):
    result = control.summaries(paired_samples()[::-1])["raw"]
    for metric in ("block499_per_second", "block500_per_second", "total_per_second"):
        assert result[metric]["paired_id_over_full"]["median"] == 2
        assert sorted(result[metric]["paired_id_over_full"]["values"]) == [0.5, 2, 4]
        assert result[metric]["ratio_of_medians"] == 2.5
        assert result[metric]["modes"]["full"]["median"] == 200
        assert result[metric]["modes"]["id"]["median"] == 500


@pytest.mark.parametrize("fault", ["missing", "duplicate", "claim order", "scan order"])
def test_incomparable_samples_cannot_produce_a_paired_summary(control, fault):
    samples = paired_samples()
    if fault == "missing":
        samples.pop(1)
    elif fault == "duplicate":
        samples.append(samples[0].copy())
    elif fault == "claim order":
        samples[0]["claimed_ids"] = [3, 2, 1]
    else:
        samples[0]["scan_order_sha256"] = "another order"
    with pytest.raises(ValueError, match="Missing pair|Duplicate mode|different scan or claim order"):
        control.summaries(samples)


@pytest.mark.parametrize("condition,warm", [("raw", False), ("raw-warm", True),
                                           ("checkpoint", False), ("warm", True), ("idle", False)])
@pytest.mark.parametrize("diagnostics", [False, True])
def test_child_separates_preparation_and_observation_from_timed_blocks(
        control, monkeypatch, condition, warm, diagnostics):
    connection = Mock()
    context = Mock()
    context.__enter__ = Mock(return_value=connection)
    context.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(control.psycopg, "connect", Mock(return_value=context))
    monkeypatch.setattr(control, "require_statistics", Mock(return_value={}))
    monkeypatch.setattr(control.startup, "owned", Mock())
    monkeypatch.setattr(control.startup, "peak", Mock(return_value={"mib": 1}))

    class Consumer:
        def __init__(self):
            self.notifies = [SimpleNamespace(payload=json.dumps({"message_id": str(UUID(int=value))}))
                             for value in range(1, 1001)]
            self.acks = []
            self._listen_conn = self._consume_conn = connection

        def __next__(self):
            value = control.identifier(self.notifies.pop(0).payload)
            message = Message(control.startup.QUEUE, "benchmark_noop", ("x" * 256,), {}, {},
                              message_id=str(UUID(int=value)))
            return MessageProxy(message)

        def ack(self, message):
            self.acks.append(int(UUID(message.message_id)))

        def close(self):
            pass

    consumer = Consumer()
    broker = Mock(queries=SimpleNamespace())
    broker.consume.return_value = consumer
    broker.pool.getconn.return_value = connection
    monkeypatch.setattr(control, "PostgresBroker", Mock(return_value=broker))
    observations, observation_clocks, rss_observations, sleeps, preparation_clocks, clocks = [], [], [], [], [], {}

    def mark():
        tick = len(clocks) + 1
        clocks[tick] = len(consumer.acks)
        return dict(wall_ns=tick, monotonic_ns=tick)

    def snapshot(*args):
        observations.append(len(consumer.acks))
        observation_clocks.append(len(clocks))
        assert diagnostics or len(consumer.acks) == 1000
        return {}

    def current_rss():
        rss_observations.append(len(consumer.acks))
        assert diagnostics or len(consumer.acks) == 1000
        return {"mib": 1}

    def warm_targets(conn, schema, identifiers):
        assert conn is connection and consumer.acks == [1]
        assert identifiers == list(range(2, 1001))
        preparation_clocks.append(len(clocks))
        return dict(rows=999, payload_text_bytes=999 * 256)

    def sleep(duration):
        sleeps.append((len(consumer.acks), duration))
        preparation_clocks.append(len(clocks))

    warmer = Mock(side_effect=warm_targets)
    monkeypatch.setattr(control, "mark", mark)
    monkeypatch.setattr(control, "snapshot", snapshot)
    monkeypatch.setattr(control.startup, "current_rss", current_rss)
    monkeypatch.setattr(control, "warm_targets", warmer)
    monkeypatch.setattr(control.time, "sleep", sleep)
    result = control.child("iddqueue_startup_" + "a" * 32, "id", condition, 1000, 256, diagnostics)

    assert consumer.acks == list(range(1, 1001))
    assert warmer.call_count == int(warm)
    assert sleeps == ([(1, 1.0)] if condition == "idle" else [])
    phases = result["phases"]
    for label, completed in [("first_start", 0), ("first_end", 0), ("first_ack_end", 1),
                             ("preparation_start", 1), ("preparation_end", 1),
                             ("block499_start", 1), ("block499_end", 500),
                             ("block500_start", 500), ("block500_end", 1000)]:
        assert clocks[phases[label]["monotonic_ns"]] == completed
    assert all(phases["preparation_start"]["monotonic_ns"] <= clock < phases["preparation_end"]["monotonic_ns"]
               for clock in preparation_clocks)
    if diagnostics:
        assert observations == [1, 1, 500, 1000]
        assert observation_clocks == [phases[label]["monotonic_ns"] for label in (
            "first_ack_end", "preparation_end", "block499_end", "block500_end")]
        assert rss_observations == [1]
    else:
        assert not observations and not rss_observations


def test_statistics_prerequisite_failure_precedes_schema_mutation(control, monkeypatch, tmp_path):
    connection = Mock()
    context = Mock()
    context.__enter__ = Mock(return_value=connection)
    context.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(control.psycopg, "connect", Mock(return_value=context))
    monkeypatch.setattr(control, "require_statistics", Mock(side_effect=RuntimeError("statistics unavailable")))
    args = SimpleNamespace(output=str(tmp_path / "report.json"), pairs=1, diagnostics=False,
                           reverse_order=False, smoke=True, condition=None, sample_timeout=120)
    with pytest.raises(RuntimeError, match="statistics unavailable"):
        control.benchmark(args)
    connection.execute.assert_not_called()


def statistics_connections(control, events):
    connections = []
    for pid in range(101, 105):
        connection = SimpleNamespace(info=SimpleNamespace(
            backend_pid=pid, transaction_status=control.TransactionStatus.IDLE))

        def execute(query, parameters=None, connection=connection):
            if query == "SELECT pg_stat_force_next_flush()":
                events.append((connection.info.backend_pid, "flush"))
            elif query == "SELECT pg_stat_clear_snapshot()":
                events.append((connection.info.backend_pid, "clear"))
            else:
                events.append((connection.info.backend_pid, "read"))
            value = "0/ABC" if query == "SELECT pg_current_wal_insert_lsn()::text" else []
            return SimpleNamespace(fetchone=lambda: (value,))

        connection.execute = Mock(side_effect=execute)
        connections.append(connection)
    return connections


def test_snapshot_flushes_each_own_backend_before_observer_reads(control):
    events = []
    observer, listener, consumer, ack = statistics_connections(control, events)
    result = control.snapshot(observer, [listener, consumer, ack, consumer])
    assert events[:5] == [(101, "flush"), (102, "flush"), (103, "flush"), (104, "flush"), (101, "clear")]
    assert all(pid == 101 for pid, operation in events[5:] if operation == "read")
    assert set(result["counters"]["backends"]) == {"101", "102", "103", "104"}
    for connection in (observer, listener, consumer, ack):
        calls = [call for call in connection.execute.call_args_list
                 if call.args[0] == "SELECT pg_stat_force_next_flush()"]
        assert len(calls) == 1
        assert connection.info.transaction_status == control.TransactionStatus.IDLE


@pytest.mark.parametrize("nonidle", range(4), ids=["observer", "listen", "consume", "ack"])
def test_snapshot_refuses_query_on_a_connection_with_open_transaction(control, nonidle):
    events = []
    connections = statistics_connections(control, events)
    connections[nonidle].info.transaction_status = control.TransactionStatus.INTRANS
    with pytest.raises(RuntimeError, match="requires idle measurement connections"):
        control.snapshot(connections[0], connections[1:])
    connections[nonidle].execute.assert_not_called()
    assert all(operation == "flush" for _, operation in events)


def test_snapshot_requires_flush_transaction_to_finish_before_observation(control):
    events = []
    observer, listener, consumer, ack = statistics_connections(control, events)

    def leave_transaction_open(query):
        assert query == "SELECT pg_stat_force_next_flush()"
        ack.info.transaction_status = control.TransactionStatus.INTRANS

    ack.execute.side_effect = leave_transaction_open
    with pytest.raises(RuntimeError, match="must finish its transaction"):
        control.snapshot(observer, [listener, consumer, ack])
    assert all(operation == "flush" for _, operation in events)
