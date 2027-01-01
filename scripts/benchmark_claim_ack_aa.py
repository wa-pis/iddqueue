"""Opt-in paired A/A and A/B calibration using the unchanged claim/ACK child."""

import argparse
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import statistics
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import benchmark_claim_ack as control
import psycopg
from psycopg import sql

import iddqueue.broker as runtime

startup = control.startup
CONDITIONS = ("raw", "warm")
COMPARISONS = ("ab", "aa-id", "aa-full")
SLOTS = ("A", "B")
PROJECTIONS = {"ab": {"A": "full", "B": "id"}, "aa-id": {"A": "id", "B": "id"},
               "aa-full": {"A": "full", "B": "full"}}
CONTROL_SHA = "2707f2decad72d559d6ab3e91ab934f1e8bf614e718ab96b49f0510831139a93"
STARTUP_SHA = "041765389d42e53ebc0919bee06f789bd3463e66a6bde6cebcefe88e3f02039b"
CLEANUP = "Owned schema dropped after owner/marker/zero-other-clients guard"
TIMING = ("track_io_timing", "track_wal_io_timing")


def projection(comparison, slot):
    try:
        return PROJECTIONS[comparison][slot]
    except KeyError:
        raise ValueError("Unknown comparison or slot") from None


def schedule(pairs=5, reverse_order=False):
    if type(pairs) is not int or not 1 <= pairs <= 5:
        raise ValueError("Use 1..5 measured blocks")
    result = []
    for condition in CONDITIONS[::-1] if reverse_order else CONDITIONS:
        for block in range(-1, pairs):
            shift = (block + 2 * reverse_order) % 3 if block >= 0 else 0
            comparisons = COMPARISONS[shift:] + COMPARISONS[:shift]
            slots = SLOTS[::-1] if block >= 0 and (block + reverse_order) % 2 else SLOTS
            for comparison in comparisons:
                for slot in slots:
                    result.append(dict(condition=condition, comparison=comparison, block=block, slot=slot,
                                       actual_projection=projection(comparison, slot), warmup=block == -1))
    return result


def source_hashes():
    paths = dict(script_sha256=Path(__file__), control_script_sha256=Path(control.__file__),
                 startup_script_sha256=Path(startup.__file__), runtime_sha256=Path(runtime.__file__))
    result = {key: hashlib.sha256(path.read_bytes()).hexdigest() for key, path in paths.items()}
    if result["control_script_sha256"] != CONTROL_SHA or result["startup_script_sha256"] != STARTUP_SHA:
        raise RuntimeError("The original benchmark helpers must remain unchanged")
    return result


def measurement_settings(conn, diagnostics):
    metadata = control.require_statistics(conn)
    metadata["settings"]["wal_sync_method"] = conn.execute("SELECT current_setting('wal_sync_method')").fetchone()[0]
    expected = "on" if diagnostics else "off"
    if any(metadata["settings"][key] != expected for key in TIMING):
        raise RuntimeError("Timing flags must be on for diagnostics and off for primary samples")
    return metadata


def preflight(schema, diagnostics):
    with psycopg.connect("", autocommit=True, application_name="iddqueue-aa-preflight") as conn:
        metadata = measurement_settings(conn, diagnostics)
        startup.owned(conn, schema)
        return metadata


def child(schema, actual_projection, comparison, slot, condition, rows, body_bytes, diagnostics=False):
    startup.require_dedicated()
    if (projection(comparison, slot) != actual_projection or condition not in CONDITIONS
            or (rows, body_bytes) not in ((1000, 256), (10000, 16384))):
        raise ValueError("Invalid bounded child case or projection mapping")
    hashes = source_hashes()
    started = control.mark()
    metadata = preflight(schema, diagnostics)
    finished = control.mark()
    result = control.child(schema, actual_projection, condition, rows, body_bytes, diagnostics)
    if result["mode"] != actual_projection:
        raise ValueError("Child returned a different actual projection")
    expected = "on" if diagnostics else "off"
    if any(result["statistics_metadata"]["settings"][key] != expected for key in TIMING):
        raise ValueError("Child timing flags differ from the requested protocol")
    result.update(comparison=comparison, slot=slot, actual_projection=actual_projection,
                  session_settings=metadata["settings"], source_hashes=hashes,
                  wrapper_preflight=dict(start=started, end=finished))
    return result


def describe(values):
    return dict(median=statistics.median(values), minimum=min(values), maximum=max(values))


