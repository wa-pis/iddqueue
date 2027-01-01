"""Opt-in PostgreSQL 19 controls for startup scan and subsequent claim/ACK."""

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path
from uuid import UUID, uuid4

import benchmark_startup as startup
import psycopg
from dramatiq import MessageProxy
from psycopg import sql
from psycopg.conninfo import make_conninfo
from psycopg.pq import TransactionStatus

from iddqueue import PostgresBroker, generate_init_sql

CONDITIONS = ("raw", "raw-warm", "checkpoint", "warm")
OPTIONAL_CONDITIONS = ("idle",)
METRICS = ("block499_per_second", "block500_per_second", "total_per_second")
VIEWS = ("pg_stat_checkpointer", "pg_stat_bgwriter", "pg_stat_io", "pg_stat_wal")
IO_BACKENDS = ("client backend", "checkpointer", "background writer", "walwriter", "io worker", "autovacuum worker")
FUNCTIONS = ("pg_stat_force_next_flush()", "pg_stat_clear_snapshot()",
             "pg_stat_get_backend_io(integer)", "pg_stat_get_backend_wal(integer)")


def mark():
    return dict(wall_ns=time.time_ns(), monotonic_ns=time.perf_counter_ns())


def seconds(start, end):
    return (end["monotonic_ns"] - start["monotonic_ns"]) / 1e9


def require_statistics(conn):
    version = int(conn.execute("SELECT current_setting('server_version_num')").fetchone()[0])
    if version // 10000 != 19:
        raise RuntimeError("This diagnostic requires PostgreSQL 19 statistics")
    if conn.execute("SELECT to_regclass('functest.witness')").fetchone()[0] is None:
        raise RuntimeError("Prepare functest.witness on the dedicated instance")
    for function in FUNCTIONS:
        if not conn.execute("SELECT to_regprocedure(%s) IS NOT NULL AND "
                            "has_function_privilege(to_regprocedure(%s), 'EXECUTE')",
                            (function, function)).fetchone()[0]:
            raise RuntimeError("Required statistics function unavailable: " + function)
    privileges = conn.execute("SELECT rolsuper OR pg_has_role(current_user, 'pg_read_all_stats', 'MEMBER'), "
                              "rolsuper OR pg_has_role(current_user, 'pg_checkpoint', 'MEMBER') "
                              "FROM pg_roles WHERE rolname = current_user").fetchone()
    if privileges != (True, True):
        raise RuntimeError("Require pg_read_all_stats and pg_checkpoint privileges")
    for view in VIEWS:
        conn.execute(sql.SQL("SELECT * FROM {} LIMIT 0").format(sql.Identifier("pg_catalog", view)))
    settings = conn.execute("SELECT jsonb_object_agg(name, setting) FROM pg_settings WHERE name = ANY(%s)",
                            (["server_version", "shared_buffers", "default_toast_compression", "max_wal_size",
                              "checkpoint_timeout", "wal_buffers", "data_checksums", "wal_log_hints",
                              "fsync", "full_page_writes", "synchronous_commit",
                              "track_io_timing", "track_wal_io_timing", "stats_fetch_consistency"],)).fetchone()[0]
    if any(settings[key] != "on" for key in ("fsync", "full_page_writes", "synchronous_commit")):
        raise RuntimeError("Require fsync, full_page_writes and synchronous_commit=on")
    return dict(server_version_num=version, settings=settings, views=list(VIEWS), functions=list(FUNCTIONS),
                io_backend_filter=list(IO_BACKENDS),
                statistics="Cumulative, possibly delayed; flush requests do not synchronize background workers")


