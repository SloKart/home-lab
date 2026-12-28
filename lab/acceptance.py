#!/usr/bin/env python3
"""Run the safe offline acceptance checks and emit a concise evidence report."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def command_result(name: str, command: list[str], cwd: Path = ROOT) -> dict:
    completed = subprocess.run(command, cwd=cwd, text=True, capture_output=True)
    output = (completed.stdout + completed.stderr).strip()
    return {
        "name": name,
        "command": command,
        "status": "PASS" if completed.returncode == 0 else "FAIL",
        "returncode": completed.returncode,
        "output": output[-4000:],
    }


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def artifact_result(path: Path, required: bool) -> dict:
    sidecar = path.with_suffix(path.suffix + ".sha256")
    if not path.exists() or not sidecar.exists():
        return {
            "name": "company ISO checksum",
            "status": "FAIL" if required else "SKIP",
            "artifact": str(path),
            "reason": "ISO or sidecar is not present",
        }
    expected_line = sidecar.read_text(encoding="ascii").strip().split()
    expected = expected_line[0] if expected_line else ""
    actual = sha256(path)
    return {
        "name": "company ISO checksum",
        "status": "PASS" if expected == actual else "FAIL",
        "artifact": str(path),
        "expected": expected,
        "actual": actual,
    }


def build_report(artifact: Path | None = None, require_artifact: bool = False) -> dict:
    checks = [
        command_result("checks test suite", [sys.executable, "-m", "unittest", "discover", "-s", "checks", "-q"]),
        command_result("lab test suite", [sys.executable, "-m", "unittest", "discover", "-s", "lab", "-q"]),
        command_result("Python compilation", [sys.executable, "-m", "compileall", "-q", "checks", "lab"]),
        command_result("credential safety scan", [sys.executable, "lab/security_scan.py"]),
    ]
    for script in sorted((ROOT / "lab" / "01-virtualization-kvm").glob("*.sh")):
        checks.append(command_result(f"shell syntax: {script.name}", ["bash", "-n", str(script)]))
    if artifact is not None:
        checks.append(artifact_result(artifact.resolve(), require_artifact))
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        commit = "unavailable"
    failed = [check for check in checks if check["status"] == "FAIL"]
    return {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "repository": str(ROOT),
        "commit": commit,
        "checks": checks,
        "summary": {
            "total": len(checks),
            "passed": sum(check["status"] == "PASS" for check in checks),
            "skipped": sum(check["status"] == "SKIP" for check in checks),
            "failed": len(failed),
            "result": "FAIL" if failed else "PASS",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, help="optional company ISO to verify with its .sha256 sidecar")
    parser.add_argument("--require-artifact", action="store_true", help="fail when --artifact is absent")
    parser.add_argument("--json", type=Path, help="write the full JSON report to this path")
    args = parser.parse_args()
    if args.require_artifact and args.artifact is None:
        parser.error("--require-artifact requires --artifact")
    report = build_report(args.artifact, args.require_artifact)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for check in report["checks"]:
        print(f"{check['status']:4} {check['name']}")
    summary = report["summary"]
    print(f"{summary['result']}: {summary['passed']} passed, {summary['skipped']} skipped, {summary['failed']} failed")
    if args.json:
        print(f"Report: {args.json}")
    return int(summary["failed"] != 0)


if __name__ == "__main__":
    raise SystemExit(main())
