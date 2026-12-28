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
| `SK-Company-v3.iso` | OFFLINE TESTED | Builder read back all 13 Joliet files and emitted SHA-256 sidecar. |
| KVM/OVS definitions and safety checks | OFFLINE TESTED | Existing Python and shell tests pass; privileged sockets were not changed. |
| Workstation GPO scope and FS01 migration source | OFFLINE TESTED / READY FOR DEPLOYMENT | GPO root-link regression test and guarded FS01 Preview/Apply/Verify source; no Windows execution here. |
| Resource profiles | OFFLINE TESTED | JSON plan validates 16 GiB host reserve and all profile references. |
| LNX01 Linux administration source | OFFLINE TESTED / READY FOR DEPLOYMENT | Read-only health-check syntax and Ansible hardening markers pass; not run on a guest. |
| Synthetic ticket and asset records | OFFLINE TESTED | Cross-reference validator passes 20 tickets and 20 assets. |
| Synthetic event analysis and evidence manifest | OFFLINE TESTED | 12 event fixture records, high-signal timeline and temporary manifest test pass. |
| Firewall, DHCP/GPO delivery, FS01, SIEM, Ansible, DFIR guest | PLANNED / READY FOR DEPLOYMENT | Documentation and templates exist; live mutation is deliberately deferred. |

## Required live evidence

After an operator run, record sanitized output for SYSVOL/NETLOGON, `gpresult`,
`Test-ComputerSecureChannel`, pilot share access before/after transfer,
disabled-account behavior, and the exact media checksum. Do not publish
passwords, raw event logs, MAC addresses or host diagnostics.
