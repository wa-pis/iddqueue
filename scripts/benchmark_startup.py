"""Opt-in, warm-cache consumer scan A/B on an owned disposable namespace."""

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
from dramatiq import MessageProxy
from psycopg import sql
from psycopg.conninfo import make_conninfo

from iddqueue import PostgresBroker, generate_init_sql
from iddqueue.broker import QUERIES
from iddqueue.utils import QueryManager

MIB = 1024**2
QUEUE = "startup"
MODES = ("full", "id")
CASES = ((1000, 256), (1000, 16384), (10000, 256), (10000, 16384))


def require_dedicated():
    if os.getenv("IDDQUEUE_TEST_DATABASE") != "dedicated" or any(
            not os.getenv(key, "").strip() for key in ("PGHOST", "PGDATABASE")):
        raise RuntimeError("Explicit PGHOST/PGDATABASE and IDDQUEUE_TEST_DATABASE=dedicated are required")


def owned(conn, schema, *, alone=False):
    if not re.fullmatch(r"iddqueue_startup_[0-9a-f]{32}", schema):
        raise RuntimeError("Not an owned benchmark namespace")
    token = schema.removeprefix("iddqueue_startup_")
    expected = conn.execute("SELECT oid FROM pg_roles WHERE rolname = current_user").fetchone()[0]
    actual = conn.execute("SELECT nspowner, obj_description(oid, 'pg_namespace') "
                          "FROM pg_namespace WHERE nspname = %s", (schema,)).fetchone()
    if actual != (expected, "iddqueue startup benchmark " + token):
        raise RuntimeError("Benchmark namespace owner/marker mismatch")
    deadline = time.monotonic() + 2
    while alone and conn.execute("SELECT count(*) FROM pg_stat_activity WHERE backend_type = 'client backend' "
                                 "AND pid <> pg_backend_pid()").fetchone()[0]:
        if time.monotonic() >= deadline:
            raise RuntimeError("Other clients remain; refusing reset or cleanup")
        time.sleep(0.02)


def scan_sql(mode, schema):
    query = QueryManager(QUERIES.queries, schema=schema).FETCH_PENDING
    expression = "message::text" if mode == "full" else "jsonb_build_object('message_id', message_id)::text"
    query, count = re.subn(r"\A(\s*SELECT\s+).*?(\s+FROM\s+)",
                          lambda match: match[1] + expression + match[2], query, count=1, flags=re.S)
    assert count == 1
    return query


def peak():
    raw = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    factor = {"Darwin": 1, "Linux": 1024}.get(platform.system())
    if factor is None:
        raise RuntimeError("RSS units are supported only on Darwin and Linux")
    return {"raw": raw, "unit": "bytes" if factor == 1 else "KiB", "mib": raw * factor / MIB}


def current_rss():
    raw = int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(os.getpid())], text=True))
    return {"raw": raw, "unit": "KiB", "mib": raw * 1024 / MIB}


def probe():
    before, current_before = peak(), current_rss()
    allocation = bytearray(64 * MIB)
    for offset in range(0, len(allocation), 4096):
        allocation[offset] = 1
    after, current_after = peak(), current_rss()
    delta = after["mib"] - before["mib"]
    assert 40 <= delta <= 96, (before, after)
    return dict(allocation_mib=64, before=before, after=after, observed_peak_delta_mib=delta,
                current_before=current_before, current_after=current_after)


