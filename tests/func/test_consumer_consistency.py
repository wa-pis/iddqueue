import json
from uuid import UUID, uuid4

import psycopg
import pytest
from dramatiq import Message
from psycopg import Notify, sql

from iddqueue import PostgresBroker, generate_init_sql
from iddqueue.broker import message_lock


@pytest.fixture
def area():
    schema = "consumer_" + uuid4().hex[:10]
    with psycopg.connect("", autocommit=True) as conn:
        conn.execute(generate_init_sql(schema))
    broker = PostgresBroker(schema=schema, results=False, middleware=[])
    consumers = []
    def consumer(queue="jobs"):
        c = broker.consume(queue, prefetch=10, timeout=10)
        c.get_listen_conn()
        consumers.append(c)
        return c
    try:
        yield broker, consumer
    finally:
        for c in consumers:
            c.close()
        broker.close()
        with psycopg.connect("", autocommit=True) as conn:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def hint(message, full=True):
    return Notify(pid=0, channel="unused", payload=message.encode().decode() if full else
                  json.dumps({"message_id": message.message_id}))


def task(queue="jobs"):
    return Message(queue, "unused", (), {"value": "old"}, {})


@pytest.mark.parametrize("queue", ["jobs", "jobs.DQ"])
def test_actual_pending_scan_is_minimal_and_isolated(area, queue):
    broker, _ = area
    schema, prefix = broker.queries.schema, "scan_"
    with psycopg.connect("", autocommit=True) as conn:
        conn.execute(generate_init_sql(schema, prefix))
    scoped = PostgresBroker(schema=schema, prefix=prefix, results=False, middleware=[])
    owner = scoped.consume(queue, timeout=10)
    reader = scoped.consume(queue, prefetch=10, timeout=10)
    try:
        delay = 60000 if queue.endswith(".DQ") else None
        queued = scoped.enqueue(task().copy(message_id=str(uuid4()).upper(),
                                            kwargs={"value": "ж" * 10000}), delay=delay)
        abandoned = scoped.enqueue(task().copy(args=("abandoned",)), delay=delay)
        assert owner.consume_one(abandoned).message_id == abandoned.message_id
        owner.close()
        # Identical ID in another prefix and a different queue must stay outside the scan.
        broker.enqueue(queued.copy(kwargs={"value": "other namespace"}))
        scoped.enqueue(task("other"))

        pending = reader.fetch_pending_notifies()

        assert len(pending) == 2
        payloads = [json.loads(notify.payload) for notify in pending]
        assert all(set(payload) == {"message_id"} for payload in payloads)
        assert {payload["message_id"] for payload in payloads} == {
            str(UUID(message.message_id))
            for message in (queued, abandoned)
        }
        assert all(n.pid == 0 and n.channel == scoped.queries.channel(queue, "enqueue") for n in pending)
        reader.notifies = pending
        claimed = [next(reader), next(reader)]
        assert {message.message_id for message in claimed} == {queued.message_id, abandoned.message_id}
        expected = {message.message_id: message for message in (queued, abandoned)}
        for message in claimed:
            assert message.args == expected[message.message_id].args
            assert message.kwargs == expected[message.message_id].kwargs
            assert message.options == expected[message.message_id].options
            reader.ack(message)
        reader.purge_locks()
    finally:
        owner.close()
        reader.close()
        scoped.close()


def test_actual_pending_scan_claims_updated_payload(area):
    broker, consumer = area
    c = consumer()
    old = broker.enqueue(task().copy(args=("old",)))
    c.notifies = c.fetch_pending_notifies()
    updated = old.copy(actor_name="updated", args=("new",), kwargs={"value": "ж" * 10000},
                       options={"retries": 2, "custom": {"fresh": True}})
    broker.enqueue(updated)

    claimed = next(c)

    assert claimed.message_id == updated.message_id and claimed.actor_name == updated.actor_name
    assert claimed.args == updated.args and claimed.kwargs == updated.kwargs
    assert claimed.options == updated.options


@pytest.mark.parametrize("deleted", [False, True])
def test_actual_pending_scan_skips_invalidated_rows(area, deleted):
    broker, consumer = area
    c = consumer()
    obsolete, valid = broker.enqueue(task()), broker.enqueue(task())
    pending = c.fetch_pending_notifies()
    c.notifies = sorted(pending, key=lambda n: json.loads(n.payload)["message_id"] != obsolete.message_id)
    if deleted:
        with psycopg.connect("", autocommit=True) as conn:
            conn.execute(sql.SQL("DELETE FROM {} WHERE message_id = %s").format(
                sql.Identifier(broker.queries.schema, "queue")), (obsolete.message_id,))
    else:
        assert broker.cancel(obsolete.message_id)["status"] == "cancelled"

    assert next(c).message_id == valid.message_id

    with psycopg.connect("", autocommit=True) as observer:
        assert observer.execute("SELECT pg_try_advisory_lock(%s)",
                                (message_lock(obsolete, schema=broker.queries.schema),)).fetchone()[0]


