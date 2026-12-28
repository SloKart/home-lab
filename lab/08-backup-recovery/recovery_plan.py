"""Validate recovery objectives and evidence requirements offline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

PLAN = Path(__file__).with_name("recovery-plan.json")
REQUIRED_SERVICES = {"DC01 AD/DNS", "FS01 shares", "WS01/WS02", "LNX01", "Monitoring"}


def load(path: Path = PLAN) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate(plan: dict) -> dict:
    if plan.get("private_storage_required") is not True:
        raise ValueError("recovery material must use private storage")
    if plan.get("snapshots_are_backups") is not False:
        raise ValueError("snapshots must not be treated as backups")
    if plan.get("operator_approval_required_before_restore") is not True:
        raise ValueError("restore requires operator approval")
    services = plan.get("services", [])
    names = [service.get("service") for service in services]
    if set(names) != REQUIRED_SERVICES or len(names) != len(set(names)):
        raise ValueError("recovery plan must cover each required service exactly once")
    for service in services:
        if not isinstance(service.get("rto_hours"), int) or service["rto_hours"] <= 0:
            raise ValueError(f"invalid RTO: {service.get('service')}")
        if not isinstance(service.get("rpo_hours"), int) or service["rpo_hours"] <= 0:
            raise ValueError(f"invalid RPO: {service.get('service')}")
        if len(service.get("sources", [])) < 2:
            raise ValueError(f"recovery needs independent sources: {service.get('service')}")
        if len(service.get("restore_steps", [])) < 3:
            raise ValueError(f"recovery needs validation steps: {service.get('service')}")
        if not any("verif" in step.lower() or "validat" in step.lower() for step in service["restore_steps"]):
            raise ValueError(f"recovery needs an explicit validation step: {service.get('service')}")
    forbidden = set(plan.get("forbidden_shortcuts", []))
    if "snapshot-only-restore" not in forbidden or "publishing-recovery-keys" not in forbidden:
        raise ValueError("forbidden recovery shortcuts are incomplete")
    return {
        "services": len(services),
        "max_rto_hours": max(service["rto_hours"] for service in services),
        "max_rpo_hours": max(service["rpo_hours"] for service in services),
        "private_storage_required": True,
        "snapshots_are_backups": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=PLAN)
    args = parser.parse_args()
    print(json.dumps(validate(load(args.plan)), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
