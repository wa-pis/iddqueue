"""Independent checks of the bounded, interleaved A/A calibration protocol."""

import copy
import importlib.util
import math
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

MAPPING = {
    "ab": {"A": "full", "B": "id"},
    "aa-id": {"A": "id", "B": "id"},
    "aa-full": {"A": "full", "B": "full"},
}
METRICS = ("block499_per_second", "block500_per_second", "total_per_second")


@pytest.fixture
def aa(monkeypatch):
    scripts = Path(__file__).resolve().parents[2] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    spec = importlib.util.spec_from_file_location("claim_ack_aa_benchmark", scripts / "benchmark_claim_ack_aa.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setenv("IDDQUEUE_TEST_DATABASE", "dedicated")
    monkeypatch.setenv("PGHOST", "test.invalid")
    monkeypatch.setenv("PGDATABASE", "test")
    monkeypatch.setattr(module.control.psycopg, "connect", Mock(side_effect=AssertionError("No unit-test database")))
    return module


def samples(rates=None, warmups=True):
    """Use literal protocol data rather than the implementation's scheduler."""
    rates = rates or {}
    result = []
    for condition in ("raw", "warm"):
        for comparison, projections in MAPPING.items():
            pairs = rates.get(comparison, [(100, 90 if comparison == "ab" else 100)] * 5)
            for block, pair in enumerate(pairs):
                for slot, rate in zip(("A", "B"), pair):
                    result.append(dict(condition=condition, comparison=comparison, block=block,
                                       warmup=False, slot=slot, mode=projections[slot],
                                       actual_projection=projections[slot], scan_order_sha256="same ordered scan",
                                       claimed_ids=[1, 2, 3], **dict.fromkeys(METRICS, rate)))
            if warmups:
                for slot, rate in (("A", 1e12), ("B", 1e-12)):
                    result.append(dict(condition=condition, comparison=comparison, block=-1,
                                       warmup=True, slot=slot, mode=projections[slot],
                                       actual_projection=projections[slot], scan_order_sha256="same ordered scan",
                                       claimed_ids=[1, 2, 3], **dict.fromkeys(METRICS, rate)))
    return result


def complete_reports(aa):
    settings = {"track_io_timing": "off", "track_wal_io_timing": "off", "wal_sync_method": "open_datasync",
                "shared_buffers": "16384", "fsync": "on", "full_page_writes": "on", "synchronous_commit": "on"}
    old_settings = {key: value for key, value in settings.items() if key != "wal_sync_method"}
    hashes = aa.source_hashes()
    result = []
    for reverse in (False, True):
        plan = aa.schedule(pairs=5, reverse_order=reverse)
        data = []
        for index, event in enumerate(plan):
            rate = 90 if event["comparison"] == "ab" and event["slot"] == "B" else 100
            data.append(dict(event, mode=event["actual_projection"], status="completed", diagnostics=False,
                             pid=1000 + 100 * reverse + index, scan_rows=10000, claimed_ids=list(range(1, 1001)),
                             scan_order_sha256="same ordered full scan", statistics={},
                             state_counts={"done": 1000, "queued": 9000}, data={"rows": 10000, "body_bytes": 16384},
                             source_hashes=hashes.copy(), session_settings=settings.copy(),
                             statistics_metadata={"settings": old_settings.copy()}, **dict.fromkeys(METRICS, rate)))
        result.append(dict(status="completed", diagnostics=False, pairs=5, reverse_order=reverse,
                           cleanup=aa.CLEANUP, schedule=copy.deepcopy(plan), samples=data, **hashes,
                           runtime_source="iddqueue/broker.py", runtime={"python": "unit fixture", "machine": "arm64"},
                           statistics_metadata={"server_version_num": 190003, "settings": settings.copy()}))
    return result


@pytest.mark.parametrize("pairs,reverse", [(5, False), (5, True), (2, False), (2, True)])
def test_schedule_interleaves_adjacent_pairs_and_keeps_warmups_separate(aa, pairs, reverse):
    plan = aa.schedule(pairs=pairs, reverse_order=reverse)
    assert len(plan) == 12 * (pairs + 1)
    assert sum(item["warmup"] for item in plan) == 12
    assert list(dict.fromkeys(item["condition"] for item in plan)) == (["warm", "raw"] if reverse else ["raw", "warm"])
    comparisons = ("ab", "aa-id", "aa-full")
    for condition in ("raw", "warm"):
        group = [item for item in plan if item["condition"] == condition]
        assert all(item["warmup"] for item in group[:6])
        assert not any(item["warmup"] for item in group[6:])
        assert {(item["comparison"], item["slot"]) for item in group[:6]} == {
            (comparison, slot) for comparison in comparisons for slot in ("A", "B")}
        for block in range(pairs):
            chunk = group[6 + 6 * block:12 + 6 * block]
            shift = (block + (2 if reverse else 0)) % 3
            expected = comparisons[shift:] + comparisons[:shift]
            assert [item["comparison"] for item in chunk[::2]] == list(expected)
            slots = ["A", "B"] if (block + reverse) % 2 == 0 else ["B", "A"]
            for offset, comparison in enumerate(expected):
                pair = chunk[2 * offset:2 * offset + 2]
                assert [item["slot"] for item in pair] == slots
                assert all(item["block"] == block and item["comparison"] == comparison for item in pair)
                assert [item["actual_projection"] for item in pair] == [MAPPING[comparison][slot] for slot in slots]


@pytest.mark.parametrize("pairs,total", [(5, 144), (2, 72)])
def test_two_run_totals_and_arm_order_are_counterbalanced(aa, pairs, total):
    plans = [aa.schedule(pairs=pairs, reverse_order=reverse) for reverse in (False, True)]
    assert sum(map(len, plans)) == total
    assert sum(item["warmup"] for plan in plans for item in plan) == 24
    for condition in ("raw", "warm"):
        for comparison in MAPPING:
            first_slots = [item["slot"] for plan in plans for index, item in enumerate(plan)
                           if not item["warmup"] and item["condition"] == condition
                           and item["comparison"] == comparison
                           and (index == 0 or plan[index - 1]["comparison"] != comparison
                                or plan[index - 1]["block"] != item["block"])]
            assert Counter(first_slots) == {"A": pairs, "B": pairs}


@pytest.mark.parametrize("comparison,slot,projection", [
    ("ab", "A", "full"), ("ab", "B", "id"),
    ("aa-id", "A", "id"), ("aa-id", "B", "id"),
    ("aa-full", "A", "full"), ("aa-full", "B", "full"),
])
def test_arm_mapping_delegates_the_actual_projection(aa, monkeypatch, comparison, slot, projection):
    assert aa.projection(comparison, slot) == projection
    settings = {"track_io_timing": "on", "track_wal_io_timing": "on", "wal_sync_method": "open_datasync"}
    preflight = Mock(return_value={"settings": settings})
    delegate = Mock(return_value={"mode": projection, "sentinel": "unchanged child",
                                  "statistics_metadata": {"settings": settings.copy()}})
    monkeypatch.setattr(aa, "preflight", preflight)
    monkeypatch.setattr(aa.control, "child", delegate)
    result = aa.child("owned-schema", projection, comparison, slot, "raw", 1000, 256, diagnostics=True)
    preflight.assert_called_once_with("owned-schema", True)
    delegate.assert_called_once_with("owned-schema", projection, "raw", 1000, 256, True)
    assert result["mode"] == projection
    assert result["sentinel"] == "unchanged child"
    assert result["session_settings"] == settings


@pytest.mark.parametrize("fault,diagnostics", [("mode", False), ("flags", False), ("flags", True)])
def test_child_rejects_mismatched_delegated_projection_or_timing_flags(aa, monkeypatch, fault, diagnostics):
    expected = "on" if diagnostics else "off"
    settings = {"track_io_timing": expected, "track_wal_io_timing": expected}
    returned_settings = settings.copy()
    if fault == "flags":
        returned_settings["track_wal_io_timing"] = "off" if diagnostics else "on"
    monkeypatch.setattr(aa, "preflight", Mock(return_value={"settings": settings}))
    monkeypatch.setattr(aa.control, "child", Mock(return_value={
        "mode": "full" if fault == "mode" else "id", "statistics_metadata": {"settings": returned_settings}}))
    with pytest.raises(ValueError, match="projection|timing flags"):
        aa.child("owned-schema", "id", "aa-id", "A", "raw", 1000, 256, diagnostics)
    aa.control.psycopg.connect.assert_not_called()


@pytest.mark.parametrize("comparison,slot,actual", [("ab", "B", "full"), ("aa-id", "A", "full"),
                                                       ("unknown", "A", "id"), ("ab", "unknown", "id")])
def test_invalid_mapping_never_delegates_or_connects(aa, monkeypatch, comparison, slot, actual):
    delegate = Mock(side_effect=AssertionError("Invalid mapping reached child"))
    monkeypatch.setattr(aa.control, "child", delegate)
    with pytest.raises((ValueError, RuntimeError)):
        aa.child("owned-schema", actual, comparison, slot, "raw", 1000, 256)
    delegate.assert_not_called()
    aa.control.psycopg.connect.assert_not_called()


@pytest.mark.parametrize("condition,rows,body", [
    ("checkpoint", 1000, 256), ("raw", 1001, 256), ("raw", 1000, 255),
    ("raw", 1000, 16384), ("raw", 10000, 256),
])
def test_invalid_child_case_fails_before_preflight_delegation_or_connect(aa, monkeypatch, condition, rows, body):
    preflight = Mock(side_effect=AssertionError("Invalid case reached preflight"))
    delegate = Mock(side_effect=AssertionError("Invalid case reached child"))
    monkeypatch.setattr(aa, "preflight", preflight)
    monkeypatch.setattr(aa.control, "child", delegate)
    with pytest.raises((ValueError, RuntimeError)):
        aa.child("owned-schema", "id", "aa-id", "A", condition, rows, body)
    preflight.assert_not_called()
    delegate.assert_not_called()
    aa.control.psycopg.connect.assert_not_called()


@pytest.mark.parametrize("kind", ["file", "broken symlink"])
def test_existing_output_is_preserved_and_refused_before_connect(aa, tmp_path, kind):
    output = tmp_path / "existing.json"
    target = tmp_path / "missing-target.json"
    if kind == "file":
        output.write_bytes(b"existing raw data must remain unchanged\n")
    else:
        output.symlink_to(target)
    arguments = SimpleNamespace(output=str(output), pairs=5, diagnostics=False, reverse_order=False,
                                smoke=True, sample_timeout=120, condition=None)
    with pytest.raises(FileExistsError):
        aa.benchmark(arguments)
    if kind == "file":
        assert output.read_bytes() == b"existing raw data must remain unchanged\n"
    else:
        assert output.is_symlink() and output.readlink() == target
        assert not target.exists()
    aa.control.psycopg.connect.assert_not_called()


@pytest.mark.parametrize("entry", ["benchmark", "child"])
@pytest.mark.parametrize("variable,value", [("IDDQUEUE_TEST_DATABASE", "yes"), ("PGHOST", " "),
                                            ("PGDATABASE", None)])
def test_missing_dedicated_opt_in_fails_before_delegation_or_connect(aa, monkeypatch, entry, variable, value):
    if value is None:
        monkeypatch.delenv(variable)
    else:
        monkeypatch.setenv(variable, value)
    delegate = Mock(side_effect=AssertionError("Missing opt-in reached child"))
    monkeypatch.setattr(aa.control, "child", delegate)
    with pytest.raises(RuntimeError, match="dedicated"):
        if entry == "benchmark":
            aa.benchmark(SimpleNamespace())
        else:
            aa.child("owned-schema", "id", "aa-id", "B", "raw", 1000, 256)
    delegate.assert_not_called()
    aa.control.psycopg.connect.assert_not_called()


def test_summary_uses_arm_ratios_and_excludes_warmups_without_losing_orientation(aa):
    data = samples({"ab": [(100, 200), (1000, 500), (200, 800), (2000, 2000), (3000, 3000)]})
    summary = aa.summaries(list(reversed(data)))
    for condition in ("raw", "warm"):
        for metric in METRICS:
            comparison = summary[condition][metric]["comparisons"]["ab"]
            assert comparison["ratios"] == [2, 0.5, 4, 1, 1]
            assert comparison["median_log_ratio"] == pytest.approx(0)
            assert comparison["median_paired_percent"] == pytest.approx(0)
            assert comparison["ratio_of_medians"] == pytest.approx(0.8)
            assert comparison["minimum"] == 0.5
            assert comparison["maximum"] == 4
            for name in ("aa-id", "aa-full"):
                assert summary[condition][metric]["comparisons"][name]["ratios"] == [1] * 5


@pytest.mark.parametrize("fault", ["empty", "missing slot", "missing comparison", "missing block", "duplicate",
                                  "actual projection", "child mode", "claim order", "scan order", "warmup trace"])
def test_summary_rejects_incomparable_or_incomplete_samples(aa, fault):
    data = samples()
    if fault == "empty":
        data = []
    elif fault == "missing slot":
        data.pop(0)
    elif fault == "missing comparison":
        data = [item for item in data if item["comparison"] != "aa-full"]
    elif fault == "missing block":
        data = [item for item in data if item["block"] != 2]
    elif fault == "duplicate":
        data.append(copy.deepcopy(data[0]))
    elif fault == "actual projection":
        data[0]["actual_projection"] = "id"
    elif fault == "child mode":
        data[0]["mode"] = "id"
    elif fault == "claim order":
        data[0]["claimed_ids"] = [3, 2, 1]
    elif fault == "scan order":
        data[0]["scan_order_sha256"] = "different ordered scan"
    else:
        next(item for item in data if item["warmup"])["claimed_ids"] = [3, 2, 1]
    with pytest.raises((ValueError, RuntimeError)):
        aa.summaries(data)


@pytest.mark.parametrize("rate", [0, -1, float("nan"), float("inf")])
def test_summary_rejects_nonpositive_or_nonfinite_rates(aa, rate):
    data = samples()
    data[0]["block499_per_second"] = rate
    with pytest.raises((ValueError, RuntimeError)):
        aa.summaries(data)


@pytest.mark.parametrize("ratio,resolved", [(0.95, True), (0.9500001, False), (1.05, True), (1.0499999, False)])
def test_calibration_threshold_is_rate_percent_including_negative_five_percent(aa, ratio, resolved):
    summary = aa.summaries(samples({"ab": [(100, 100 * ratio)] * 5}))
    result = aa.calibration([summary, copy.deepcopy(summary)])
    for condition in ("raw", "warm"):
        for metric in METRICS:
            assert result[condition][metric]["resolved"] is resolved
            assert result[condition][metric]["primary"] is (metric == "block499_per_second")


@pytest.mark.parametrize("control", ["aa-id", "aa-full"])
def test_log_envelope_uses_every_aa_pair_and_both_projections(aa, control):
    data = samples({"ab": [(100, 90)] * 5, control: [(100, 100)] * 4 + [(100, 50)]})
    summary = aa.summaries(data)
    for condition in ("raw", "warm"):
        window = summary[condition]["block499_per_second"]
        assert window["aa_envelope_log"] == pytest.approx(abs(math.log(0.5)))
        assert window["ab_above_observed_aa"] is False
        assert window["resolved_within_run"] is False


def test_log_envelope_requires_strict_exceedance(aa):
    summary = aa.summaries(samples({"ab": [(100, 90)] * 5, "aa-id": [(100, 90)] * 5}))
    assert summary["raw"]["block499_per_second"]["ab_above_observed_aa"] is False
    assert aa.calibration([summary, summary])["raw"]["block499_per_second"]["resolved"] is False


def test_aa_envelopes_remain_separate_for_each_condition_and_phase(aa):
    data = samples()
    next(item for item in data if item["condition"] == "raw" and item["comparison"] == "aa-id"
         and item["block"] == 4 and item["slot"] == "B")["block499_per_second"] = 50
    summary = aa.summaries(data)
    result = aa.calibration([summary, summary])
    assert result["raw"]["block499_per_second"]["resolved"] is False
    assert result["warm"]["block499_per_second"]["resolved"] is True
    assert result["raw"]["block500_per_second"]["resolved"] is True


@pytest.mark.parametrize("second_rates", [
    {"ab": [(100, 110)] * 5},
    {"ab": [(100, 98)] * 5},
    {"ab": [(100, 90)] * 5, "aa-full": [(100, 50)] * 5},
])
def test_calibration_requires_same_sign_and_both_runs_to_clear_their_envelope(aa, second_rates):
    first = aa.summaries(samples())
    second = aa.summaries(samples(second_rates))
    result = aa.calibration([first, second])
    assert result["raw"]["block499_per_second"]["resolved"] is False


def test_secondary_window_cannot_replace_the_primary_endpoint(aa):
    data = samples()
    for item in data:
        if not item["warmup"] and item["comparison"] == "ab" and item["slot"] == "B":
            item["block499_per_second"] = 100
    summary = aa.summaries(data)
    result = aa.calibration([summary, summary])
    for condition in ("raw", "warm"):
        assert result[condition]["block499_per_second"]["primary"] is True
        assert result[condition]["block499_per_second"]["resolved"] is False
        assert result[condition]["block500_per_second"]["primary"] is False
        assert result[condition]["block500_per_second"]["resolved"] is True


def test_complete_report_calibration_revalidates_samples_and_recomputes_summary(aa, monkeypatch):
    reports = complete_reports(aa)
    for report in reports:
        report["summary"] = {"forged cached result": "must not be trusted"}
    validator = Mock(wraps=aa.validate_samples)
    monkeypatch.setattr(aa, "validate_samples", validator)
    expected = aa.calibration([aa.summaries(report["samples"]) for report in reports])
    actual = aa.calibrate_reports(reports)
    assert actual == expected
    assert validator.call_count == 2
    for report, invocation in zip(reports, validator.call_args_list):
        assert invocation.args == (report["samples"],)
        assert invocation.kwargs == dict(pairs=5, diagnostics=False, reverse_order=report["reverse_order"], rows=10000)
    aa.control.psycopg.connect.assert_not_called()


@pytest.mark.parametrize("fault", [
    "missing plan", "malformed plan", "missing warmup", "extra sample", "smoke", "cross source", "child source",
    "cross settings", "child settings", "child timing flags", "cross runtime", "cross run scan", "cross run claims",
    "same order", "partial", "schema",
])
def test_report_calibration_rejects_incomplete_smoke_or_mixed_provenance(aa, fault):
    reports = complete_reports(aa)
    target = reports[1]
    if fault == "missing plan":
        del target["schedule"]
    elif fault == "malformed plan":
        target["schedule"][0]["actual_projection"] = "id"
    elif fault == "missing warmup":
        target["samples"].pop(0)
    elif fault == "extra sample":
        target["samples"].append(copy.deepcopy(target["samples"][-1]))
    elif fault == "smoke":
        for item in target["samples"]:
            item["data"] = {"rows": 1000, "body_bytes": 256}
            item["scan_rows"] = 1000
            item["state_counts"] = {"done": 1000}
    elif fault == "cross source":
        target["runtime_sha256"] = "a" * 64
    elif fault == "child source":
        target["samples"][0]["source_hashes"]["script_sha256"] = "a" * 64
    elif fault == "cross settings":
        target["statistics_metadata"]["settings"]["shared_buffers"] = "32768"
    elif fault == "child settings":
        target["samples"][0]["session_settings"]["shared_buffers"] = "32768"
    elif fault == "child timing flags":
        target["samples"][0]["statistics_metadata"]["settings"]["track_io_timing"] = "on"
    elif fault == "cross runtime":
        target["runtime"]["python"] = "another runtime"
    elif fault == "cross run scan":
        for item in target["samples"]:
            item["scan_order_sha256"] = "another internally consistent scan"
    elif fault == "cross run claims":
        for item in target["samples"]:
            item["claimed_ids"] = list(reversed(item["claimed_ids"]))
    elif fault == "same order":
        target["reverse_order"] = False
    elif fault == "partial":
        target["status"] = "started"
    else:
        reports[1] = []
    with pytest.raises((ValueError, KeyError, TypeError)):
        aa.calibrate_reports(reports)
    aa.control.psycopg.connect.assert_not_called()