@pytest.mark.parametrize("queue", ["jobs", "jobs.DQ"])
def test_listener_reconnect_scans_gap_and_preserves_active_lock(area, queue, monkeypatch):
    broker, consumer = area
    monkeypatch.setattr("iddqueue.broker.randint", lambda *args: 1)
    c = consumer(queue)
    active = task(queue)
    broker.enqueue(active)
    c.notifies = [hint(active, full=False)]
    assert next(c).message_id == active.message_id
    consume_conn = c._consume_conn
    consume_pid = consume_conn.info.backend_pid
    listener = c._listen_conn

    with psycopg.connect("", autocommit=True) as controller:
        assert controller.execute("SELECT pg_terminate_backend(%s)",
                                  (listener.info.backend_pid,)).fetchone() == (True,)
    # Confirm the listener has died before enqueueing into the notification gap.
    with pytest.raises(psycopg.OperationalError):
        listener.execute("SELECT 1")
    gap = task(queue)
    broker.enqueue(gap)

    got = next(c)

    assert got is not None, "Listener recovery missed the message published during the outage"
    assert got.message_id == gap.message_id and got.queue_name == queue
    assert c._listen_conn is not listener
    assert c._consume_conn is consume_conn and consume_conn.info.backend_pid == consume_pid
    assert c.in_processing == {active.message_id, gap.message_id}
    with psycopg.connect("", autocommit=True) as observer:
        assert not observer.execute("SELECT pg_try_advisory_lock(%s)",
                                    (message_lock(active, schema=broker.queries.schema),)).fetchone()[0]


def test_stale_payload(area):
    broker, consumer = area
    c = consumer()
    old = task()
    broker.enqueue(old)
    updated = old.copy(actor_name="updated", kwargs={"value": "new"}, options={"retries": 2})
    broker.enqueue(updated)
    c.notifies = [hint(old)]
    got = next(c)
    assert got.kwargs == updated.kwargs
    assert got.actor_name == "updated" and got.options["retries"] == 2


def test_moved_delay_hint(area):
    broker, consumer = area
    normal, delayed = consumer(), consumer("jobs.DQ")
    message = task()
    broker.enqueue(message)
    due = broker.enqueue(message, delay=60000)
    normal.notifies = [hint(message)]
    assert next(normal) is None
    delayed.notifies = [hint(message, full=False)]
    got = next(delayed)
    assert got.queue_name == "jobs.DQ" and got.options["eta"] == due.options["eta"]


@pytest.mark.parametrize("state", [None, "done", "rejected", "cancelled"])
def test_obsolete_hint_continues(area, state):
    broker, consumer = area
    c = consumer()
    old, valid = task().copy(kwargs={"value": "x" * 9000}), task()
    broker.enqueue(old)
    with psycopg.connect("", autocommit=True) as conn:
        table = sql.Identifier(broker.queries.schema, "queue")
        query = sql.SQL("DELETE FROM {} WHERE message_id=%s") if state is None else sql.SQL(
            "UPDATE {} SET state=%s WHERE message_id=%s")
        conn.execute(query.format(table), (old.message_id,) if state is None else (state, old.message_id))
    broker.enqueue(valid)
    c.notifies = [hint(old, full=False), hint(valid)]
    assert next(c).message_id == valid.message_id
    with psycopg.connect("", autocommit=True) as conn:
        assert conn.execute("SELECT pg_try_advisory_lock(%s)",
                            (message_lock(old, schema=broker.queries.schema),)).fetchone()[0]


@pytest.mark.parametrize("reject", [False, True])
@pytest.mark.parametrize("saturated", [False, True])
def test_completed_locks_release_with_backlog(area, reject, saturated):
    broker, consumer = area
    c = consumer()
    one, two = task(), task()
    broker.enqueue(one)
    c.notifies = [hint(one)]
    claimed = next(c)
    (c.nack if reject else c.ack)(claimed)
    broker.enqueue(two)
    c.notifies = [hint(two)]
    if saturated:
        c.prefetch = 0
    got = next(c)
    assert got is None if saturated else got.message_id == two.message_id
    assert c.unlock_q.empty()
    with psycopg.connect("", autocommit=True) as conn:
        assert conn.execute("SELECT pg_try_advisory_lock(%s)",
                            (message_lock(one, schema=broker.queries.schema),)).fetchone()[0]


