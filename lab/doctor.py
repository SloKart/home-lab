#!/usr/bin/env python3
"""Read-only host and lab readiness diagnostic; never starts or edits guests."""
from __future__ import annotations

import argparse
import ipaddress
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED_GUESTS = {"DC01", "WS01"}
LAB_NETWORKS = tuple(ipaddress.ip_network(value) for value in ("10.10.10.0/24", "10.10.20.0/24", "10.10.30.0/24", "10.10.99.0/24", "10.10.250.0/24"))


def run_command(command: list[str], timeout: int = 5) -> dict:
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
        return {"command": command, "returncode": completed.returncode, "stdout": completed.stdout.strip(), "stderr": completed.stderr.strip()}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"command": command, "returncode": None, "stdout": "", "stderr": str(exc)}


def result(name: str, status: str, detail: str) -> dict:
    return {"name": name, "status": status, "detail": detail}


def route_check() -> dict:
    probe = run_command(["ip", "-j", "-4", "route", "show", "table", "all"])
    if probe["returncode"] != 0:
        return result("host routes", "BLOCK", probe["stderr"] or "route inspection failed")
    try:
        routes = json.loads(probe["stdout"])
    except json.JSONDecodeError as exc:
        return result("host routes", "BLOCK", f"invalid route JSON: {exc}")
    overlaps = []
    for route in routes:
        destination = route.get("dst")
        if not destination or destination == "default":
            continue
        try:
            candidate = ipaddress.ip_network(destination, strict=False)
        except ValueError:
            continue
        if any(candidate.overlaps(network) for network in LAB_NETWORKS):
            overlaps.append(destination)
    return result("host routes", "BLOCK" if overlaps else "PASS", f"lab overlaps={overlaps or 'none'}")


def readiness(uri: str = "qemu:///system") -> dict:
    checks = [result("KVM device", "PASS" if os.access("/dev/kvm", os.R_OK | os.W_OK) else "BLOCK", "/dev/kvm")]
    guests = run_command(["virsh", "-c", uri, "list", "--all", "--name"])
    if guests["returncode"] != 0:
        detail = guests["stderr"] or "libvirt inventory failed"
        status = "AUTH-BLOCKED" if "auth" in detail.lower() or "permission" in detail.lower() else "BLOCK"
        checks.append(result("libvirt system inventory", status, detail))
        visible = []
    else:
        visible = [line for line in guests["stdout"].splitlines() if line]
        missing = sorted(REQUIRED_GUESTS - set(visible))
        checks.append(result("libvirt system inventory", "PASS" if not missing else "BLOCK", f"visible={visible}; missing_required={missing}"))
    ovs = run_command(["ovs-vsctl", "--timeout=5", "show"])
    if ovs["returncode"] != 0:
        detail = ovs["stderr"] or "OVS inspection failed"
        status = "AUTH-BLOCKED" if "permission" in detail.lower() or "denied" in detail.lower() else "BLOCK"
        checks.append(result("Open vSwitch inspection", status, detail))
    else:
        checks.append(result("Open vSwitch inspection", "PASS", "ovs-vsctl show succeeded"))
    checks.append(route_check())
    return {"read_only": True, "uri": uri, "visible_guests": visible, "checks": checks,
            "ready": all(check["status"] == "PASS" for check in checks)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uri", default="qemu:///system")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true", help="return nonzero when the host is not ready")
    args = parser.parse_args()
    report = readiness(args.uri)
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        for check in report["checks"]:
            print(f"{check['status']:12} {check['name']}: {check['detail']}")
        print("READY" if report["ready"] else "NOT READY")
    return int(args.strict and not report["ready"])


if __name__ == "__main__":
    raise SystemExit(main())
