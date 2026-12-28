"""Validate the declarative, offline network segmentation plan."""
from __future__ import annotations

import argparse
import ipaddress
import json
from pathlib import Path

PLAN = Path(__file__).with_name("network-plan.json")
REQUIRED_ZONES = {"MGMT", "CORP", "DMZ", "ATTACK", "WAN", "WG-ADMIN"}


def network(value: str) -> ipaddress._BaseNetwork:
    return ipaddress.ip_network(value, strict=False)


def address(value: str) -> ipaddress._BaseAddress:
    return ipaddress.ip_address(value)


def validate(plan: dict) -> dict:
    if plan.get("bridge") != "ovs-lab":
        raise ValueError("network must attach to ovs-lab")
    if plan.get("physical_uplink") is not False:
        raise ValueError("physical uplink must remain disabled")
    zones = plan.get("zones", [])
    by_name = {zone.get("name"): zone for zone in zones}
    if set(by_name) != REQUIRED_ZONES:
        raise ValueError("network plan must define exactly the six required zones")
    vlans = [zone["vlan"] for zone in zones if zone.get("vlan") is not None]
    if len(vlans) != len(set(vlans)):
        raise ValueError("VLAN IDs must be unique")
    networks = {name: network(zone["cidr"]) for name, zone in by_name.items()}
    for left_name, left in networks.items():
        for right_name, right in networks.items():
            if left_name < right_name and left.overlaps(right):
                raise ValueError(f"zone CIDRs overlap: {left_name} and {right_name}")
    for name, zone in by_name.items():
        cidr = networks[name]
        if address(zone["gateway"]) not in cidr:
            raise ValueError(f"gateway is outside {name}")
        dhcp = zone.get("dhcp")
        if dhcp:
            start, end = map(address, dhcp)
            if start not in cidr or end not in cidr or start > end:
                raise ValueError(f"invalid DHCP range for {name}")
        for field in ("firewall_address", "host_address"):
            if field in zone and address(zone[field]) not in cidr:
                raise ValueError(f"{field} is outside {name}")
    names = set(by_name)
    rules = plan.get("rules", [])
    if not rules or rules[-1].get("name") != "default-deny" or rules[-1].get("action") != "block":
        raise ValueError("default-deny must be the final blocking rule")
    for rule in rules:
        if rule.get("interface") not in names | {"any"}:
            raise ValueError(f"unknown rule interface: {rule.get('interface')}")
        if rule.get("action") not in {"allow", "block"}:
            raise ValueError(f"invalid rule action: {rule.get('action')}")
        if rule.get("log") is not True:
            raise ValueError(f"rule must log its decision: {rule.get('name')}")
        if rule.get("interface") == "ATTACK" and rule.get("action") == "allow":
            raise ValueError("ATTACK must not have an allow rule")
    if not any(rule.get("name") == "attack-quarantine" and rule.get("action") == "block" for rule in rules):
        raise ValueError("ATTACK quarantine rule is required")
    return {"zones": len(zones), "tagged_vlans": len(vlans), "rules": len(rules), "default_deny_last": True}


def load(path: Path = PLAN) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=PLAN)
    args = parser.parse_args()
    print(json.dumps(validate(load(args.plan)), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