def snapshot(conn, connections=()):
    started = mark()
    backends = {item.info.backend_pid: item for item in (conn, *connections)}
    for item in backends.values():
        if item.info.transaction_status != TransactionStatus.IDLE:
            raise RuntimeError("Statistics flush requires idle measurement connections")
        item.execute("SELECT pg_stat_force_next_flush()")
        if item.info.transaction_status != TransactionStatus.IDLE:
            raise RuntimeError("Statistics flush must finish its transaction before observation")
    conn.execute("SELECT pg_stat_clear_snapshot()")
    result = {}
    for view in VIEWS:
        query = sql.SQL("SELECT COALESCE(jsonb_agg(jsonb_strip_nulls(to_jsonb(s))), '[]'::jsonb) FROM {} s").format(
            sql.Identifier("pg_catalog", view))
        result[view] = conn.execute(query + (sql.SQL(" WHERE backend_type = ANY(%s)") if view == "pg_stat_io"
                                             else sql.SQL("")), (list(IO_BACKENDS),) if view == "pg_stat_io" else None).fetchone()[0]
    result["backends"] = {
        str(pid): dict(io=conn.execute("SELECT COALESCE(jsonb_agg(jsonb_strip_nulls(to_jsonb(s))), '[]'::jsonb) "
                                      "FROM pg_stat_get_backend_io(%s) s", (pid,)).fetchone()[0],
                       wal=conn.execute("SELECT to_jsonb(s) FROM pg_stat_get_backend_wal(%s) s",
                                        (pid,)).fetchone()[0]) for pid in backends
    }
    result["wal_insert_lsn"] = conn.execute("SELECT pg_current_wal_insert_lsn()::text").fetchone()[0]
    return dict(start=started, end=mark(), counters=result)


def identifier(payload):
    # Owned fixtures have one message_id key. Decode only its scalar, not the body.
    offset = payload.rfind('"message_id"')
    if offset < 0:
        raise ValueError("Missing fixture message_id")
    offset = payload.index(":", offset) + 1
    while payload[offset].isspace():
        offset += 1
    value, _ = json.JSONDecoder().raw_decode(payload, offset)
    return int(UUID(value))


def validate_sequence(sequence, rows):
    if len(sequence) != rows or set(sequence) != set(range(1, rows + 1)):
        raise ValueError("Scan must contain every fixture ID exactly once")
    return hashlib.sha256(json.dumps(sequence, separators=(",", ":")).encode()).hexdigest()


def warm_targets(conn, schema, identifiers):
    if len(identifiers) != 999 or len(set(identifiers)) != 999:
        raise ValueError("Warm exactly the next 999 distinct pending IDs")
    result = conn.execute(sql.SQL("SELECT count(*), sum(octet_length(message::text)) FROM {} "
                                  "WHERE message_id = ANY(%s::uuid[]) AND queue_name = %s AND state = 'queued'")
                          .format(sql.Identifier(schema, "queue")),
                          ([str(UUID(int=item)) for item in identifiers], startup.QUEUE)).fetchone()
    if result[0] != 999:
        raise RuntimeError("Target prewarm did not read 999 queued payloads")
    return dict(rows=result[0], payload_text_bytes=result[1])


def child(schema, mode, condition, rows, body_bytes, diagnostics=False):
    startup.require_dedicated()
    with psycopg.connect("", autocommit=True, application_name="iddqueue-claim-observer") as conn:
        metadata = require_statistics(conn)
        startup.owned(conn, schema)
        broker = PostgresBroker(url=make_conninfo(application_name=schema), schema=schema,
                                results=False, middleware=[])
        broker.queries.FETCH_PENDING = startup.scan_sql(mode, schema)
        consumer = broker.consume(startup.QUEUE, prefetch=1, timeout=1000)
        claimed, seen, phases, snapshots = [], set(), {}, {}

        def capture(label):
            if diagnostics:
                pooled = broker.pool.getconn()
                try:
                    snapshots[label] = snapshot(conn, [consumer._listen_conn, consumer._consume_conn, pooled])
                    snapshots[label]["backend_roles"] = dict(observer=conn.info.backend_pid,
                        listen=consumer._listen_conn.info.backend_pid, consume=consumer._consume_conn.info.backend_pid,
                        ack=pooled.info.backend_pid)
                finally:
                    broker.pool.putconn(pooled)

        def validate(message):
            assert isinstance(message, MessageProxy)
            value = int(UUID(message.message_id))
            assert 1 <= value <= rows and value not in seen
            assert message.actor_name == "benchmark_noop" and message.queue_name == startup.QUEUE
            assert len(message.args) == 1 and len(message.args[0]) == body_bytes
            seen.add(value)
            claimed.append(value)

        try:
            before = startup.peak()
            phases["first_start"] = mark()
            first = next(consumer)
            phases["first_end"] = mark()
            validate(first)
            after_first = startup.peak()
            phases["first_ack_start"] = mark()
            consumer.ack(first)
            phases["first_ack_end"] = mark()
            capture("after_first_ack")
            if diagnostics:
                current_first = startup.current_rss()
            phases["preparation_start"] = mark()
            targets = [identifier(item.payload) for item in consumer.notifies[:999]] if "warm" in condition else []
            warmed = warm_targets(conn, schema, targets) if targets else None
            if condition == "idle":
                time.sleep(1.0)
            phases["preparation_end"] = mark()
            capture("after_preparation")
            for count in (499, 500):
                phases[f"block{count}_start"] = mark()
                for _ in range(count):
                    message = next(consumer)
                    validate(message)
                    consumer.ack(message)
                phases[f"block{count}_end"] = mark()
                capture(f"after_block{count}")
            after_total = startup.peak()
            remaining = [identifier(item.payload) for item in consumer.notifies]
            sequence = claimed + remaining
            sequence_hash = validate_sequence(sequence, rows)
            assert len(claimed) == 1000 and (not targets or claimed[1:] == targets)
            result = dict(pid=os.getpid(), mode=mode, condition=condition, diagnostics=diagnostics, phases=phases,
                          statistics=snapshots, statistics_metadata=metadata, peak_before=before,
                          peak_after_first=after_first, peak_after_total=after_total, warmed=warmed,
                          claimed_ids=claimed, scan_order_sha256=sequence_hash, scan_rows=len(sequence),
                          first_claim_ms=seconds(phases["first_start"], phases["first_end"]) * 1000,
                          block499_per_second=499 / seconds(phases["block499_start"], phases["block499_end"]),
                          block500_per_second=500 / seconds(phases["block500_start"], phases["block500_end"]),
                          total_per_second=1000 / seconds(phases["first_start"], phases["block500_end"]))
            if diagnostics:
                result["current_after_first"] = current_first
            return result
        finally:
            consumer.close()
            broker.close()


