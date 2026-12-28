# Network Segmentation, OPNsense Firewall & WireGuard VPN

All lab virtual machines attach to an isolated Open vSwitch bridge (`ovs-lab`) on Fedora KVM/QEMU. Only `FW01` (OPNsense) connects to `libvirt`'s NAT uplink (`192.168.122.0/24`); all internal zones route through `FW01` via an 802.1Q trunk.

## VLAN & Subnet Plan

| Zone | VLAN | Subnet | Gateway | DHCP | Purpose |
| --- | --- | --- | --- | --- | --- |
| WAN (NAT) | Untag | `192.168.122.0/24` | `192.168.122.1` | Static `.2` | Firewall uplink only |
| MGMT | 10 | `10.10.10.0/24` | `10.10.10.1` | `.100-.150` | Security Onion UI, DFIR01, admin |
| CORP | 20 | `10.10.20.0/24` | `10.10.20.1` | DC01 DHCP | Windows Server 2025 DC, Windows 11 |
| DMZ | 30 | `10.10.30.0/24` | `10.10.30.1` | `.100-.150` | Hardened Linux web/app server |
| ATTACK | 99 | `10.10.99.0/24` | `10.10.99.1` | `.100-.150` | Kali Linux adversary emulation |
| WG-ADMIN | Tunnel | `10.10.250.0/24` | `10.10.250.1` | Static `.2` | Encrypted Fedora host admin access |

## OPNsense Zero-Trust Ruleset

Define an alias `RFC1918_PRIVATE` containing `10.0.0.0/8`, `172.16.0.0/12`, and `192.168.0.0/16`. Enable packet logging on every block rule and forward `filterlog` over UDP/514 to `SO01` (`10.10.10.10`).

| Interface | Action | Source | Destination / Ports | Purpose |
| --- | --- | --- | --- | --- |
| WAN | Allow | `192.168.122.1/32` | WAN address UDP/51820 | WireGuard admin tunnel only |
| WireGuard | Allow | `10.10.250.2/32` | MGMT, CORP, DMZ | Remote lab administration |
| MGMT | Allow | MGMT net | Any | SIEM, Ansible, DFIR operations |
| CORP | Allow | CORP net | `10.10.10.10` TCP/443, 8220, 5044 | Elastic Agent & telemetry |
| CORP | Allow | CORP net | `!RFC1918_PRIVATE` TCP/80, 443, UDP/53 | OS updates only |
| DMZ | Allow | DMZ net | `10.10.10.10` UDP/514, TCP/5044 | Syslog & Beats forwarding |
| DMZ | Block (Log) | DMZ net | `RFC1918_PRIVATE` | Prevent DMZ-to-CORP pivot |
| DMZ | Allow | DMZ net | Any TCP/80, 443, UDP/53 | Package updates |
| ATTACK | Allow | ATTACK net | DMZ net TCP/22, 80, 443 | Scoped external test surface |
| ATTACK | Block (Log) | ATTACK net | MGMT net, CORP net | Strict red-team containment |

## WireGuard Host Configuration (Fedora)

```ini
# /etc/wireguard/lab-wg0.conf (chmod 600)
[Interface]
PrivateKey = <FEDORA_HOST_PRIVATE_KEY>
Address = 10.10.250.2/24

[Peer]
PublicKey = <OPNSENSE_WG_PUBLIC_KEY>
Endpoint = 192.168.122.2:51820
AllowedIPs = 10.10.10.0/24, 10.10.20.0/24, 10.10.30.0/24, 10.10.250.0/24
PersistentKeepalive = 25
```

## KVM Troubleshooting Note: VirtIO Checksum Offloading

Under KVM/QEMU, FreeBSD-based firewalls (`vtnet` driver) can drop TCP/UDP packets silently when hardware checksum offloading is enabled on virtual interfaces. In OPNsense (**Interfaces -> Settings**), check all three boxes:
- Disable hardware checksum offload
- Disable hardware TCP segmentation offload
- Disable hardware large receive offload

## Verification Checklist (Post-Deployment)
- [ ] `sudo ovs-vsctl show` displays `ovs-lab` with VLAN tags `10`, `20`, `30`, `99`
- [ ] OPNsense WebGUI on `10.10.10.1` (HTTPS) reachable over `lab-wg0`; WAN `192.168.122.2` (HTTPS) blocked
- [ ] Blocked `ATTACK -> CORP` probes appear in OPNsense `filterlog` and Security Onion Hunt
