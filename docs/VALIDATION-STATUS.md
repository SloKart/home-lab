# Validation status

The project uses four honest states:

| State | Meaning in this repository |
| --- | --- |
| VERIFIED LIVE | Confirmed on the actual lab guest and recorded in a deployment log. |
| OFFLINE TESTED | Source, fixtures or mocked boundaries passed local tests. |
| READY FOR DEPLOYMENT | Prepared and guarded for an operator to run in the isolated lab. |
| PLANNED | Design or future guest work; no implementation or live result is claimed. |

## Current record

| Component | State | Evidence / limitation |
| --- | --- | --- |
| DC01 AD DS and WS01 domain membership | VERIFIED LIVE | `lab/03-windows-ad-gpo/domain-join.md`; policy delivery remains open. |
| Company roster, AGDLP package and lifecycle source | OFFLINE TESTED / READY FOR DEPLOYMENT | 30-record CSV tests, source guards and static PowerShell checks; no live rerun in this session. |
| `SK-Company-v14.iso` | OFFLINE TESTED | Builder read back all 26 Joliet files, including AD/workstation validation, read-only live-evidence capture, shared-resource automation, lifecycle workflows, command wrappers and synthetic documents, and emitted a SHA-256 sidecar. Digest: `aadb5890700ea436537aa9f1a548782551f4f76f7b4a7015352375be414bba25`. |
| KVM/OVS definitions and safety checks | OFFLINE TESTED | Read-only host recheck confirmed `/dev/kvm` and partial system-libvirt enumeration, but repeated system-connection authentication and OVS socket access were unavailable; no privileged socket or guest state was changed. |
| Declarative network segmentation plan | OFFLINE TESTED / READY FOR DEPLOYMENT | Six zones, four tagged VLANs, non-overlapping CIDRs, DHCP bounds, ATTACK quarantine and final default deny pass the offline validator; no OPNsense or Fedora configuration was applied. |
| Read-only KVM/media inventory | OFFLINE TESTED | `lab_inventory.py` collected host/media data and reported the libvirt permission failure without mutation. |
| Workstation GPO scope and FS01 migration source | OFFLINE TESTED / READY FOR DEPLOYMENT | GPO root-link regression test, guarded FS01 Preview/Apply/Verify source, read-only FS01 audit and access/print procedures; no Windows execution here. |
| File-access and print-services operations | READY FOR DEPLOYMENT | Authorized/unauthorized/disabled-session test matrix, FS01 storage and ACL report, and scoped print queue plan exist; no printer or live share migration was performed. |
| Resource profiles | OFFLINE TESTED | JSON plan validates 16 GiB host reserve and all profile references; Security Onion planning uses 32 GiB RAM / 300 GiB disk. |
| LNX01 Linux administration source | OFFLINE TESTED / READY FOR DEPLOYMENT | Read-only health-check syntax and Ansible hardening markers pass; not run on a guest. |
| Synthetic ticket and asset records | OFFLINE TESTED | Cross-reference validator passes 20 tickets and 20 assets. |
| Service-desk metrics view | OFFLINE TESTED | Read-only JSON summarizes 20 synthetic tickets and 20 assets by priority, category, department and lifecycle state. |
| Asset management proposals | OFFLINE TESTED | `asset_tools.py` validates assignments, returns, warranty/replacement reports, reconciliation and offboarding proposals without editing the fixture. |
| Synthetic event analysis and evidence manifest | OFFLINE TESTED | 12 event fixture records, high-signal timeline and temporary manifest test pass. |
| Synthetic SIEM risk scoring | OFFLINE TESTED | Deterministic risk weights and JSON priority handoff are available for the 12-record fixture; no live collector is claimed. |
| Windows AD/workstation validation scripts | READY FOR DEPLOYMENT | `AD-VALIDATION.PS1` and `WS-VALIDATION.PS1` are read-only and require live Windows execution. |
| Group Policy inventory | OFFLINE TESTED / READY FOR DEPLOYMENT | Eight named policies are machine-validated as two source/package implemented and six planned; unsafe domain-root targets are rejected. |
| Offline acceptance gate | OFFLINE TESTED | `lab/acceptance.py` runs both test suites, Python compilation, credential safety scanning, shell syntax checks and optional company-media checksum verification; CI uploads its JSON report. It starts no guests and changes no host state. |
| Static command center dashboard | OFFLINE TESTED | `lab/dashboard.py` renders a self-contained HTML snapshot from validated plans, fixtures and acceptance JSON; it performs no live queries. |
| Sanitized offline evidence bundle | OFFLINE TESTED | `lab/evidence_bundle.py` packages validated plans, synthetic fixtures, acceptance JSON and the dashboard with a manifest while excluding media, disks, credentials and host diagnostics. |
| Read-only host readiness diagnostic | OFFLINE TESTED / READY FOR DEPLOYMENT | `lab/doctor.py` classifies KVM, libvirt, OVS and route readiness without starting, stopping, defining or editing guests. |
| Recovery objectives and restore controls | OFFLINE TESTED / READY FOR DEPLOYMENT | Five services have machine-validated RTO/RPO targets, independent recovery sources, validation steps and snapshot/private-storage safeguards; no backup or restore was performed. |
| Identity lifecycle workflows | READY FOR DEPLOYMENT | Named administrative actions are mapped to the scoped lifecycle script with secure-password and `-WhatIf` procedures. |
| WEF, Sysmon, OPNsense and DFIR runbooks | READY FOR DEPLOYMENT | Operator procedures, scoped Sysmon pilot and evidence template exist; no collector, endpoint telemetry, firewall or evidence guest was changed. |
| Firewall, DHCP/GPO delivery, FS01, SIEM, Ansible, DFIR guest | PLANNED / READY FOR DEPLOYMENT | Documentation, templates and the [sanitized live-evidence checklist](LIVE-EVIDENCE-CHECKLIST.md) exist; live mutation is deliberately deferred. |

## Required live evidence

After an operator run, record sanitized output for SYSVOL/NETLOGON, `gpresult`,
`Test-ComputerSecureChannel`, pilot share access before/after transfer,
disabled-account behavior, and the exact media checksum. Do not publish
passwords, raw event logs, MAC addresses or host diagnostics.
