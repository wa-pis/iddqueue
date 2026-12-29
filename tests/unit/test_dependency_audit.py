"""Dependency maintenance must fail closed without losing either audit scope."""

import importlib.util
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

spec = importlib.util.spec_from_file_location(
    "audit_dependencies", Path(__file__).resolve().parents[2] / "scripts/audit_dependencies.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def clean_report(count=54):
    return {
        "schema": {"version": "preview"},
        "summary": {"audited_packages": count, "vulnerabilities": 0, "adverse_statuses": 0},
        "vulnerabilities": [],
        "adverse_statuses": [],
    }


def test_clean_report():
    assert checker.check_report(json.dumps(clean_report())) == 54


def test_audit_cannot_inherit_scope_exclusions_or_redirects(tmp_path, monkeypatch):
    exclusions = ("UV_NO_DEV", "UV_NO_GROUP", "UV_NO_DEFAULT_GROUPS", "UV_PROJECT", "UV_WORKING_DIR")
    for key in exclusions:
        monkeypatch.setenv(key, "true")
    monkeypatch.setenv("UV_CACHE_DIR", str(tmp_path / "cache"))

    def run(command, **kwargs):
        assert all(key not in kwargs["env"] for key in exclusions)
        assert kwargs["env"]["UV_CACHE_DIR"] == str(tmp_path / "cache")
        assert "stderr" not in kwargs
        return SimpleNamespace(returncode=0, stdout=json.dumps(clean_report()))

    monkeypatch.setattr(checker.subprocess, "run", run)
    assert checker.run_audit(["uv", "audit"], tmp_path) is True
    assert all(checker.os.environ[key] == "true" for key in exclusions)


@pytest.mark.parametrize("kind", ["vulnerabilities", "adverse_statuses"])
def test_findings_fail_even_when_native_command_succeeds(tmp_path, monkeypatch, capsys, kind):
    report = clean_report()
    report[kind] = [{"name": "untrusted", "status": "quarantined"}]
    report["summary"][kind] = 1
    monkeypatch.setattr(checker.subprocess, "run", lambda *a, **k: SimpleNamespace(
        returncode=0, stdout=json.dumps(report)))
    assert checker.run_audit(["uv", "audit"], tmp_path) is False
    assert kind in capsys.readouterr().err


@pytest.mark.parametrize("change", [
    lambda r: r.update(schema={"version": "2"}),
    lambda r: r.update(unrecognized=True),
    lambda r: r.pop("summary"),
    lambda r: r["summary"].update(audited_packages=True),
    lambda r: r["summary"].update(audited_packages=0),
    lambda r: r["summary"].update(vulnerabilities=-1),
    lambda r: r["summary"].update(adverse_statuses=1),
    lambda r: r.update(adverse_statuses={}),
])
def test_unrecognized_or_inconsistent_report_is_rejected(change):
    report = clean_report()
    change(report)
    with pytest.raises(ValueError):
        checker.check_report(json.dumps(report))


@pytest.mark.parametrize("output", ["service unavailable", "null", "[]"])
def test_non_report_output_is_rejected(output):
    with pytest.raises(ValueError):
        checker.check_report(output)


@pytest.fixture
def project(tmp_path):
    (tmp_path / "uv.lock").write_text("original lock\n")
    config = {
        "project": {"requires-python": ">=3.10,<4"},
        "build-system": {"build-backend": "uv_build", "requires": ["uv_build>=0.14.0,<0.15"]},
    }
    return tmp_path, config


@pytest.mark.parametrize("failure", ["root exit", "root network", "build exit", "lock mutation", None])
def test_both_scopes_are_attempted_and_temporary_manifest_is_removed(project, monkeypatch, capsys, failure):
    root, config = project
    commands = []
    scripts = []

    def run(command, **kwargs):
        commands.append(command)
        if command[1:] == ["--version"]:
            return SimpleNamespace(returncode=0, stdout="uv 0.14.0 (stable)\n")
        assert "stderr" not in kwargs  # Warnings must remain visible.
        if "--locked" in command:
            assert command == ["uv", "audit", "--locked", "--output-format", "json"]
            if failure == "root network":
                raise subprocess.TimeoutExpired(command, 1)
            if failure == "lock mutation":
                (root / "uv.lock").write_text("unexpected rewrite\n")
            return SimpleNamespace(returncode=2 if failure == "root exit" else 0,
                                   stdout=json.dumps(clean_report()))
        script = Path(command[command.index("--script") + 1])
        scripts.append(script)
        assert script.parent != root
        content = script.read_text()
        assert '# requires-python = ">=3.10,<4"' in content
        assert json.loads(content.split("# dependencies = ")[1].splitlines()[0]) == [
            "uv_build>=0.14.0,<0.15", "uv==0.14.0", "uv_build==0.14.0"]
        assert not script.with_suffix(".py.lock").exists()
        return SimpleNamespace(returncode=2 if failure == "build exit" else 0,
                               stdout=json.dumps(clean_report(2)))

    monkeypatch.setattr(checker.subprocess, "run", run)
    assert checker.audit_dependencies(root, config) == int(failure is not None)
    assert len([command for command in commands if "audit" in command]) == 2
    assert scripts and all(not script.parent.exists() for script in scripts)
    if failure != "lock mutation":
        assert (root / "uv.lock").read_text() == "original lock\n"
    if failure:
        assert "failed" in capsys.readouterr().err.lower() or failure == "lock mutation"


def test_other_backend_does_not_get_a_false_build_audit(project, monkeypatch, capsys):
    root, config = project
    config["build-system"]["build-backend"] = "other"
    monkeypatch.setattr(checker, "run_audit", lambda *a: True)
    monkeypatch.setattr(checker.subprocess, "run", lambda *a, **k: SimpleNamespace(stdout="uv 0.14.0"))
    assert checker.audit_dependencies(root, config) == 1
    assert "bundled uv_build" in capsys.readouterr().err


def test_python310_gets_an_explicit_toml_requirement(monkeypatch, tmp_path):
    monkeypatch.setattr(checker, "sys", SimpleNamespace(version_info=(3, 10)))
    with pytest.raises(RuntimeError, match=r"Python 3\.11\+"):
        checker.read_project(tmp_path / "unused.toml")