def summaries(samples):
    if not samples:
        raise ValueError("No samples")
    for item in samples:
        if (item.get("status", "completed") != "completed" or item.get("condition") not in CONDITIONS
                or item.get("mode") != projection(item.get("comparison"), item.get("slot"))
                or item.get("actual_projection") != item["mode"]):
            raise ValueError("Incomplete sample or mismatched actual projection")
        if any(isinstance(item.get(key), bool) or not isinstance(item.get(key), (int, float))
               or not math.isfinite(item[key]) or item[key] <= 0 for key in control.METRICS):
            raise ValueError("Rates must be finite and positive")
    if len({item["scan_order_sha256"] for item in samples}) != 1 or len({
            tuple(item["claimed_ids"]) for item in samples}) != 1:
        raise ValueError("Different scan or claim order")
    result = {}
    for condition in dict.fromkeys(item["condition"] for item in samples):
        groups = {comparison: {} for comparison in COMPARISONS}
        for item in samples:
            if item["condition"] != condition or item["warmup"]:
                continue
            pair = groups[item["comparison"]].setdefault(item["block"], {})
            if item["slot"] in pair:
                raise ValueError("Duplicate slot in pair")
            pair[item["slot"]] = item
        blocks = set(groups["ab"])
        if (not blocks or blocks != set(range(len(blocks))) or any(set(group) != blocks for group in groups.values())
                or any(set(pair) != set(SLOTS) for group in groups.values() for pair in group.values())):
            raise ValueError("Missing comparison, block or slot")
        result[condition] = {}
        for metric in control.METRICS:
            comparisons = {}
            for comparison, group in groups.items():
                ordered = [group[block] for block in sorted(blocks)]
                rates = {slot: [pair[slot][metric] for pair in ordered] for slot in SLOTS}
                ratios = [pair["B"][metric] / pair["A"][metric] for pair in ordered]
                logs = [math.log(value) for value in ratios]
                comparisons[comparison] = dict(ratios=ratios, log_ratios=logs, median_log_ratio=statistics.median(logs),
                    median_paired_percent=statistics.median([(value - 1) * 100 for value in ratios]),
                    ratio_of_medians=statistics.median(rates["B"]) / statistics.median(rates["A"]),
                    minimum=min(ratios), maximum=max(ratios), rates={slot: describe(values) for slot, values in rates.items()})
            envelope = max(abs(value) for comparison in ("aa-id", "aa-full")
                           for value in comparisons[comparison]["log_ratios"])
            log_ab = comparisons["ab"]["median_log_ratio"]
            above, magnitude = abs(log_ab) > envelope, abs(math.expm1(log_ab)) >= 0.05
            result[condition][metric] = dict(comparisons=comparisons, aa_envelope_log=envelope,
                ab_above_observed_aa=above, ab_magnitude_ge5pct=magnitude, resolved_within_run=above and magnitude)
    return result


def calibration(primary_summaries):
    if len(primary_summaries) != 2 or any(set(item) != set(CONDITIONS) for item in primary_summaries):
        raise ValueError("Require two primary summaries for raw and warm")
    result = {}
    for condition in CONDITIONS:
        result[condition] = {}
        for metric in control.METRICS:
            windows = [item[condition][metric] for item in primary_summaries]
            logs = [item["comparisons"]["ab"]["median_log_ratio"] for item in windows]
            same_sign = logs[0] * logs[1] > 0
            result[condition][metric] = dict(runs=[dict(median_log_ab=value,
                aa_envelope_log=window["aa_envelope_log"], above_observed_aa=window["ab_above_observed_aa"],
                magnitude_ge5pct=window["ab_magnitude_ge5pct"]) for window, value in zip(windows, logs)],
                same_sign=same_sign, resolved=same_sign and all(item["resolved_within_run"] for item in windows),
                primary=metric == "block499_per_second")
    return result