def child(schema, mode, rows, body_bytes):
    require_dedicated()
    with psycopg.connect("", autocommit=True) as conn:
        owned(conn, schema)
    broker = PostgresBroker(url=make_conninfo(application_name=schema), schema=schema,
                            results=False, middleware=[])
    broker.queries.FETCH_PENDING = scan_sql(mode, schema)
    consumer = broker.consume(QUEUE, prefetch=1, timeout=1000)
    seen = set()

    def validate(message):
        assert isinstance(message, MessageProxy)
        identifier = int(UUID(message.message_id))
        assert 1 <= identifier <= rows and identifier not in seen
        assert message.actor_name == "benchmark_noop" and message.queue_name == QUEUE
        assert len(message.args) == 1 and len(message.args[0]) == body_bytes
        seen.add(identifier)

    def claim():
        message = next(consumer)
        validate(message)
        return message

    try:
        before = peak()
        started = time.perf_counter()
        first = next(consumer)
        first_ms = (time.perf_counter() - started) * 1000
        validate(first)
        after_first, current_first = peak(), current_rss()
        consumer.ack(first)
        started = time.perf_counter()
        for _ in range(499):
            consumer.ack(claim())
        drain_seconds = time.perf_counter() - started
        after_drain, current_drain = peak(), current_rss()
        assert len(seen) == 500
        return dict(pid=os.getpid(), mode=mode, first_claim_ms=first_ms, peak_before=before,
                    peak_after_first=after_first, current_after_first=current_first,
                    peak_after_drain=after_drain, current_after_drain=current_drain,
                    subsequent_claim_ack_count=499, subsequent_seconds=drain_seconds,
                    subsequent_per_second=499 / drain_seconds, verified_ids=500,
                    ids_sha256=hashlib.sha256(json.dumps(sorted(seen)).encode()).hexdigest())
    finally:
        consumer.close()
        broker.close()


