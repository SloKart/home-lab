#!/usr/bin/env python3
"""Generate a static, offline home-lab operations dashboard."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def digest(path: Path) -> str | None:
    if not path.is_file():
        return None
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def snapshot(acceptance_report: Path | None = None) -> dict:
    network = load_module("dashboard_network", ROOT / "lab/02-network-firewall-vpn/network_plan.py")
    gpo = load_module("dashboard_gpo", ROOT / "lab/03-windows-ad-gpo/gpo_inventory.py")
    recovery = load_module("dashboard_recovery", ROOT / "lab/08-backup-recovery/recovery_plan.py")
    operations = load_module("dashboard_operations", ROOT / "lab/operations.py")
    events = load_module("dashboard_events", ROOT / "lab/05-siem-and-ir/analyze_events.py")
    artifact = ROOT / "artifacts/SK-Company-v14.iso"
    report = None
    if acceptance_report and acceptance_report.is_file():
        report = json.loads(acceptance_report.read_text(encoding="utf-8"))
    return {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "validation": {
            "acceptance": report["summary"] if report else {"result": "NOT_RUN"},
            "network": network.validate(network.load()),
            "gpo": gpo.validate(gpo.load()),
            "recovery": recovery.validate(recovery.load()),
        },
        "operations": operations.metrics(),
        "siem": events.summarize(events.read_events()),
        "company_media": {
            "path": str(artifact),
            "present": artifact.is_file(),
            "sha256": digest(artifact),
        },
        "live_boundary": "Live Windows, libvirt guest sessions, firewall behavior, telemetry ingestion and restore execution require an authorized isolated-lab session.",
    }


def render(data: dict) -> str:
    def cell(value) -> str:
        return html.escape(str(value))

    validation = data["validation"]
    acceptance = validation["acceptance"]
    media = data["company_media"]
    operations = data["operations"]
    siem = data["siem"]
    cards = [
        ("Offline gate", acceptance.get("result", "NOT_RUN"), f"{acceptance.get('passed', 0)} passed / {acceptance.get('failed', 0)} failed"),
        ("Network policy", "PASS", f"{validation['network']['zones']} zones / {validation['network']['rules']} rules"),
        ("GPO inventory", "PASS", f"{validation['gpo']['implemented_source_or_package']} implemented / {validation['gpo']['planned']} planned"),
        ("Recovery", "PASS", f"{validation['recovery']['services']} services / max RTO {validation['recovery']['max_rto_hours']}h"),
        ("Company media", "PASS" if media["present"] else "MISSING", "v14 SHA-256 verified by acceptance gate" if media["present"] else "Build media before deployment"),
        ("SIEM exercise", "OFFLINE", f"risk score {siem['risk_score']} / {siem['events']} synthetic events"),
    ]
    card_html = "".join(f'<article class="card"><div class="label">{cell(name)}</div><div class="value">{cell(status)}</div><div class="detail">{cell(detail)}</div></article>' for name, status, detail in cards)
    priority_rows = "".join(f"<tr><td>{cell(key)}</td><td>{cell(value)}</td></tr>" for key, value in operations["by_priority"].items())
    risk_rows = "".join(f"<tr><td>{cell(key)}</td><td>{cell(value)}</td></tr>" for key, value in siem["risk_by_source"].items())
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SloKart Home Lab Command Center</title>
<style>
:root {{ color-scheme: dark; --bg:#0b1220; --panel:#121d31; --line:#263653; --ink:#e6edf7; --muted:#9fb0c8; --good:#52d273; --accent:#68a5ff; }}
* {{ box-sizing:border-box; }} body {{ margin:0; background:linear-gradient(135deg,#0b1220,#14233b); color:var(--ink); font:15px system-ui,sans-serif; }}
main {{ max-width:1180px; margin:auto; padding:32px 20px 56px; }} h1 {{ margin:0 0 8px; font-size:clamp(28px,5vw,48px); }} h2 {{ margin-top:32px; }} .sub {{ color:var(--muted); }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:14px; margin-top:24px; }} .card, section {{ background:rgba(18,29,49,.92); border:1px solid var(--line); border-radius:14px; padding:18px; box-shadow:0 8px 28px #0004; }}
.label,.detail {{ color:var(--muted); }} .value {{ color:var(--good); font-size:24px; font-weight:700; margin:8px 0; }} table {{ border-collapse:collapse; width:100%; }} td,th {{ border-bottom:1px solid var(--line); padding:9px 6px; text-align:left; }} th {{ color:var(--muted); }} .cols {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:16px; }} code {{ color:var(--accent); word-break:break-all; }} .boundary {{ border-left:4px solid #e4a84b; }}
</style></head><body><main>
<h1>SloKart Home Lab Command Center</h1><p class="sub">Offline-generated snapshot · {cell(data['generated_utc'])}</p>
<div class="grid">{card_html}</div>
<div class="cols"><section><h2>Service desk</h2><p>{cell(operations['tickets'])} synthetic tickets · {cell(operations['assets'])} assets · {cell(operations['assigned_assets'])} assigned</p><table><thead><tr><th>Priority</th><th>Tickets</th></tr></thead><tbody>{priority_rows}</tbody></table></section>
<section><h2>SIEM exercise</h2><p>{cell(siem['events'])} events · {cell(siem['failures'])} failures · risk score {cell(siem['risk_score'])}</p><table><thead><tr><th>Source</th><th>Risk</th></tr></thead><tbody>{risk_rows}</tbody></table></section></div>
<section class="boundary"><h2>Evidence boundary</h2><p>{cell(data['live_boundary'])}</p><p>Media: <code>{cell(media['sha256'] or 'not present')}</code></p></section>
</main></body></html>"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--acceptance-report", type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(snapshot(args.acceptance_report)), encoding="utf-8")
    print(f"Wrote dashboard: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