def _calibrate_reports(reports):
    if (len(reports) != 2 or any(type(item.get("reverse_order")) is not bool for item in reports)
            or {item.get("reverse_order") for item in reports} != {False, True}):
        raise ValueError("Require primary and counterbalanced confirmation reports")
    hashes = ("script_sha256", "control_script_sha256", "startup_script_sha256", "runtime_sha256")
    baseline = reports[0]
    for report in reports:
        if (report.get("status") != "completed" or report.get("diagnostics") is not False
                or report.get("pairs") != 5 or report.get("cleanup") != CLEANUP
                or report.get("runtime_source") != "iddqueue/broker.py"
                or report.get("schedule") != schedule(5, report["reverse_order"])):
            raise ValueError("Require the complete declared full-size primary protocol")
        if (any(not isinstance(report.get(key), str) or len(report[key]) != 64
                or not set(report[key]) <= set("0123456789abcdef")
                or report[key] != baseline.get(key) for key in hashes)
                or report["control_script_sha256"] != CONTROL_SHA or report["startup_script_sha256"] != STARTUP_SHA
                or not report.get("runtime") or report["runtime"] != baseline.get("runtime")):
            raise ValueError("Reports have different source hashes or runtime configuration")
        settings = report["statistics_metadata"]["settings"]
        if (settings != baseline["statistics_metadata"]["settings"] or not settings.get("wal_sync_method")
                or any(settings.get(key) != "off" for key in TIMING)
                or any(settings.get(key) != "on" for key in ("fsync", "full_page_writes", "synchronous_commit"))):
            raise ValueError("Primary session settings differ or violate the protocol")
        samples = report["samples"]
        validate_samples(samples, pairs=5, diagnostics=False, reverse_order=report["reverse_order"], rows=10000)
        if (samples[0]["scan_order_sha256"] != baseline["samples"][0]["scan_order_sha256"]
                or samples[0]["claimed_ids"] != baseline["samples"][0]["claimed_ids"]):
            raise ValueError("Ordered traces differ across primary repeats")
        for item in samples:
            if (item["data"]["rows"] != 10000 or item["data"]["body_bytes"] != 16384
                    or item["data"] != baseline["samples"][0]["data"]
                    or item["source_hashes"] != {key: report[key] for key in hashes}
                    or item["session_settings"] != settings
                    or item["statistics_metadata"]["settings"] != {key: value for key, value in settings.items()
                                                                   if key != "wal_sync_method"}):
                raise ValueError("Mixed fixture, source hashes or child session settings")
    return calibration([summaries(report["samples"]) for report in reports])


def calibrate_reports(reports):
    if not isinstance(reports, (list, tuple)) or any(not isinstance(item, dict) for item in reports):
        raise ValueError("Malformed primary report schema")
    try:
        return _calibrate_reports(reports)
    except (KeyError, TypeError, IndexError, AttributeError) as exc:
        raise ValueError("Malformed primary report schema") from exc


def counter_delta(before, after):
    if before.get("stats_reset") != after.get("stats_reset"):
        raise ValueError("Statistics reset within diagnostic window")
    fields = {key for key, value in before.items() if isinstance(value, (int, float)) and not isinstance(value, bool)}
    if fields != {key for key, value in after.items() if isinstance(value, (int, float)) and not isinstance(value, bool)}:
        raise ValueError("Diagnostic counter fields changed")
    result = {key: after[key] - before[key] for key in fields}
    if any(not math.isfinite(value) or value < 0 for value in result.values()):
        raise ValueError("Invalid diagnostic counter delta")
    return result


def io_groups(rows):
    result = {"relation": {}, "wal": {}}
    for item in rows:
        if item["object"] in result:
            for key, value in item.items():
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    target = result[item["object"]]
                    target[key] = target.get(key, 0) + value
    return result


def io_key(row):
    return row["backend_type"], row["object"], row["context"]


def diagnostic_profile(sample):
    result = {}
    for phase, before_label, after_label in (("preparation", "after_first_ack", "after_preparation"),
            ("block499", "after_preparation", "after_block499"), ("block500", "after_block499", "after_block500")):
        before, after = (sample["statistics"][key] for key in (before_label, after_label))
        if before["backend_roles"] != after["backend_roles"]:
            raise ValueError("Diagnostic backend roles changed")
        roles = {}
        for role, pid in before["backend_roles"].items():
            left, right = (item["counters"]["backends"][str(pid)] for item in (before, after))
            rows_before, rows_after = ({io_key(row): row for row in item["io"]} for item in (left, right))
            if rows_before.keys() != rows_after.keys() or len(rows_before) != len(left["io"]) or len(rows_after) != len(right["io"]):
                raise ValueError("Diagnostic I/O row identities changed")
            rows = [dict(object=row[1], **counter_delta(rows_before[row], rows_after[row])) for row in rows_before]
            roles[role] = dict(io=io_groups(rows), wal_generation=counter_delta(left["wal"], right["wal"]))
        result[phase] = dict(wall_seconds=control.seconds(sample["phases"][phase + "_start"],
            sample["phases"][phase + "_end"]), roles=roles,
            observation_window=dict(start=before["start"], end=after["end"]))
    return result


