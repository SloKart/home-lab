# SIEM Telemetry (Security Onion 2.4) & Purple-Team Incident Runbook

**Status:** Runbook and detection queries ready for execution against the KVM/OVS lab. Live timestamps, SHA-256 hashes, and sanitized screenshots will be appended as each stage is executed and verified.

## 1. Telemetry Sources (`SO01` Standalone — `10.10.10.10`)

`SO01` attaches to `MGMT` (VLAN 10) for management and `so01-span` for full mirrored network capture via the `libvirt` OVS QEMU hook.

| Source | Method | Key Visibility |
| --- | --- | --- |
| All VLANs (`ovs-lab`) | Automatic OVS SPAN mirror (`so01-span`) | Zeek logs, Suricata IDS alerts, full PCAP |
| `DC01` & `WS01` | Sysmon (modular config) + Elastic Agent | Event IDs 1, 3, 4104, 4688, 4769 |
| `SRV01` (DMZ) | rsyslog UDP/514 + Elastic Agent | `auth.log`, `auditd`, Fail2ban bans |
| `FW01` (OPNsense) | Syslog UDP/514 | `filterlog` drops, WireGuard, SSH |

### Security Onion Hostgroup Allowlists
Configure in Security Onion Console (**Administration -> Configuration -> firewall -> hostgroups**):
- `analyst`: `10.10.250.2/32`, `10.10.10.0/24`
- `elastic_agent_endpoint`: `10.10.20.0/24`, `10.10.30.0/24`
- `syslog`: `10.10.10.1/32`, `10.10.30.10/32`

## 2. Purple-Team Exercise 01 — External Recon & Internal Kerberoasting

Before execution, capture a clean snapshot across all VMs: `./lab/01-virtualization-kvm/labctl.sh snapshot baseline-clean`.

| Stage | MITRE ATT&CK | Test Action | Expected Detection |
| --- | --- | --- | --- |
| 1. Recon & Boundary Test | `T1046` | From `KALI01`, scan `SRV01` (22, 80, 443) and probe `DC01` (445, 3389) | `SRV01` responds on 22/80; `DC01` blocked by OPNsense (`filterlog` + Suricata `ET SCAN`) |
| 2. SSH Brute Force | `T1110.001` | Run short Hydra test against `SRV01` SSH | Fail2ban bans `KALI01` after 4 attempts; syslog + Suricata alert in `SO01` |
| 3. Encoded PowerShell | `T1059.001` | On `WS01` (`SLOKART\m.chen`), run Base64-encoded AD/SPN discovery | Sysmon Event 1 + PowerShell Event 4104 |
| 4. Kerberoasting TGS | `T1558.003` | On `WS01`, request Kerberos TGS for `MSSQLSvc/dc01.ad.slokart.lab:1433` | DC01 Event 4769 + Zeek `kerberos.log` + mirrored PCAP |

## 3. Security Onion Hunt Queries

```text
# Encoded PowerShell and SPN enumeration (Sysmon + Script Block Logging)
winlog.event_id:(1 OR 4104) AND (process.args:*EncodedCommand* OR powershell.file.script_block_text:*ServicePrincipalName*)

# Kerberoasting TGS ticket request across Windows Event 4769 and Zeek
(winlog.event_id:4769 AND winlog.event_data.ServiceName:svc_backup) OR (event.dataset:kerberos AND kerberos.service_name:*MSSQLSvc*)

# OPNsense blocked lateral probes from ATTACK VLAN
event.module:syslog AND host.ip:10.10.10.1 AND source.ip:10.10.99.*
```

## 4. Live Hypervisor Memory Forensics (`DFIR01` — CSI Linux / SIFT)

Acquire volatile memory cleanly from the Fedora KVM host without touching guest RAM, hash the image, and analyze with Volatility 3 on `DFIR01` (`10.10.10.20`):

```bash
# Acquire and hash on Fedora host
sudo virsh dump WS01 /tmp/ws01-inc001.elf --memory-only
sha256sum /tmp/ws01-inc001.elf > /tmp/ws01-inc001.sha256

# Analyze on DFIR01
sha256sum -c ws01-inc001.sha256
vol -f ws01-inc001.elf windows.pstree > pstree.txt
vol -f ws01-inc001.elf windows.cmdline | grep -iE "powershell|nltest|klist" > cmdline_hits.txt
vol -f ws01-inc001.elf windows.netscan | grep "10.10.20.10" > netscan_dc01.txt
```

## 5. Remediation & Verification Checklist
- [ ] Rotate `svc_backup` password and enforce AES-256 Kerberos (`Set-ADUser svc_backup -KerberosEncryptionType AES256`) or migrate to gMSA
- [ ] Re-run `harden-dmz.yml` with `allow_attack_ssh_test=false` so SSH is restricted to `MGMT` and WireGuard only
- [ ] Attach sanitized Security Onion Hunt/PCAP screenshots and Volatility 3 outputs to this directory after live execution
