"""Validate the Group Policy inventory without contacting Active Directory."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

PLAN = Path(__file__).with_name("gpo-inventory.json")
ALLOWED_STATUS = {"source-implemented", "company-package-implemented", "planned"}
FORBIDDEN_TARGETS = {"DC=ad,DC=slokart,DC=lab", "Default Domain Policy", "Default Domain Controllers Policy"}


def load(path: Path = PLAN) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate(plan: dict) -> dict:
    if plan.get("domain") != "ad.slokart.lab":
        raise ValueError("unexpected lab domain")
    policies = plan.get("policies", [])
    names = [policy.get("name") for policy in policies]
    if len(names) != len(set(names)):
        raise ValueError("duplicate GPO name")
    for policy in policies:
        if policy.get("status") not in ALLOWED_STATUS:
            raise ValueError(f"invalid GPO status: {policy.get('name')}")
        if policy.get("target") in FORBIDDEN_TARGETS or not policy.get("target", "").startswith("OU="):
            raise ValueError(f"unsafe GPO target: {policy.get('name')}")
        if not policy.get("controls") or not policy.get("validation"):
            raise ValueError(f"GPO needs controls and validation: {policy.get('name')}")
        if policy["status"] == "planned" and "source-implemented" in policy.get("controls", []):
            raise ValueError(f"planned GPO cannot claim implementation: {policy.get('name')}")
    implemented = sum(policy["status"] != "planned" for policy in policies)
    return {"policies": len(policies), "implemented_source_or_package": implemented, "planned": len(policies) - implemented}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=PLAN)
    args = parser.parse_args()
    print(json.dumps(validate(load(args.plan)), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