def diagnostic_pairs(samples):
    groups = {}
    for item in samples:
        if not item["warmup"]:
            key = item["condition"], item["comparison"], item["block"]
            groups.setdefault(key, {})[item["slot"]] = item["diagnostic_profile"]
    return [dict(condition=key[0], comparison=key[1], block=key[2], slots=slots) for key, slots in groups.items()]


def validate_samples(samples, *, pairs, diagnostics, reverse_order, rows):
    plan = schedule(pairs, reverse_order)
    keys = tuple(plan[0])
    if len(samples) != len(plan) or [{key: item[key] for key in keys} for item in samples] != plan:
        raise ValueError("Samples do not match the complete declared schedule")
    for item in samples:
        expected = {key: value for key, value in {"done": 1000, "queued": rows - 1000}.items() if value}
        if (item["status"] != "completed" or item["diagnostics"] is not diagnostics or item["scan_rows"] != rows
                or len(item["claimed_ids"]) != 1000 or len(set(item["claimed_ids"])) != 1000
                or not all(type(value) is int and 1 <= value <= rows for value in item["claimed_ids"])
                or item["state_counts"] != expected):
            raise ValueError("Invalid completed sample, trace or durable state counts")
        if bool(item["statistics"]) is not diagnostics:
            raise ValueError("Diagnostic statistics in the wrong protocol")
    summaries(samples)


def run_child(arguments, timeout):
    result = subprocess.run([sys.executable, str(Path(__file__).resolve()), *map(str, arguments)],
                            capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"Child failed ({result.returncode}): {result.stderr}\n{result.stdout}")
    return json.loads(result.stdout)


