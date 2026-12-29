"""Audit the universal lock and the actual uv/bundled build backend (Python 3.11+)."""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def check_report(output):
    report = json.loads(output)
    keys = {"schema", "summary", "vulnerabilities", "adverse_statuses"}
    if not isinstance(report, dict) or set(report) != keys or report["schema"] != {"version": "preview"}:
        raise ValueError("Unknown uv audit JSON schema")
    summary = report["summary"]
    counts = {"audited_packages", "vulnerabilities", "adverse_statuses"}
    if not isinstance(summary, dict) or set(summary) != counts:
        raise ValueError("Unknown uv audit summary")
    if any(type(summary[key]) is not int or summary[key] < 0 for key in counts):
        raise ValueError("Invalid uv audit counts")
    if not summary["audited_packages"]:
        raise ValueError("uv audit checked no packages")
    for kind in ("vulnerabilities", "adverse_statuses"):
        if not isinstance(report[kind], list) or len(report[kind]) != summary[kind]:
            raise ValueError("Inconsistent uv audit findings")
        if summary[kind]:
            raise ValueError(f"uv audit reported {kind}")
    return summary["audited_packages"]


def build_manifest(config, version):
    build = config["build-system"]
    if build.get("build-backend") != "uv_build" or build.get("backend-path"):
        raise ValueError("Audit requires the standard bundled uv_build backend")
    requirements = build["requires"]
    if not isinstance(requirements, list) or not requirements or not all(isinstance(r, str) for r in requirements):
        raise ValueError("Invalid build-system requirements")
    if re.fullmatch(r"\d+\.\d+\.\d+", version) is None:
        raise ValueError("Audit requires a stable uv version")
    # Intersect the actual bundled version with every declared build requirement.
    dependencies = [*requirements, f"uv=={version}", f"uv_build=={version}"]
    return (
        "# /// script\n"
        f"# requires-python = {json.dumps(config['project']['requires-python'])}\n"
        f"# dependencies = {json.dumps(dependencies)}\n"
        "# ///\n"
    )


def run_audit(command, root):
    print("Running:", " ".join(map(str, command)), flush=True)
    environment = os.environ.copy()
    for key in ("UV_NO_DEV", "UV_NO_GROUP", "UV_NO_DEFAULT_GROUPS", "UV_PROJECT", "UV_WORKING_DIR"):
        environment.pop(key, None)
    try:
        result = subprocess.run(command, cwd=root, env=environment, text=True, stdout=subprocess.PIPE, check=False)
        # stderr is inherited, preserving native warnings and service errors.
        print(result.stdout, end="", flush=True)
        if result.returncode:
            raise ValueError(f"uv audit exited with status {result.returncode}")
        print(f"Verified {check_report(result.stdout)} audited packages", flush=True)
        return True
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Audit failed: {error}", file=sys.stderr)
        return False


def audit_dependencies(root, config, uv="uv"):
    lock = root / "uv.lock"
    before = lock.read_bytes()
    failed = not run_audit([uv, "audit", "--locked", "--output-format", "json"], root)
    try:
        result = subprocess.run([uv, "--version"], text=True, stdout=subprocess.PIPE, check=True)
        parts = result.stdout.split()
        if len(parts) < 2 or parts[0] != "uv":
            raise ValueError("Unrecognized uv version output")
        manifest = build_manifest(config, parts[1])
        with tempfile.TemporaryDirectory(prefix="iddqueue-build-audit-") as directory:
            script = Path(directory) / "build.py"
            script.write_text(manifest)
            failed |= not run_audit([uv, "audit", "--script", str(script), "--output-format", "json"], root)
    except (KeyError, TypeError, OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Build tools audit failed: {error}", file=sys.stderr)
        failed = True
    if lock.read_bytes() != before:
        print("Audit changed uv.lock", file=sys.stderr)
        failed = True
    return int(failed)


def read_project(path):
    if sys.version_info < (3, 11):
        raise RuntimeError("Dependency audit requires Python 3.11+ for stdlib TOML support")
    import tomllib

    return tomllib.loads(path.read_text())


def main():
    root = Path(__file__).resolve().parents[1]
    try:
        return audit_dependencies(root, read_project(root / "pyproject.toml"), os.environ.get("UV", "uv"))
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Audit failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
