# Home lab | Jason Lang

I built a Windows Server 2025 Active Directory domain on Fedora KVM, automated Windows 11 enrollment with PowerShell, and verified workstation membership and the computer secure channel after reboot.

**Current state:** live domain enrollment is documented; company automation,
synthetic operations records, event analysis and evidence tooling are offline
tested or ready for deployment. See the [validation status](docs/VALIDATION-STATUS.md)
for the boundary between live evidence and prepared work.

**[Read the deployment and troubleshooting log](lab/03-windows-ad-gpo/domain-join.md)** · [Enrollment automation](lab/03-windows-ad-gpo/ws01.py) · [Build guide](lab/README.md)

[Company identity model](lab/03-windows-ad-gpo/company/ARCHITECTURE.md) ·
[Operations and recovery](docs/OPERATIONS-AND-RECOVERY.md) ·
[Architecture](docs/ARCHITECTURE.md) · [Deployment runbook](docs/DEPLOYMENT-RUNBOOK.md) ·
[Security operations](docs/SECURITY-OPERATIONS.md) · [Backup and recovery](docs/BACKUP-DR.md) ·
[Portfolio guide](docs/PORTFOLIO-GUIDE.md) · [Interview guide](docs/INTERVIEW-GUIDE.md)

Run the complete safe offline gate from the repository root with
`python3 lab/acceptance.py --artifact artifacts/SK-Company-v14.iso --require-artifact
--json /tmp/home-lab-acceptance.json`. It runs both test suites, compiles the
Python sources, checks shell syntax, scans for high-confidence accidental
credentials and verifies the company ISO sidecar; it does not start guests or
change host/network state.

Generate a portfolio-ready static command center with
`python3 lab/dashboard.py --output /tmp/home-lab-dashboard.html
--acceptance-report /tmp/home-lab-acceptance.json`. The dashboard is built
only from offline fixtures and validated plans; it never contacts a guest.

Package a portable sanitized handoff with
`python3 lab/evidence_bundle.py --output /tmp/home-lab-offline-evidence.zip
--acceptance-report /tmp/home-lab-acceptance.json
--dashboard /tmp/home-lab-dashboard.html`. The bundle includes a manifest and
excludes installation media, virtual disks, credentials, host diagnostics and
raw live logs.

When an authorized host session becomes available, start with the non-mutating
readiness diagnostic: `python3 lab/doctor.py --json`. It reports KVM access,
libvirt authentication, OVS permissions, route conflicts and required guest
visibility; add `--strict` when a blocked result should fail an operator gate.

## Project highlights