def benchmark(args):
    startup.require_dedicated()
    if type(args.sample_timeout) is not int or not 1 <= args.sample_timeout <= 300:
        raise ValueError("Use a 1..300 second child timeout")
    pairs = args.pairs if args.pairs is not None else (2 if args.diagnostics else 5)
    plan, hashes = schedule(pairs, args.reverse_order), source_hashes()
    rows, body_bytes = (1000, 256) if args.smoke else (10000, 16384)
    if os.path.lexists(args.output):
        raise FileExistsError("Choose a new output path")
    output = Path(args.output).resolve()
    report = dict(status="started", samples=[], schedule=plan, pairs=pairs, diagnostics=args.diagnostics,
        reverse_order=args.reverse_order, started=control.mark(), **hashes, runtime_source="iddqueue/broker.py",
        case=dict(rows=rows, body_bytes=body_bytes), sample_timeout=args.sample_timeout,
        runtime=dict(python=sys.version, system=platform.system(), release=platform.release(), machine=platform.machine(),
            cpus=os.cpu_count(), packages={name: importlib.metadata.version(name) for name in ("iddqueue", "dramatiq", "psycopg")}),
        protocol="First + 499 + 500 real claims; comparison labels are separate from actual SQL projection; "
                 "diagnostics are intrusive and do not replace primary acceptance")
    with output.open("x") as stream:
        stream.write(json.dumps(report, indent=2) + "\n")

    def save():
        output.write_text(json.dumps(report, indent=2) + "\n")

    schema, failure = "iddqueue_startup_" + uuid4().hex, None
    try:
        with psycopg.connect("", autocommit=True, application_name="iddqueue-aa-parent") as conn:
            report["statistics_metadata"] = measurement_settings(conn, args.diagnostics)
            if conn.execute("SELECT count(*) FROM pg_stat_activity WHERE backend_type = 'client backend' "
                            "AND pid <> pg_backend_pid()").fetchone()[0]:
                raise RuntimeError("Require zero other clients on the dedicated instance")
            save()
            conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
            try:
                conn.execute(sql.SQL("COMMENT ON SCHEMA {} IS {}").format(sql.Identifier(schema),
                    sql.Literal("iddqueue startup benchmark " + schema[17:])))
                conn.execute(control.generate_init_sql(schema))
                conn.execute(sql.SQL("ALTER TABLE {} SET (autovacuum_enabled = false, "
                    "toast.autovacuum_enabled = false)").format(sql.Identifier(schema, "queue")))
                for event in plan:
                    sample = dict(event, status="attempted", parent_phases={})
                    report["samples"].append(sample)
                    save()
                    try:
                        phases = sample["parent_phases"]
                        phases["seed_start"] = control.mark()
                        sample["data"] = startup.seed(conn, schema, rows, body_bytes)
                        phases["seed_end"] = control.mark()
                        sample["after_seed"] = control.snapshot(conn)
                        phases["checkpoint_start"] = control.mark()
                        if event["condition"] == "warm":
                            conn.execute("CHECKPOINT")
                        phases["checkpoint_end"] = control.mark()
                        sample["before_child"] = control.snapshot(conn)
                        phases["child_start"] = control.mark()
                        arguments = ["--child", schema, event["actual_projection"], event["comparison"],
                                     event["slot"], event["condition"], rows, body_bytes]
                        sample.update(run_child(arguments + (["--diagnostics"] if args.diagnostics else []), args.sample_timeout))
                        phases["child_end"] = control.mark()
                        startup.owned(conn, schema, alone=True)
                        sample["after_child"] = control.snapshot(conn)
                        sample["state_counts"] = dict(conn.execute(sql.SQL("SELECT state::text, count(*) FROM {} GROUP BY state")
                            .format(sql.Identifier(schema, "queue"))).fetchall())
                        if sample["state_counts"] != {key: value for key, value in {"done": 1000, "queued": rows - 1000}.items() if value}:
                            raise ValueError("Unexpected durable state counts after 1000 actual claims")
                        if args.diagnostics:
                            sample["diagnostic_profile"] = diagnostic_profile(sample)
                        sample["status"] = "completed"
                    except BaseException as exc:
                        sample.update(status="failed", failure_type=type(exc).__name__, failed_at=control.mark())
                        save()
                        raise
                    save()
                    print(f"{event['condition']} {event['comparison']} block={event['block']} slot={event['slot']}",
                          file=sys.stderr, flush=True)
                validate_samples(report["samples"], pairs=pairs, diagnostics=args.diagnostics,
                                 reverse_order=args.reverse_order, rows=rows)
                report["summary"] = summaries(report["samples"])
                if args.diagnostics:
                    report["diagnostic_pairs"] = diagnostic_pairs(report["samples"])
            except BaseException as exc:
                failure = exc
                raise
            finally:
                try:
                    startup.owned(conn, schema, alone=True)
                    conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
                    report["cleanup"] = CLEANUP
                except BaseException as exc:
                    report["cleanup_failure_type"] = type(exc).__name__
                    if failure is None:
                        raise
                    print("Cleanup failed; preserving the original failure and partial report", file=sys.stderr)
                finally:
                    save()
        report.update(status="completed", finished=control.mark())
        save()
    except BaseException as exc:
        report.update(status="failed", failure_type=type(exc).__name__, failed_at=control.mark())
        save()
        raise
    print(output)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output")
    parser.add_argument("--pairs", type=int, help="Measured blocks per comparison/condition; default 5 primary, 2 diagnostics")
    parser.add_argument("--reverse-order", action="store_true", help="Counterbalanced confirmation conditions, shifts and polarity")
    parser.add_argument("--diagnostics", action="store_true", help="Intrusive phase counters; requires session timing flags on")
    parser.add_argument("--smoke", action="store_true", help="Use only 1000 rows × 256-byte body")
    parser.add_argument("--sample-timeout", type=int, default=120)
    parser.add_argument("--child", nargs=7, metavar=("SCHEMA", "ACTUAL_MODE", "COMPARISON", "SLOT", "CONDITION", "ROWS", "BODY"),
                        help=argparse.SUPPRESS)
    parser.add_argument("--calibrate", nargs=2, metavar=("PRIMARY", "CONFIRMATION"), help="Analyze two completed primary reports without DB")
    args = parser.parse_args()
    if args.child:
        schema, mode, comparison, slot, condition, rows, body = args.child
        print(json.dumps(child(schema, mode, comparison, slot, condition, int(rows), int(body), args.diagnostics)))
    elif args.calibrate:
        if not args.output:
            parser.error("Require a new --output")
        reports = [json.loads(Path(path).read_text()) for path in args.calibrate]
        result = calibrate_reports(reports)
        with Path(args.output).open("x") as stream:
            json.dump(dict(primary_endpoint="block499_per_second", calibration=result), stream, indent=2)
            stream.write("\n")
    else:
        if not args.output or (args.pairs is not None and not 1 <= args.pairs <= 5) or not 1 <= args.sample_timeout <= 300:
            parser.error("Require a new --output, 1..5 pairs and 1..300 seconds sample timeout")
        benchmark(args)


if __name__ == "__main__":
    main()
