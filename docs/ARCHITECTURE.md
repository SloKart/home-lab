# Home-lab architecture and operating boundary

This is a small, isolated learning environment for Windows administration,
network operations and defensive monitoring. Addresses below are fictional
lab addresses and must not be copied into a home or production network.

## Segmentation

```mermaid
flowchart LR
    Host["Fedora host / KVM"] --> OVS["ovs-lab<br/>Open vSwitch"]
    OVS --> FW["FW01<br/>OPNsense<br/>default deny"]
    FW --> MGMT["VLAN 10 MGMT<br/>10.10.10.0/24"]
    FW --> CORP["VLAN 20 CORP<br/>10.10.20.0/24"]
    FW --> DMZ["VLAN 30 DMZ<br/>10.10.30.0/24"]
    FW --> TRAIN["VLAN 99 TRAINING<br/>10.10.99.0/24<br/>isolated"]
    OVS -. "mirrored copy" .-> SPAN["SOC01 / SO01<br/>capture NIC"]
    CORP --> DC["DC01<br/>AD DS / DNS"]
    CORP --> WS["WS01 / WS02<br/>Windows endpoints"]
    CORP --> FS["FS01<br/>member file server"]
    MGMT --> LNX["LNX01<br/>admin services"]
    MGMT --> SOC["Security Onion<br/>planned capacity review"]
    TRAIN --> DFIR["DFIR01<br/>offline evidence"]
```

| Segment | VLAN | Example subnet | Gateway | Intended systems | Default posture |
| --- | ---: | --- | --- | --- | --- |
| Management | 10 | `10.10.10.0/24` | `10.10.10.1` | FW01, LNX01, SOC01 | Admin-only services |
| Corporate | 20 | `10.10.20.0/24` | `10.10.20.1` | DC01, WS01, WS02, FS01 | Business services only |
| DMZ | 30 | `10.10.30.0/24` | `10.10.30.1` | Optional Linux service | No inbound trust |
| Training | 99 | `10.10.99.0/24` | None by default | KALI01 / exercises | Isolated; no physical uplink |
| Forensics | none | offline | none | DFIR01 | No network attachment during evidence work |

DC01 owns the fictional `ad.slokart.lab` DNS zone and is the only planned
domain controller in this small lab. DHCP must have one owner only; the
current design does not enable a second DHCP service on FW01 while DC01 is
the DHCP authority. Static infrastructure addresses are reserved for the
gateway and servers; workstations use a reviewed CORP scope.

## Allowed service dependencies

The narrow initial path is WS01/WS02 to DC01 for DNS, Kerberos, LDAP,
SMB/SYSVOL and Group Policy, and to FS01 for SMB. Management administration
originates from the management segment. Monitoring receives selected Windows
event or syslog data; it does not become a route around the firewall. Any
future inter-VLAN rule should name source, destination, protocol, port and
business purpose, with a logged default deny beneath it.

No WAN, host-network bridge, physical uplink, VPN endpoint or internet route
is created by this repository. The OVS definition is intentionally isolated.

## Active Directory model

```mermaid
flowchart TD
    User["Employee account"] --> G["Global role group<br/>SK-G-Department"]
    G --> L["Domain-local resource group<br/>SK-L-Department"]
    L --> SMB["SMB Change"]
    L --> NTFS["NTFS Modify"]
    SMB --> Share["department share"]
    NTFS --> Folder["department folder"]
```

The company demonstration uses AGDLP: accounts enter global role groups;
global groups enter domain-local resource groups; only the domain-local
groups receive resource permissions. IT membership is not an administrator
grant. Normal and privileged identities remain separate, and privileged
account creation is not enabled by default.

## State labels

The repository uses `VERIFIED LIVE`, `OFFLINE TESTED`, `READY FOR DEPLOYMENT`
and `PLANNED` exactly as defined in [validation status](VALIDATION-STATUS.md).
The architecture diagram is not proof that an unbuilt guest or link exists.