def summaries(samples):
    if len({item["scan_order_sha256"] for item in samples}) != 1 or len({
            tuple(item["claimed_ids"]) for item in samples}) != 1:
        raise ValueError("Samples have different scan or claim order")
    result = {}
    for condition in dict.fromkeys(item["condition"] for item in samples):
        measured = [item for item in samples if item["condition"] == condition and not item["warmup"]]
        pairs = {}
        for item in measured:
            pair = pairs.setdefault(item["pair"], {})
            if item["mode"] in pair:
                raise ValueError("Duplicate mode in pair")
            pair[item["mode"]] = item
        if not pairs or set(pairs) != set(range(len(pairs))) or any(set(pair) != set(startup.MODES)
                                                                  for pair in pairs.values()):
            raise ValueError("Missing pair or mode")
        result[condition] = {}
        for metric in METRICS:
            by_mode = {mode: [pair[mode][metric] for pair in pairs.values()] for mode in startup.MODES}
            ratios = [pair["id"][metric] / pair["full"][metric] for pair in pairs.values()]
            result[condition][metric] = dict(
                paired_id_over_full=dict(median=statistics.median(ratios), minimum=min(ratios), maximum=max(ratios),
                                         values=ratios),
                ratio_of_medians=statistics.median(by_mode["id"]) / statistics.median(by_mode["full"]),
                modes={mode: dict(median=statistics.median(values), minimum=min(values), maximum=max(values))
                       for mode, values in by_mode.items()})
    return result


def run_child(arguments, timeout):
    result = subprocess.run([sys.executable, str(Path(__file__).resolve()), *map(str, arguments)],
                            capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"Child failed ({result.returncode}): {result.stderr}\n{result.stdout}")
    return json.loads(result.stdout)


