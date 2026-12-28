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
| `core` | FW01, DC01, WS01 | 18 GiB | domain and workstation baseline | READY FOR DEPLOYMENT |
| `business` (current alias) | core + SRV01 | 22 GiB | existing DMZ web-service exercise | READY FOR DEPLOYMENT |
| `business` (target plan) | DC01 + WS01 + FS01 + WS02 | 30 GiB | member file server and second workstation | PLANNED; FS01/WS02 are not defined guests yet |
| `security` (current alias) | core + SRV01 + SO01 | 54 GiB | monitoring and incident exercise | READY FOR DEPLOYMENT; verify Security Onion capacity first |
| `forensics` | DFIR01 | 8 GiB | offline evidence analysis | PLANNED |

The planned inventory also names FS01, WS02 and LNX01. They are not defined
in the current `virtlab.py` guest map and must not be started by inventing
libvirt names. The long-term project role is `SOC01` (Security Onion); the
current helper uses the historical guest name `SO01`. Keep that naming
distinction explicit until a planned guest is deliberately renamed.

The 96 GiB workstation target leaves nominal headroom for Fedora, but actual
available memory changes with desktop workload. Stop optional guests before
starting SO01 and keep captures on a filesystem with measured free space.
The Security Onion minimums and release guidance must be checked against the
media version before a live install.