def seed(conn, schema, rows, body_bytes):
    owned(conn, schema, alone=True)
    table = sql.Identifier(schema, "queue")
    conn.execute(sql.SQL("TRUNCATE {}").format(table))
    # Base64 of deterministic MD5 blocks: ASCII without long repeated runs.
    conn.execute(sql.SQL("""
        WITH bodies AS (
            SELECT i, replace(encode(decode(string_agg(md5(i::text || ':' || j::text), '' ORDER BY j),
                   'hex'), 'base64'), E'\n', '') AS body
            FROM generate_series(1, %s) AS i CROSS JOIN generate_series(1, %s) AS j GROUP BY i
        ), messages AS (
            SELECT i, lpad(to_hex(i), 32, '0')::uuid AS id, body FROM bodies
        )
        INSERT INTO {} (message_id, queue_name, state, message, mtime)
        SELECT id, 'startup', 'queued', jsonb_build_object(
            'message_id', id::text, 'message_timestamp', 0, 'queue_name', 'startup',
            'actor_name', 'benchmark_noop', 'args', jsonb_build_array(body),
            'kwargs', '{{}}'::jsonb, 'options', '{{}}'::jsonb), '2027-01-01T00:00:00Z'::timestamptz
        FROM messages ORDER BY i
    """).format(table), (rows, body_bytes * 3 // 64))
    conn.execute(sql.SQL("ANALYZE {}").format(table))
    result = conn.execute(sql.SQL("SELECT count(*), min(octet_length(message::text)), "
                                 "max(octet_length(message::text)), avg(pg_column_size(message)) "
                                 "FROM {}").format(table)).fetchone()
    assert result[0] == rows
    return dict(rows=rows, body_bytes=body_bytes, json_utf8_min=result[1], json_utf8_max=result[2],
                average_stored_message_bytes=float(result[3]))


def run_child(arguments, timeout):
    command = [sys.executable, str(Path(__file__).resolve()), *map(str, arguments)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"Child failed ({result.returncode}): {result.stderr}\n{result.stdout}")
    return json.loads(result.stdout)


def summaries(samples):
    result = {}
    for mode in MODES:
        measured = [sample for sample in samples if sample["mode"] == mode and not sample["warmup"]]
        result[mode] = {}
        for key in ("first_claim_ms", "peak_after_first", "current_after_first", "subsequent_per_second"):
            values = [sample[key]["mib"] if isinstance(sample[key], dict) else sample[key] for sample in measured]
            result[mode][key] = dict(median=statistics.median(values), minimum=min(values), maximum=max(values))
    return result


def benchmark(args):
    require_dedicated()
    output = Path(args.output).resolve()
    if output.exists():
        raise RuntimeError("Choose a new output file")
    report = dict(cases=[], conditions="warm cache; no producers; isolated schema; fresh exec per sample",
                  metrics="First complete consumer MessageProxy, not actor startup; subsequent 499 claim+ACK",
                  autovacuum="disabled only on owned queue and its TOAST; manual ANALYZE each trial",
                  script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  pairs=args.pairs, runtime=dict(python=sys.version, system=platform.system(),
                  release=platform.release(), machine=platform.machine(), cpus=os.cpu_count(),
                  packages={name: importlib.metadata.version(name) for name in ("iddqueue", "dramatiq", "psycopg")}))

    def save():
        output.write_text(json.dumps(report, indent=2) + "\n")

    report["rss_unit_probe"] = run_child(["--probe"], args.sample_timeout)
    schema = "iddqueue_startup_" + uuid4().hex
    with psycopg.connect("", autocommit=True, application_name="iddqueue-startup-parent") as conn:
        if conn.execute("SELECT to_regclass('functest.witness')").fetchone()[0] is None:
            raise RuntimeError("Prepare functest.witness on the dedicated instance")
        report["postgres"] = conn.execute("SELECT version(), current_setting('shared_buffers'), "
                                           "current_setting('default_toast_compression')").fetchone()
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            conn.execute(sql.SQL("COMMENT ON SCHEMA {} IS {}").format(
                sql.Identifier(schema), sql.Literal("iddqueue startup benchmark " + schema[17:])))
            conn.execute(generate_init_sql(schema))
            conn.execute(sql.SQL("ALTER TABLE {} SET (autovacuum_enabled = false, "
                                 "toast.autovacuum_enabled = false)").format(sql.Identifier(schema, "queue")))
            for rows, body_bytes in (CASES[:1] if args.smoke else CASES):
                case = dict(rows=rows, body_bytes=body_bytes, samples=[])
                report["cases"].append(case)
                order = [(True, -1, mode) for mode in MODES]
                for pair in range(args.pairs):
                    order += [(False, pair, mode) for mode in (MODES if pair % 2 == 0 else MODES[::-1])]
                for warmup, pair, mode in order:
                    print(f"rows={rows} body={body_bytes} mode={mode} warmup={warmup} pair={pair}",
                          file=sys.stderr, flush=True)
                    case["data"] = seed(conn, schema, rows, body_bytes)
                    sample = run_child(["--child", schema, mode, rows, body_bytes], args.sample_timeout)
                    counts = conn.execute(sql.SQL("SELECT state::text, count(*) FROM {} GROUP BY state").format(
                        sql.Identifier(schema, "queue"))).fetchall()
                    assert dict(counts) == {"done": 500, "queued": rows - 500}, counts
                    sample.update(warmup=warmup, pair=pair, done_count=500)
                    case["samples"].append(sample)
                    save()
                case["summary"] = summaries(case["samples"])
                seed(conn, schema, rows, body_bytes)
                case["sql_diagnostics"] = {mode: conn.execute(
                    "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) " + scan_sql(mode, schema),
                    (QUEUE,)).fetchone()[0] for mode in MODES}
                save()
        finally:
            owned(conn, schema, alone=True)
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
    report["cleanup"] = "owned schema dropped after owner/marker/zero-other-clients guard"
    save()
    print(output)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output")
    parser.add_argument("--smoke", action="store_true", help="Only 1000 rows × 256-byte body")
    parser.add_argument("--pairs", type=int, default=5)
    parser.add_argument("--sample-timeout", type=int, default=120)
    parser.add_argument("--probe", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--child", nargs=4, metavar=("SCHEMA", "MODE", "ROWS", "BODY"), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.probe:
        print(json.dumps(probe()))
    elif args.child:
        schema, mode, rows, body = args.child
        if mode not in MODES or (int(rows), int(body)) not in CASES:
            parser.error("Invalid bounded child case")
        print(json.dumps(child(schema, mode, int(rows), int(body))))
    else:
        if not args.output or not 1 <= args.pairs <= 5 or not 1 <= args.sample_timeout <= 300:
            parser.error("Set --output, 1..5 pairs and 1..300 seconds sample timeout")
        benchmark(args)


if __name__ == "__main__":
    main()
