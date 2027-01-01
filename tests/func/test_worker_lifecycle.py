"""Native supervisor signals preserve active work and release owned resources."""

import os
import re
import signal
import time
from pathlib import Path
from subprocess import TimeoutExpired
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from dramatiq import Message
from psycopg import sql

from iddqueue import PostgresBroker, generate_init_sql
from iddqueue.broker import message_lock

from .conftest import WorkerManager

pytestmark = pytest.mark.skipif(os.name != "posix", reason="Native Unix supervisor signals")


def wait_for(read, predicate=bool, *, timeout=10):
    deadline = time.monotonic() + timeout
    while True:
        value = read()
        if predicate(value):
            return value
        if time.monotonic() >= deadline:
            pytest.fail(f"Lifecycle condition was not reached: {value!r}")
        time.sleep(0.02)


def group_exists(pgid):
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    return True


def cleanup_worker(worker):
    if not hasattr(worker, "proc"):
        if hasattr(worker, "logfo"):
            worker.logfo.close()
        return
    proc = worker.proc
    try:
        if proc.poll() is None:
            proc.terminate()
        try:
            proc.wait(timeout=15)
        except TimeoutExpired:
            pass
        # A dead supervisor can still leave live children in its process group.
        if group_exists(proc.pid):
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait(timeout=5)
        wait_for(lambda: group_exists(proc.pid), lambda exists: not exists, timeout=5)
    finally:
        if proc.poll() is not None:
            worker.stop()
        else:
            worker.logfo.close()


@pytest.fixture
def lifecycle(tmp_path):
    token = uuid4().hex
    schema = "lifecycle_" + token[:12]
    queue = "lifecycle-" + token[:12]
    application = "iddqueue-lifecycle-" + token
    # Two-int gates occupy a different lock keyspace from bigint message locks.
    gate = (71129, int(token[:7], 16))
    controller = psycopg.connect("", autocommit=True)
    broker = PostgresBroker(schema=schema)
    worker = WorkerManager(
        module="tests.func.lifecycle_actors:broker", queues=[queue],
        processes=1, threads=1, logfilename=tmp_path / "worker.log",
        env=dict(os.environ, IDDQUEUE_LIFECYCLE_SCHEMA=schema,
                 IDDQUEUE_LIFECYCLE_QUEUE=queue, IDDQUEUE_LIFECYCLE_APPLICATION=application),
    )
    area = SimpleNamespace(controller=controller, broker=broker, worker=worker,
                           schema=schema, queue=queue, application=application,
                           gate=gate, messages=[])
    try:
        controller.execute(generate_init_sql(schema))
        controller.execute(sql.SQL("CREATE TABLE {} (marker uuid PRIMARY KEY, pid integer NOT NULL)").format(
            sql.Identifier(schema, "lifecycle_started")))
        controller.execute("SELECT pg_advisory_lock(%s, %s)", gate)
        worker.start()
        yield area
    finally:
        # Release the actor before any shutdown wait, including failed assertions.
        controller.close()
        try:
            cleanup_worker(worker)
        finally:
            broker.close()
            with psycopg.connect("", autocommit=True) as conn:
                conn.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema)))


def publish(area, *, blocked=False):
    message = Message(area.queue, "lifecycle_probe", (), {}, {})
    message = message.copy(args=(message.message_id, area.gate if blocked else None))
    area.messages.append(message)
    return area.broker.enqueue(message)


def started_pid(area, message):
    row = wait_for(lambda: area.controller.execute(
        sql.SQL("SELECT pid FROM {} WHERE marker = %s").format(
            sql.Identifier(area.schema, "lifecycle_started")), (message.message_id,)).fetchone())
    return row[0]


def wait_for_shutdown_handler(area, pid):
    pattern = re.compile(rf"\[PID {pid}\].*Stopping worker process")
    wait_for(lambda: Path(area.worker.logfilename).read_text(), lambda log: pattern.search(log) is not None)


def release_gate(area):
    assert area.controller.execute("SELECT pg_advisory_unlock(%s, %s)", area.gate).fetchone() == (True,)


def result(area, message):
    value = message.get_result(backend=area.broker.backend, block=True, timeout=10000)
    assert value["marker"] == message.message_id
    return value["pid"]


def worker_sessions(area):
    return {row[0] for row in area.controller.execute(
        "SELECT pid FROM pg_stat_activity WHERE application_name = %s", (area.application,))}


def assert_clean_exit(area):
    assert area.worker.proc.wait(timeout=15) == 0
    wait_for(lambda: worker_sessions(area), lambda sessions: not sessions)
    wait_for(lambda: group_exists(area.worker.proc.pid), lambda exists: not exists)
    for message in area.messages:
        assert area.controller.execute(
            sql.SQL("SELECT state::text FROM {} WHERE message_id = %s").format(
                sql.Identifier(area.schema, "queue")), (message.message_id,)).fetchone() == ("done",)
        lock = message_lock(message, schema=area.schema)
        assert area.controller.execute("SELECT pg_try_advisory_lock(%s)", (lock,)).fetchone() == (True,)
        assert area.controller.execute("SELECT pg_advisory_unlock(%s)", (lock,)).fetchone() == (True,)


@pytest.mark.timeout(60)
def test_sigterm_finishes_active_work(lifecycle):
    area = lifecycle
    active = publish(area, blocked=True)
    pid = started_pid(area, active)

    area.worker.proc.terminate()
    wait_for_shutdown_handler(area, pid)
    release_gate(area)

    assert result(area, active) == pid
    assert_clean_exit(area)


@pytest.mark.skipif(not hasattr(signal, "SIGHUP"), reason="SIGHUP is unavailable")
@pytest.mark.timeout(75)
def test_sighup_preserves_prefetched_work_and_reloads_worker(lifecycle):
    area = lifecycle
    active = publish(area, blocked=True)
    old_pid = started_pid(area, active)
    backlog = publish(area)
    wait_for(lambda: area.controller.execute(
        sql.SQL("SELECT state::text FROM {} WHERE message_id = %s").format(
            sql.Identifier(area.schema, "queue")), (backlog.message_id,)).fetchone(),
        lambda row: row == ("consumed",))
    old_sessions = worker_sessions(area)
    assert old_sessions

    area.worker.proc.send_signal(signal.SIGHUP)
    wait_for_shutdown_handler(area, old_pid)
    release_gate(area)

    assert result(area, active) == old_pid
    result(area, backlog)
    ready = re.compile(r"\[PID (\d+)\].*Worker process is ready")
    new_pids = wait_for(lambda: set(map(int, ready.findall(Path(area.worker.logfilename).read_text()))) - {old_pid})
    assert len(new_pids) == 1 and area.worker.proc.poll() is None
    after_reload = publish(area)
    assert result(area, after_reload) in new_pids
    wait_for(lambda: worker_sessions(area) & old_sessions, lambda sessions: not sessions)

    area.worker.proc.terminate()
    assert_clean_exit(area)
