"""Read-only inventory and capacity report for the isolated KVM lab.

The tool never defines, starts, stops, deletes, snapshots or edits a guest.
It is safe to run before an operator uses virt-manager or ``virtlab.py``.
Unavailable privileged libvirt information is reported as a finding rather
than being guessed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from resource_plan import load_plan, profile_summary

READ_ONLY_VIRSH = {"list", "domstate", "snapshot-list", "net-list", "net-dumpxml"}


def virsh_read(uri: str, *args: str) -> dict:
    if not args or args[0] not in READ_ONLY_VIRSH:
        raise ValueError(f"unsupported non-read-only virsh request: {args}")
    completed = subprocess.run(
        ["virsh", "-c", uri, *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    return {
        "command": ["virsh", "-c", uri, *args],
        "returncode": completed.returncode,
        "stdout": completed.stdout.strip(),
        "stderr": completed.stderr.strip(),
    }


def host_report(pool: Path) -> dict:
    memory_kib = None
    try:
        for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
            if line.startswith("MemAvailable:"):
                memory_kib = int(line.split()[1])
                break
    except (OSError, ValueError):
        pass
    disk = shutil.disk_usage(pool) if pool.exists() else None
    return {
        "cpu_count": os.cpu_count(),
        "available_memory_gib": round(memory_kib / 1024 / 1024, 2) if memory_kib else None,
        "pool": str(pool),
        "pool_exists": pool.is_dir(),
        "pool_free_gib": round(disk.free / 2**30, 2) if disk else None,
    }


def media_report(root: Path, hash_media: bool = False) -> list[dict]:
    if not root.is_dir():
        raise ValueError(f"media directory does not exist: {root}")
    records = []
    for path in sorted(root.rglob("*.iso")):
        if path.is_symlink() or not path.is_file():
            continue
        item = {"path": str(path.resolve()), "name": path.name, "bytes": path.stat().st_size}
        if hash_media:
            digest = hashlib.sha256()
            with path.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
            item["sha256"] = digest.hexdigest()
        records.append(item)
    return records


def plan_report() -> dict:
    plan = load_plan()
    return {"host": {"memory_gib": plan["host_memory_gib"], "reserve_gib": plan["host_reserve_gib"]},
            "guests": plan["guests"], "profiles": profile_summary(plan)}


def guest_report(uri: str, snapshots: bool = False) -> dict:
    listing = virsh_read(uri, "list", "--all", "--name")
    names = [line for line in listing["stdout"].splitlines() if line]
    result = {"inventory": listing, "guests": []}
    for name in names:
        state = virsh_read(uri, "domstate", name)
        item = {"name": name, "state": state}
        if snapshots:
            item["snapshots"] = virsh_read(uri, "snapshot-list", name, "--name")
        result["guests"].append(item)
    return result


def network_report(uri: str) -> dict:
    listing = virsh_read(uri, "net-list", "--all", "--name")
    networks = [line for line in listing["stdout"].splitlines() if line]
    return {"inventory": listing,
            "networks": [{"name": name, "xml": virsh_read(uri, "net-dumpxml", name)} for name in networks]}


def build_report(args: argparse.Namespace) -> dict:
    report = {"read_only": True, "host": host_report(args.pool), "plan": plan_report()}
    if args.media:
        report["media"] = media_report(args.media, args.hash_media)
    if args.section in {"guests", "all"}:
        try:
            report["libvirt"] = guest_report(args.uri, args.snapshots)
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            report["libvirt"] = {"unavailable": str(exc)}
    if args.section in {"networks", "all"}:
        try:
            report["networks"] = network_report(args.uri)
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            report["networks"] = {"unavailable": str(exc)}
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("section", nargs="?", choices=("all", "guests", "networks"), default="all")
    parser.add_argument("--media", type=Path, help="inventory ISO files below this directory")
    parser.add_argument("--hash-media", action="store_true", help="calculate SHA-256 for each discovered ISO")
    parser.add_argument("--pool", type=Path, default=Path("/var/lib/libvirt/images"))
    parser.add_argument("--uri", default="qemu:///system")
    parser.add_argument("--snapshots", action="store_true", help="include read-only snapshot lists")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of the concise report")
    args = parser.parse_args()
    report = build_report(args)
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"read_only: {report['read_only']}")
        print(f"host: {report['host']}")
        print(f"profiles: {report['plan']['profiles']}")
        if "media" in report:
            print(f"media_count: {len(report['media'])}")
        for key in ("libvirt", "networks"):
            if key in report:
                print(f"{key}: {'unavailable' if 'unavailable' in report[key] else 'collected'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
