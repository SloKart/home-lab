"""Offline asset-management reports and change proposals for synthetic CSVs.

The tool never edits the checked-in inventory. Assignment and return commands
emit a proposed record for an operator to review and import through an
approved system later.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).parent
ASSETS = ROOT / "assets.csv"
STAFF = ROOT.parent / "03-windows-ad-gpo" / "company" / "STAFF.CSV"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def date(value: str) -> dt.date:
    return dt.date.fromisoformat(value)


def load(as_of: dt.date | None = None) -> tuple[list[dict], list[dict]]:
    assets = read_csv(ASSETS)
    staff = read_csv(STAFF)
    sams = {row["Sam"] for row in staff}
    tags = set()
    for asset in assets:
        if asset["AssetTag"] in tags:
            raise ValueError(f"duplicate asset tag: {asset['AssetTag']}")
        tags.add(asset["AssetTag"])
        date(asset["AcquisitionDate"])
        date(asset["WarrantyExpiration"])
        date(asset["ReplacementDate"])
        if asset["AssignedSam"] and asset["AssignedSam"] not in sams:
            raise ValueError(f"asset assigned to unknown employee: {asset['AssetTag']}")
    return assets, staff


def unassigned(assets: list[dict]) -> list[dict]:
    return [row for row in assets if not row["AssignedSam"]]


def warranties(assets: list[dict], as_of: dt.date) -> list[dict]:
    return [row for row in assets if date(row["WarrantyExpiration"]) < as_of and row["LifecycleState"] not in {"Retired", "Disposed"}]


def replacements(assets: list[dict], as_of: dt.date, within_days: int) -> list[dict]:
    end = as_of + dt.timedelta(days=within_days)
    return [row for row in assets if as_of <= date(row["ReplacementDate"]) <= end and row["LifecycleState"] not in {"Retired", "Disposed"}]


def reconcile(assets: list[dict], staff: list[dict]) -> list[dict]:
    by_sam = {row["Sam"]: row for row in staff}
    findings = []
    for asset in assets:
        if not asset["AssignedSam"]:
            continue
        employee = by_sam[asset["AssignedSam"]]
        if asset["Department"] != employee["Dept"]:
            findings.append({"AssetTag": asset["AssetTag"], "AssignedSam": asset["AssignedSam"],
                             "asset_department": asset["Department"], "employee_department": employee["Dept"],
                             "finding": "department_mismatch"})
    return findings


def assignment_proposal(assets: list[dict], staff: list[dict], tag: str, sam: str) -> dict:
    asset = next((row for row in assets if row["AssetTag"] == tag), None)
    employee = next((row for row in staff if row["Sam"] == sam), None)
    if not asset or not employee:
        raise ValueError("asset tag and employee must exist in the reviewed inventories")
    if asset["AssignedSam"]:
        raise ValueError(f"asset is already assigned: {tag}")
    if asset["LifecycleState"] in {"Retired", "Disposed"}:
        raise ValueError(f"asset is not assignable: {tag}")
    proposal = dict(asset)
    proposal.update({"AssignedSam": sam, "Department": employee["Dept"], "Location": employee["Location"], "Status": "In Service", "LifecycleState": "Active"})
    return {"operation": "assign", "review_required": True, "record": proposal}


def return_proposal(assets: list[dict], tag: str) -> dict:
    asset = next((row for row in assets if row["AssetTag"] == tag), None)
    if not asset:
        raise ValueError(f"unknown asset tag: {tag}")
    proposal = dict(asset)
    proposal.update({"AssignedSam": "", "Status": "Spare", "LifecycleState": "Stock"})
    return {"operation": "return", "review_required": True, "record": proposal}


def offboarding(staff: list[dict], assets: list[dict], sam: str) -> dict:
    employee = next((row for row in staff if row["Sam"] == sam), None)
    if not employee:
        raise ValueError(f"unknown employee: {sam}")
    assigned = [row["AssetTag"] for row in assets if row["AssignedSam"] == sam]
    return {"operation": "offboarding", "review_required": True, "sam": sam,
            "employee": employee["Name"], "assets": assigned,
            "checklist": ["disable account through approved identity workflow",
                          "review and remove inappropriate group access",
                          "recover assigned equipment and record condition",
                          "preserve approved evidence and close the ticket"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("validate", "unassigned", "warranty", "replacement", "reconcile", "assign", "return", "offboard"))
    parser.add_argument("--asset", help="asset tag")
    parser.add_argument("--sam", help="synthetic employee SAM account")
    parser.add_argument("--as-of", default=dt.date.today().isoformat())
    parser.add_argument("--within-days", type=int, default=90)
    args = parser.parse_args()
    assets, staff = load()
    as_of = date(args.as_of)
    if args.operation == "validate":
        result = {"assets": len(assets), "staff": len(staff), "unassigned": len(unassigned(assets)), "mismatches": len(reconcile(assets, staff))}
    elif args.operation == "unassigned":
        result = unassigned(assets)
    elif args.operation == "warranty":
        result = warranties(assets, as_of)
    elif args.operation == "replacement":
        result = replacements(assets, as_of, args.within_days)
    elif args.operation == "reconcile":
        result = reconcile(assets, staff)
    elif args.operation == "assign":
        if not args.asset or not args.sam: parser.error("assign requires --asset and --sam")
        result = assignment_proposal(assets, staff, args.asset, args.sam)
    elif args.operation == "return":
        if not args.asset: parser.error("return requires --asset")
        result = return_proposal(assets, args.asset)
    else:
        if not args.sam: parser.error("offboard requires --sam")
        result = offboarding(staff, assets, args.sam)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