def benchmark(args):
    startup.require_dedicated()
    output = Path(args.output).resolve()
    report = dict(samples=[], started=mark(), pairs=args.pairs, diagnostics=args.diagnostics,
                  reverse_order=args.reverse_order, script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  startup_script_sha256=hashlib.sha256(Path(startup.__file__).read_bytes()).hexdigest(),
                  runtime=dict(python=sys.version, system=platform.system(), release=platform.release(),
                               machine=platform.machine(), cpus=os.cpu_count(), packages={
                                   name: importlib.metadata.version(name) for name in ("iddqueue", "dramatiq", "psycopg")}),
                  protocol="1000 actual claims: first + 499 + 500; no intermediate SQL/ps except explicit target warm; "
                           "--diagnostics adds intrusive phase snapshots/flush/ps and is not primary acceptance")
    with output.open("x") as stream:
        stream.write(json.dumps(report, indent=2) + "\n")

    def save():
        output.write_text(json.dumps(report, indent=2) + "\n")

    rows, body_bytes = (1000, 256) if args.smoke else (10000, 16384)
    schema = "iddqueue_startup_" + uuid4().hex
    conditions = args.condition or list(CONDITIONS)
    if args.reverse_order:
        conditions = conditions[::-1]
    with psycopg.connect("", autocommit=True, application_name="iddqueue-claim-parent") as conn:
        report["statistics_metadata"] = require_statistics(conn)
        if conn.execute("SELECT count(*) FROM pg_stat_activity WHERE backend_type = 'client backend' "
                        "AND pid <> pg_backend_pid()").fetchone()[0]:
            raise RuntimeError("Require zero other clients on the dedicated instance")
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            conn.execute(sql.SQL("COMMENT ON SCHEMA {} IS {}").format(
                sql.Identifier(schema), sql.Literal("iddqueue startup benchmark " + schema[17:])))
            conn.execute(generate_init_sql(schema))
            conn.execute(sql.SQL("ALTER TABLE {} SET (autovacuum_enabled = false, "
                                 "toast.autovacuum_enabled = false)").format(sql.Identifier(schema, "queue")))
            for condition in conditions:
                order = [(True, -1, mode) for mode in startup.MODES]
                for pair in range(args.pairs):
                    modes = startup.MODES if (pair + args.reverse_order) % 2 == 0 else startup.MODES[::-1]
                    order += [(False, pair, mode) for mode in modes]
                for warmup, pair, mode in order:
                    sample = dict(condition=condition, mode=mode, warmup=warmup, pair=pair, parent_phases={})
                    phases = sample["parent_phases"]
                    phases["seed_start"] = mark()
                    sample["data"] = startup.seed(conn, schema, rows, body_bytes)
                    phases["seed_end"] = mark()
                    sample["after_seed"] = snapshot(conn)
                    phases["checkpoint_start"] = mark()
                    if condition in ("checkpoint", "warm"):
                        conn.execute("CHECKPOINT")
                    phases["checkpoint_end"] = mark()
                    sample["before_child"] = snapshot(conn)
                    phases["child_start"] = mark()
                    arguments = ["--child", schema, mode, condition, rows, body_bytes]
                    sample.update(run_child(arguments + (["--diagnostics"] if args.diagnostics else []),
                                            args.sample_timeout))
                    phases["child_end"] = mark()
                    startup.owned(conn, schema, alone=True)
                    sample["after_child"] = snapshot(conn)
                    counts = dict(conn.execute(sql.SQL("SELECT state::text, count(*) FROM {} GROUP BY state")
                                               .format(sql.Identifier(schema, "queue"))).fetchall())
                    assert counts == {key: value for key, value in {"done": 1000, "queued": rows - 1000}.items() if value}
                    sample["state_counts"] = counts
                    report["samples"].append(sample)
                    save()
                    print(f"{condition} {mode} warmup={warmup} pair={pair}", file=sys.stderr, flush=True)
            report["summary"] = summaries(report["samples"])
        finally:
            startup.owned(conn, schema, alone=True)
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
    report.update(finished=mark(), cleanup="Owned schema dropped after owner/marker/zero-other-clients guard")
    save()
    print(output)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output")
    parser.add_argument("--pairs", type=int, default=5)
    parser.add_argument("--condition", action="append", choices=CONDITIONS + OPTIONAL_CONDITIONS)
    parser.add_argument("--smoke", action="store_true", help="Only 1000 rows × 256-byte body")
    parser.add_argument("--diagnostics", action="store_true", help="Intrusive phase statistics/flush/ps; not primary acceptance")
    parser.add_argument("--reverse-order", action="store_true", help="Reverse conditions and AB/BA polarity")
    parser.add_argument("--sample-timeout", type=int, default=120)
    parser.add_argument("--child", nargs=5, metavar=("SCHEMA", "MODE", "CONDITION", "ROWS", "BODY"), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child:
        schema, mode, condition, rows, body = args.child
        if (mode not in startup.MODES or condition not in CONDITIONS + OPTIONAL_CONDITIONS
                or (int(rows), int(body)) not in ((1000, 256), (10000, 16384))):
            parser.error("Invalid bounded child case")
        print(json.dumps(child(schema, mode, condition, int(rows), int(body), args.diagnostics)))
    else:
        if not args.output or not 1 <= args.pairs <= 5 or not 1 <= args.sample_timeout <= 300:
            parser.error("Set --output, 1..5 pairs and 1..300 seconds sample timeout")
        if args.condition and len(args.condition) != len(set(args.condition)):
            parser.error("Do not repeat a condition")
        benchmark(args)


if __name__ == "__main__":
    main()