@pytest.mark.parametrize("payload", ["{", "null", "[]", "1", '"hint"', "{}",
                                     '{"message_id":null}', '{"message_id":1}',
                                     '{"message_id":[]}', '{"message_id":"invalid"}',
                                     '{"scan":"true"}'])
def test_malformed_notifications_preserve_sessions_and_locks(area, payload, monkeypatch):
    broker, consumer = area
    c = consumer()
    one, two = task(), task()
    broker.enqueue(one)
    c.notifies = [hint(one)]
    assert next(c).message_id == one.message_id
    sessions = c._listen_conn, c._consume_conn
    role = "sender_" + uuid4().hex[:10]
    with psycopg.connect("", autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE ROLE {} NOLOGIN").format(sql.Identifier(role)))
        try:
            with psycopg.connect("", autocommit=True) as sender:
                sender.execute(sql.SQL("SET ROLE {}").format(sql.Identifier(role)))
                assert not sender.execute("SELECT has_schema_privilege(current_user, %s, 'USAGE')",
                                          (broker.queries.schema,)).fetchone()[0]
                sender.execute("SELECT pg_notify(%s, %s)",
                               (broker.queries.channel("jobs", "enqueue"), payload))
            c.poll_for_notify()
            assert any(n.payload == payload for n in c.notifies)
            # Force legitimate control through a full hint, not periodic scanning.
            monkeypatch.setattr("iddqueue.broker.randint", lambda *args: 1)
            broker.enqueue(two)
            c.notifies.append(hint(two))
            assert next(c).message_id == two.message_id
            assert (c._listen_conn, c._consume_conn) == sessions
            assert not admin.execute("SELECT pg_try_advisory_lock(%s)",
                                    (message_lock(one, schema=broker.queries.schema),)).fetchone()[0]
        finally:
            admin.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(role)))


@pytest.mark.parametrize("alternate_durable", [False, True])
def test_scan_and_alternate_uuid_hints(area, alternate_durable):
    broker, consumer = area
    c = consumer()
    one, two = task(), task()
    if alternate_durable:
        one = one.copy(message_id=one.message_id.upper())
    broker.enqueue(one)
    c.notifies = [Notify(pid=0, channel="unused", payload=json.dumps(
        {"message_id": "{" + one.message_id.upper() + "}"}))]
    assert next(c).message_id == one.message_id
    broker.enqueue(two)
    c.notifies = [Notify(pid=0, channel="unused", payload='{"scan":true}')]
    assert next(c).message_id == two.message_id
    with psycopg.connect("", autocommit=True) as conn:
        assert not conn.execute("SELECT pg_try_advisory_lock(%s)",
                                (message_lock(one, schema=broker.queries.schema),)).fetchone()[0]

    c.notifies = [hint(one, full=False)]
    assert next(c) is None
    c.ack(one)
    c.purge_locks()
    with psycopg.connect("", autocommit=True) as conn:
        assert conn.execute("SELECT pg_try_advisory_lock(%s)",
                            (message_lock(one, schema=broker.queries.schema),)).fetchone()[0]


@pytest.mark.parametrize("reject", [False, True])
def test_claim_lock_acquired_once_with_sequential_scan(area, reject):
    broker, consumer = area
    c = consumer()
    for _ in range(50):
        broker.enqueue(task("other"))
    message = task()
    broker.enqueue(message)
    conn = c.get_consume_conn()
    conn.execute("SET enable_indexscan=off")
    conn.execute("SET enable_bitmapscan=off")
    plan = conn.execute("EXPLAIN " + c.queries.CONSUME_ONE,
                        (message.message_id, message.queue_name,
                         message_lock(message, schema=broker.queries.schema))).fetchall()
    assert any("Seq Scan" in row[0] for row in plan)
    c.notifies = [hint(message)]
    claimed = next(c)
    assert claimed.message_id == message.message_id
    (c.nack if reject else c.ack)(claimed)
    c.purge_locks()
    with psycopg.connect("", autocommit=True) as observer:
        assert observer.execute("SELECT pg_try_advisory_lock(%s)",
                                (message_lock(message, schema=broker.queries.schema),)).fetchone()[0]
