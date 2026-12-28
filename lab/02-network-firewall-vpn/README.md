# Network Segmentation, OPNsense Firewall & WireGuard VPN

All lab virtual machines attach to an isolated Open vSwitch bridge (`ovs-lab`) on Fedora KVM/QEMU. Only `FW01` (OPNsense) connects to `libvirt`'s NAT uplink (`192.168.122.0/24`); all internal zones route through `FW01` via an 802.1Q trunk.

The machine-readable [network plan](network-plan.json) is validated offline
with `python3 lab/02-network-firewall-vpn/network_plan.py`. It fails closed on
overlapping CIDRs, duplicate VLANs, out-of-range gateways or DHCP pools,
physical-uplink enablement, ATTACK allow rules and a missing final default
deny. It does not apply configuration to OPNsense or Fedora.

## VLAN & Subnet Plan

| Zone | VLAN | Subnet | Gateway | DHCP | Purpose |
| --- | --- | --- | --- | --- | --- |
| WAN (NAT) | Untag | `192.168.122.0/24` | `192.168.122.1` | Static `.2` | Firewall uplink only |
| MGMT | 10 | `10.10.10.0/24` | `10.10.10.1` | `.100-.150` | Security Onion UI, DFIR01, admin |
| CORP | 20 | `10.10.20.0/24` | `10.10.20.1` | DC01 DHCP | Windows Server 2025 DC, Windows 11 |
| DMZ | 30 | `10.10.30.0/24` | `10.10.30.1` | `.100-.150` | Hardened Linux web/app server |

| WG-ADMIN | Tunnel | `10.10.250.0/24` | `10.10.250.1` | Static `.2` | Encrypted Fedora host admin access |

## OPNsense Zero-Trust Ruleset

Define an alias `RFC1918_PRIVATE` containing `10.0.0.0/8`, `172.16.0.0/12`, and `192.168.0.0/16`. Enable packet logging on every block rule and forward `filterlog` over UDP/514 to `SOC01` (`10.10.10.10`).

| Interface | Action | Source | Destination / Ports | Purpose |
| --- | --- | --- | --- | --- |
| WAN | Allow | `192.168.122.1/32` | WAN address UDP/51820 | WireGuard admin tunnel only |
| WireGuard | Allow | `10.10.250.2/32` | MGMT, CORP, DMZ | Remote lab administration |
| MGMT | Allow | MGMT net | Any | SIEM, Ansible, DFIR operations |
| CORP | Allow | CORP net | `10.10.10.10` TCP/8220, 8443, 5055 | Elastic Agent & telemetry |
| CORP | Allow | CORP net | `!RFC1918_PRIVATE` TCP/80, 443, UDP/53 | OS updates only |
| DMZ | Allow | DMZ net | `10.10.10.10` UDP/514 | Syslog forwarding |
| DMZ | Block (Log) | DMZ net | `RFC1918_PRIVATE` | Prevent DMZ-to-CORP pivot |
| DMZ | Allow | DMZ net | Any TCP/80, 443, UDP/53 | Package updates |
| ATTACK | Block (Log) | Any | Any | Quarantine by default |
| All lab interfaces | Block (Log) | Any | Any unmatched | Deny by default |

Apply the final deny on each interface after its explicit allows. Keep VLAN 99 disconnected until isolation is verified. Leave IPv6 disabled on the lab interfaces or enforce equivalent IPv6 policy. Disable broad default LAN rules on the lab side only after a narrow admin rule is verified with a console fallback. NAT alone is not isolation.

Add an explicit CORP rule for DC01 only to reach the firewall resolver at 10.10.20.1 on UDP and TCP 53 before the deny. Enable that resolver on CORP. Permit the lab gateways as time sources only if running a time service. The HTTP and HTTPS egress examples allow general browsing, not just updates. Keep them disabled outside supervised maintenance. Restrict MGMT to required destinations before using untrusted material. Do not route DFIR evidence to the Internet.

For [Security Onion 3.1](https://docs.securityonion.net/en/3/main/firewall/), restrict agent access on the manager host too. Agent management, artifact and data ports differ from analyst HTTPS. Do not expose them to the WAN. Avoid overlap with the host VPN and DHCP leases. Reserve FW01's WAN address outside the default network's dynamic pool. OPNsense uses a private WAN here, so review the private-network WAN block before testing the single host VPN rule.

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
- [ ] VLAN 99 quarantined. Validate with a firewall policy review and deny logs.
