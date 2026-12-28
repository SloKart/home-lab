#!/usr/bin/env python3
"""Create a portable, sanitized offline validation bundle."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAFE_FILES = (
    "README.md",
    "docs/VALIDATION-STATUS.md",
    "docs/STALL-RECORD.md",
    "docs/LIVE-EVIDENCE-CHECKLIST.md",
    "lab/02-network-firewall-vpn/network-plan.json",
    "lab/03-windows-ad-gpo/gpo-inventory.json",
    "lab/05-siem-and-ir/events.csv",
    "lab/08-backup-recovery/recovery-plan.json",
    "lab/09-operations/tickets.csv",
    "lab/10-assets/assets.csv",
)


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def build_bundle(output: Path, acceptance: Path | None = None, dashboard: Path | None = None) -> list[str]:
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"refusing to overwrite existing bundle: {output}")
    entries: dict[str, bytes] = {}
    readme = (
        "SloKart Home Lab offline evidence bundle\n"
        f"Generated UTC: {dt.datetime.now(dt.timezone.utc).isoformat()}\n"
        "Classification: OFFLINE / SYNTHETIC; no live evidence is included.\n"
        "This bundle excludes installation media, virtual disks, host diagnostics, credentials, keys and raw logs.\n"
    )
    entries["BUNDLE-README.txt"] = readme.encode("utf-8")
    for relative in SAFE_FILES:
        path = ROOT / relative
        if path.is_file():
            entries[relative] = path.read_bytes()
    for label, path in (("acceptance/offline-acceptance.json", acceptance), ("dashboard/home-lab-dashboard.html", dashboard)):
        if path and path.is_file():
            entries[label] = path.read_bytes()
    manifest = "".join(f"{sha256(content)}  {name}  {len(content)}\n" for name, content in sorted(entries.items()))
    entries["MANIFEST.sha256"] = manifest.encode("ascii")
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in sorted(entries.items()):
            archive.writestr(name, content)
    return sorted(entries)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--acceptance-report", type=Path)
    parser.add_argument("--dashboard", type=Path)
    args = parser.parse_args()
    entries = build_bundle(args.output, args.acceptance_report, args.dashboard)
    print(f"Wrote {args.output} with {len(entries)} entries")
    print(f"Bundle SHA-256: {sha256(args.output.read_bytes())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
