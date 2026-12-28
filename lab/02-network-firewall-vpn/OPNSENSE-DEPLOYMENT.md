# OPNsense deployment and validation

**State: READY FOR DEPLOYMENT.** This procedure assumes a fresh, disposable
FW01 guest with the WAN adapter disconnected until the console policy is
reviewed. It does not authorize changing Fedora networking or connecting the
lab to a physical uplink.

## Console-first configuration

1. In Virtual Machine Manager, attach only the reviewed OPNsense ISO to a
   newly approved FW01 definition. Connect the internal trunk to `ovs-lab`
   and leave the optional default-NAT WAN disconnected during initial policy
   work.
2. From the OPNsense console, identify the parent trunk NIC and create VLANs
   10, 20, 30 and 99. Assign only the internal VLAN interfaces and leave the
   parent unnumbered. Record interface-to-VLAN mapping before saving.
3. Set the gateway addresses from the [network plan](README.md). Keep VLAN
   99 without a gateway until quarantine has been tested. Enable DHCP only on
   the reviewed future scope; do not run a second CORP DHCP service while
   DC01 owns that scope.
4. Use the OPNsense WebGUI over the isolated management path to create aliases
   and interface rules. Keep the final logged default-deny rule below the
   explicit management, DNS, AD, SMB and monitoring rules. Do not expose the
   WebGUI or WireGuard listener on the WAN during initial setup.
5. Export the configuration from the supported OPNsense GUI to a private,
   access-controlled file. Treat the export as sensitive because it can
   contain encrypted secrets and topology details; never commit it.

## Required rule review

For every rule, record interface, action, source, destination, protocol,
port, logging choice and business purpose. Verify that CORP can reach DC01
for DNS/Kerberos/LDAP/SMB/SYSVOL and the approved monitoring destination, but
that TRAINING cannot reach CORP or the host. Keep the private-WAN rule and
general package-update egress disabled outside a supervised maintenance
window.

## Validation without trusting the GUI alone

From the console or WebGUI, save a sanitized ruleset review. Then run the
following from the relevant lab guests:

```powershell
Resolve-DnsName _ldap._tcp.dc._msdcs.ad.slokart.lab -Type SRV -Server 10.10.20.10
Test-NetConnection DC01 -Port 53
Test-NetConnection DC01 -Port 88
Test-NetConnection DC01 -Port 389
Test-NetConnection DC01 -Port 445
```

From Fedora, inspect only after an authorized operator has access to the
system hypervisor:

```bash
sudo ovs-vsctl show
sudo virsh -c qemu:///system net-dumpxml ovs-lab
```

Confirm VLAN 99 denies are logged, CORP-to-DC controls work, DHCP has one
owner, NTP is consistent and no physical interface appears on `ovs-lab`.
Test a missing resource separately from `Access Denied`; a DNS or route
failure is not an authorization result.

## Rollback

Disable only the newly created rules or restore the private configuration
export through the supported OPNsense interface after recording the current
state. Do not factory-reset a shared firewall, delete host bridges or change
Fedora NetworkManager to recover from a guest policy mistake.

References: [OPNsense firewall rules](https://docs.opnsense.org/manual/firewall.html)
and [OPNsense configuration backups](https://docs.opnsense.org/manual/backups.html).
