# Lab operating profiles

These are startup/shutdown groupings, not claims that every guest is
currently deployed. `labctl.sh` never creates a guest and does not mutate the
host network. It starts and stops only the named guests after an operator
explicitly invokes it.

The machine-readable [resource plan](resource-plan.json) models the longer-
term CORE/BUSINESS/SECURITY/FORENSICS combinations and validates memory
headroom. Its conceptual `core` profile is DC01 + WS01; the operational
`labctl.sh core` alias includes FW01 because the current segmented lab needs a
gateway. This distinction avoids silently starting a firewall when only the
domain pair is being planned.

| Profile | Current guests | Planned memory | Purpose | State |
| --- | --- | ---: | --- | --- |
| `core` | DC01, WS01 | 14 GiB | domain and workstation baseline | READY FOR DEPLOYMENT |
| `gateway-core` | FW01, DC01, WS01 | 18 GiB | segmented domain and workstation baseline | READY FOR DEPLOYMENT |
| `web` (legacy alias) | FW01, DC01, WS01, SRV01 | 22 GiB | existing DMZ web-service exercise | READY FOR DEPLOYMENT |
| `business` | DC01 + WS01 + FS01 + WS02 | 30 GiB | member file server and second workstation | READY FOR DEPLOYMENT; guests are preview-capable |
| `security` | FW01, DC01, WS01, SOC01 | 50 GiB | firewall, domain and monitoring exercise | READY FOR DEPLOYMENT; verify Security Onion capacity first |
| `security` (resource-plan target) | FW01, DC01, WS01, FS01, WS02, LNX01, SOC01 | 70 GiB | full business plus monitoring stack | PLANNED as a combination; start only after each guest is independently validated |
| `forensics` | DFIR01 | 8 GiB | offline evidence analysis | PLANNED |

The canonical monitoring role is `SOC01` (Security Onion). The helper also
accepts the historical `SO01` name so an existing guest is not silently
renamed. `FS01`, `WS02` and `LNX01` are now defined for preview and explicit
operator installation; their live deployment remains unverified.

The 96 GiB workstation target leaves nominal headroom for Fedora, but actual
available memory changes with desktop workload. Stop optional guests before
starting SOC01 and keep captures on a filesystem with measured free space.
The Security Onion minimums and release guidance must be checked against the
media version before a live install.