| Project | What I worked on |
| --- | --- |
| [Windows domain deployment](lab/03-windows-ad-gpo/domain-join.md) | AD DS, DNS discovery, offline workstation enrollment and trust verification. SYSVOL access and Group Policy delivery still need testing. |
| [Linux virtualization](lab/README.md) | Fedora, KVM/QEMU, libvirt, Open vSwitch and VM provisioning with Python. |
| [USB device identification](#which-board-did-linux-detect) | Traced two device IDs and confirmed which chip Linux detected. |
| [Wi-Fi firmware](#why-start-below-networkmanager) | Investigated a kernel firmware error. The outcome remains open. |
| [Service recovery](#when-did-service-recover) | Used [Python](checks/triage.py) and [synthetic data](checks/checks.csv) to distinguish recovered services from an unresolved failure. |

The Windows write-up records a hands-on deployment. The USB and Wi-Fi cases come from my troubleshooting notes. The service exercise uses fictional hosts and timestamps.

## Enterprise KVM Home Lab

The first milestone was a working Windows domain. I used a virtual CD to deliver the enrollment scripts when clipboard sharing was unavailable. The next milestone is to verify that a standard user can read policy files and receive a Group Policy.

### Network Architecture & Segmentation

**Target design.** The diagram and inventory below describe the full project plan. Firewall routing, VPN access, Linux hardening, security monitoring and forensic analysis are future work. The [deployment log](lab/03-windows-ad-gpo/domain-join.md) tracks completed work.

```mermaid
flowchart TB
    Host["Fedora Workstation (KVM/QEMU)<br/>WireGuard Admin: 10.10.250.2"]
    WAN["libvirt default NAT<br/>192.168.122.0/24"]
    FW["FW01: OPNsense Firewall<br/>WAN .122.2 | 802.1Q Trunk | WG :51820"]
    OVS[["Open vSwitch: ovs-lab<br/>802.1Q VLANs + Auto SPAN Mirror"]]

    MGMT["VLAN 10 - MGMT<br/>10.10.10.0/24<br/>SOC01 (.10)"]
    CORP["VLAN 20 - CORP<br/>10.10.20.0/24<br/>DC01 Server 2025 (.10) | WS01 Win11"]
    DMZ["VLAN 30 - DMZ<br/>10.10.30.0/24<br/>SRV01 Ubuntu 24.04 (.10)"]
    ATK["VLAN 99 - ATTACK<br/>10.10.99.0/24<br/>KALI01 link down"]
    DFIR["DFIR01 offline | Read-only evidence copy"]
    SPAN["SPAN Tap (soc01-span)<br/>SOC01 Sniffing NIC<br/>Zeek + Suricata + PCAP"]

    Host -- "WireGuard UDP/51820" --> WAN --> FW
    FW -- "802.1Q Trunk" --> OVS
    OVS --> MGMT
    OVS --> CORP
    OVS --> DMZ
    OVS --> ATK
    OVS -. "Mirrored Traffic (All VLANs)" .-> SPAN
```

### Planned lab inventory

| Hostname | Platform | Zone / IP | Primary Role |
| --- | --- | --- | --- |
| **FW01** | OPNsense | Trunk / `.1` gateways | Inter-VLAN firewall, WireGuard admin VPN, syslog |
| **DC01** | Windows Server 2025 | CORP / `10.10.20.10` | AD DS (`ad.slokart.lab`), DNS, DHCP, GPO, LAPS |
| **WS01** | Windows 11 Pro | CORP / DHCP | Domain endpoint, Sysmon + Elastic Agent |
| **FS01** | Windows Server 2025 | CORP / static | Member file server and SMB/NTFS access target |
| **WS02** | Windows 11 Pro | CORP / DHCP | Additional policy and access-test endpoint |
| **LNX01** | Linux administration guest | MGMT / static | Administrative tooling and WEF planning target |
| **SRV01** | Ubuntu Server 24.04 | DMZ / `10.10.30.10` | Hardened Nginx portal, `auditd`, Fail2ban |
| **SOC01** (legacy `SO01`) | Security Onion 3.1 | MGMT / `10.10.10.10` | SIEM, Elastic Fleet, Zeek, Suricata, PCAP |
| **DFIR01** | Forensic ISO to verify | Offline | Evidence integrity and timeline review |
| **KALI01** | Kali Linux | ATTACK / DHCP | Isolated Linux workstation, link down |

### Lab modules and implementation plans

| Module | Scope | Artifacts |
| --- | --- | --- |
| **01 — Virtualization & KVM** | Open vSwitch 802.1Q VLANs, optional SPAN mirroring, staged startup and read-only inventory | [ovs-lab.xml](lab/01-virtualization-kvm/ovs-lab.xml), [lab inventory](lab/01-virtualization-kvm/lab_inventory.py), [labctl.sh](lab/01-virtualization-kvm/labctl.sh) |
| **02 — Firewall & VPN** | Machine-validated zero-trust VLAN ruleset, console-first OPNsense deployment and WireGuard admin plan | [Network plan](lab/02-network-firewall-vpn/network-plan.json), [Network & Firewall Guide](lab/02-network-firewall-vpn/README.md), [OPNsense runbook](lab/02-network-firewall-vpn/OPNSENSE-DEPLOYMENT.md) |
| **03 — Windows Server & AD** | AD DS promotion, DHCP, machine-validated GPO inventory, OU/RBAC design, Windows LAPS, Script Block & 4688 auditing | [GPO inventory](lab/03-windows-ad-gpo/gpo-inventory.json), [Domain join](lab/03-windows-ad-gpo/domain-join.md), [enrollment helper](lab/03-windows-ad-gpo/ws01.py), [provision-ad-and-gpos.ps1](lab/03-windows-ad-gpo/provision-ad-and-gpos.ps1) |
| **04 — Linux Server & Ansible** | DMZ configuration (key-only SSH, UFW, `auditd`, Fail2ban, rsyslog) | [harden-dmz.yml](lab/04-linux-server-ansible/harden-dmz.yml) |
| **05 — SIEM & Incident Response** | Synthetic event analysis, WEF deployment plan and offline evidence handoff | [SIEM & IR Runbook](lab/05-siem-and-ir/README.md), [WEF plan](lab/05-siem-and-ir/WEF-PLAN.md) |
| **06 — File services & operations** | Scoped GPOs, FS01 migration target, resource profiles and synthetic operations | [GPO plan](lab/03-windows-ad-gpo/GPO-PLAN.md), [FS01 script](lab/03-windows-ad-gpo/FS01-file-services.ps1), [resource plan](lab/01-virtualization-kvm/PROFILES.md) |
| **07 — Linux administration** | Future LNX01 hardening, read-only health checks and Ansible deployment safety | [LNX01 plan](lab/04-linux-server-ansible/LNX01-PLAN.md), [health check](lab/04-linux-server-ansible/linux-health.sh) |
| **Operations & evidence** | Synthetic tickets/assets, asset proposals, event analysis, recovery objectives and SHA-256 manifests | [operations.py](lab/operations.py), [recovery plan](lab/08-backup-recovery/recovery-plan.json), [asset tools](lab/10-assets/asset_tools.py), [event fixtures](lab/05-siem-and-ir/events.csv), [evidence tool](lab/07-dfir/evidence_manifest.py) |

---

## Which board did Linux detect?

While working with a CrowPanel ESP32-P4 and an ESP32-C5, I needed to confirm which device I was talking to over USB. Seeing `/dev/ttyACM0` only told me that Linux had a serial interface.

| Observation | What it established |
| --- | --- |
| The P4 was connected without an independent C5 connection. Linux showed `303a:0012` and `/dev/ttyACM0`. | A serial port existed. I still needed to identify the target. |
| With the C5 connected independently, Linux showed `303a:1001`, an Espressif USB JTAG/serial interface. | The USB interface changed. That ID alone does not uniquely identify the chip model. |
| The chip identification step in esptool returned ESP32-C5 revision 1.0. | The selected connection reached the intended chip. |

**A repeatable check on Linux**

Run these commands before and after connecting one board at a time. Substitute the actual port if Linux assigns a different name.

```bash
lsusb
ls -l /dev/serial/by-id/
udevadm info --query=property --name=/dev/ttyACM0 |
  grep -E '^(ID_VENDOR_ID|ID_MODEL_ID|ID_USB_DRIVER)='
```

The by-ID directory may be absent. Compare the device list and port properties, then confirm the chip with the vendor tool before making any changes. Port numbers can be reused after reconnecting a device.

## Why start below NetworkManager?

NetworkManager was running, but the Qualcomm QCNFA765 adapter had a firmware loading error. The useful clues were the `ath11k` driver, the requested `WCN6855/hw2.1/amss.bin` firmware and error `-2` (file not found).

```mermaid
flowchart TD
    A["Is the adapter on the PCI bus?"] -->|No| B["Check hardware detection"]
    A -->|Yes| C["Check driver and firmware logs"]
    C --> D{"Did a wireless interface appear?"}
    D -->|No| E["Check firmware package and requested path"]
    D -->|Yes| F["Check link state and connection profile"]
```

**Diagnostic sequence**

```bash
lspci -nnk | grep -A3 -Ei 'network controller|wireless'
journalctl -k -b --no-pager | grep -Ei 'ath11k|wcn6855|amss\.bin'
find /usr/lib/firmware/ath11k -iname 'amss.bin*' -print
ip -brief link
nmcli device status
```

Compare the exact path requested at boot with the installed firmware, accounting for compressed files and distribution-specific directories. Check later log lines for a successful fallback. An early failed request by itself does not prove the device stayed offline.

**Status:** The failed request was observed. My notes do not establish a final repair. To close this case I would verify firmware initialization on a fresh boot, confirm the interface is present and test connectivity after reconnecting.

## When did service recover?

This offline exercise models two workstations reporting DNS lookups and HTTP checks against a service by IP. The script reads a CSV file and makes no network requests. It requires Python 3.11 or newer and uses only the standard library.

```bash
git clone https://github.com/SloKart/home-lab.git
cd home-lab/checks
python3 -m unittest -v
python3 triage.py checks.csv
```

**Expected output**

```text
HOST CHECK FIRST_FAILURE_UTC FAILURES RECOVERY_INTERVAL
desk-01 dns 2026-01-10T09:01:00Z 2 120s
desk-02 http-ip 2026-01-10T09:02:00Z 1 120s
desk-01 dns 2026-01-10T09:04:00Z 1 OPEN
```

A failure opens an event for one host and check. Further failures increment its count. Only an OK for the same pair closes it. The interval runs from the first observed failure to the first observed recovery, so it is an estimate bounded by the sample times.

- **desk-01:** At 09:01 the DNS check failed while HTTP by IP worked. The next check would be the configured resolver and the response for the affected name. The data does not establish a network-wide outage.
- **desk-02:** Its DNS success at 09:03 did not close the HTTP failure. The HTTP check recovered at 09:04.
- **Still open:** The second DNS failure on desk-01 began at 09:04. No later observation confirms recovery.

**Try it:** Append the following row to a copy of the CSV and rerun the script against the copy. Only the final interval should change, from `OPEN` to `60s`.

```csv
2026-01-10T09:05:00Z,desk-01,dns,OK
```

The input must be ordered by time and include UTC offsets. The exercise tracks failed checks only. It cannot detect a silent monitoring agent or determine root cause on its own.
