# Fedora KVM lab | First boot to first ticket

**First milestone completed · December 27, 2026**

I deployed Active Directory and DNS on Windows Server 2025, enrolled a Windows 11 workstation and verified computer trust after reboot. [Read the deployment log](03-windows-ad-gpo/domain-join.md) for the steps I used and the remaining SYSVOL check.

The instructions below cover the full planned environment. For a new build, follow the sequence below. For an existing domain, skip the forest creation step. Review the current configuration before applying any provisioning template.

Use virt-manager's **QEMU/KVM system** connection (`qemu:///system`). All changes below are confined to a new lab. Use a disposable environment if this host already runs important VMs. A virtual network is not a malware sandbox.

## 1. Inventory before changing anything

From the repository root run the following as your normal user. Python 3.11+ suffices for preview. Keep the output local. Adjust the directory if your ISOs are elsewhere.

```bash
python3 lab/virtlab.py --media "$HOME/Downloads"
python3 lab/01-virtualization-kvm/lab_inventory.py --media "$HOME/Downloads"
python3 -m unittest discover -s lab -v
python3 -m unittest discover -s checks -v
virt-host-validate qemu
virsh -c qemu:///system list --all
virsh -c qemu:///system net-list --all
df -h /var/lib/libvirt/images
free -h
ip route
```

The inventory only looks at filenames in that directory. Verify publisher checksums and actual editions. Identify the forensic image before attaching it. A forensic appliance or live-only ISO may require import or live boot instead. Never attach a host device or original evidence disk. Confirm Windows 11 is a domain-capable edition. The design targets Server 2025 Desktop Experience and Security Onion 3.1 Standalone. Recheck the vendor's version-specific guidance if your media differs.

| Guest | vCPU | RAM GiB | Disk GiB | Interface order |
| --- | ---: | ---: | ---: | --- |
| FW01 | 2 | 4 | 32 | trunk, default NAT down |
| DC01 | 2 | 6 | 80 | corp |
| WS01 | 4 | 8 | 100 | corp |
| FS01 | 4 | 8 | 120 | corp |
| WS02 | 4 | 8 | 100 | corp |
| LNX01 | 2 | 4 | 48 | mgmt |
| SRV01 | 2 | 4 | 48 | dmz |
| SOC01 (legacy SO01) | 6 | 32 | 300 | mgmt, span |
| DFIR01 | 4 | 8 | 96 | none |
| KALI01 | 2 | 4 | 50 | attack down |

**Core:** 14 GiB. **Business:** 30 GiB. **Security target:** 70 GiB across seven guests. Keep DFIR01 and KALI01 off until needed. Full disk ceilings total 974 GiB before snapshots, ISOs, host files and evidence. Sparse files grow. Keep separate headroom for captures and stop recording before the host fills. The installer checks only the selected guest and reserves 30 GiB of disk and 8 GiB of available RAM. It cannot guarantee future capacity.

## 2. Prepare the dedicated switch

Check for existing names, subnets, physical uplinks, firewall zones and VPN route conflicts first. Stop on any collision. Required Fedora tools include virt-manager, virt-install, libvirt's QEMU driver, Open vSwitch, OVMF and swtpm. Keep SELinux enforcing. Confirm OVS is running. If access to OVS requires privileges, run the checks from a trusted admin session after reviewing the code. Do not make the OVS socket world writable.

Only on a clean host with no existing `ovs-lab` bridge or network:

```bash
sudo ovs-vsctl add-br ovs-lab
sudo ovs-vsctl list-ports ovs-lab
sudo virsh -c qemu:///system net-define lab/01-virtualization-kvm/ovs-lab.xml
sudo virsh -c qemu:///system net-start ovs-lab
sudo virsh -c qemu:///system net-dumpxml ovs-lab
```

The initial port list must be empty. Never add a physical uplink, host IP or host route to this bridge. Check that NetworkManager has not assigned it a connection. Leave libvirt's existing default NAT network separate. Confirm it is actually NAT and its range is compatible with the [firewall plan](02-network-firewall-vpn/README.md). No automatic network start is configured. After a host reboot start the lab network before starting guests.

### Check all three core guests before first install

Run from the repository root **after** the isolated switch is prepared and **before** any of the three guests exists. Replace the three paths. Use a reviewed local checkout and an account authorized to read the system hypervisor and bridge.

```bash
python3 lab/core_check.py --fw01 /path/to/OPNsense.iso \
  --dc01 /path/to/server.iso --ws01 /path/to/windows11.iso
```

This checks media descriptors, not authenticity. Compare published digests first. A BLOCK result means the inputs or host need review. The check requires 26 GiB of available RAM and 242 GiB of free storage including reserves. It requests installer XML without starting the guests. If the default NAT pool includes .2, leave WAN disconnected and resolve the address conflict first. Avoid changing a shared default network for this lab. Do not publish preflight output with local paths.

Fedora package check: `rpm -q virt-manager virt-install libvirt-daemon-kvm openvswitch swtpm edk2-ovmf`. The GUI and virt-install are separate packages.

## 3. Create one guest at a time

Use trusted media in a libvirt-readable directory with appropriate SELinux labels. Substitute the real ISO path. OPNsense and Ubuntu Server are additional media if absent. The first invocation prints the proposed command without executing it. The second creates a new qcow2 and launches an installer. Open its console in virt-manager. Do not run both a GUI install and the helper for the same guest.

```bash
python3 lab/virtlab.py FW01 --iso /var/lib/libvirt/images/firewall.iso
# Only after reviewing the preview and confirming the bridge is isolated
sudo python3 lab/virtlab.py FW01 --iso /var/lib/libvirt/images/firewall.iso --install
```

The helper checks rendered XML before launching. If a local virt-install version rejects a setting, inspect `virt-install --network=?` and `virt-install --boot=?`. Use virt-manager's Customize before install option as a fallback. Set the same resources and explicitly set each adapter's source in XML. For example, the DC uses `<source network='ovs-lab' portgroup='corp'/>`. Use SATA and e1000e for Windows, UEFI Secure Boot with enrolled keys and a virtual TPM 2.0 for WS01. Do not bypass guest requirements. Verify inactive XML and actual OVS tags after boot. A missing port group is parked, not a working adapter.

1. **FW01** — Map the NICs by MAC in the console. Create tagged VLANs 10, 20, 30 and 99 on the trunk. Leave the parent unnumbered. Use the gateway addresses in the firewall plan. Start with deny by default and WAN disconnected. No DHCP on CORP. Use the console or an isolated temporary admin guest on MGMT for setup. Verify that WAN access to local host services, home LAN and upstream private networks is blocked before connecting NAT for controlled updates. Keep the VPN endpoint rule separate.
2. **DC01** — Install Server Desktop Experience on CORP. Rename the fresh guest DC01 and reboot. Verify a single active adapter and no conflicting address. Review the [PowerShell file](03-windows-ad-gpo/provision-ad-and-gpos.ps1), then dot-source it in elevated Windows PowerShell and call `Invoke-Stage1PromoteDC`. After promotion and reboot, dot-source again and call `Invoke-Stage2ConfigureAD`. Each stage is intended for a fresh system. Do not rerun blindly after a partial failure. Use unique lab-only passwords. Validate DHCP authorization and DNS before joining a workstation.
3. **WS01** — Join the lab domain after checking the lease, time and DC DNS. Move its computer object to Corp-Workstations. Verify domain trust with `Test-ComputerSecureChannel`, then inspect `gpresult /r /scope computer` as administrator. Verify local admin password backup metadata without exposing the password. Enable process creation auditing on the endpoint via policy if required. DC-only audit settings are insufficient.
4. **SRV01** — Install Ubuntu on DMZ with static addressing. Check console fallback and key login for labadmin before applying [Ansible](04-linux-server-ansible/harden-dmz.yml). Use a dedicated one-host inventory and community.general. Run syntax check and check mode first. Confirm effective SSH settings with `sshd -T`, then test a second admin session before dropping the first. Verify the Nginx page, audit rules and log receipt.
5. **SOC01** (legacy `SO01`) — Before booting, assign the capture adapter the XML target `<target dev='soc01-span'/>` and portgroup span, as in the helper. Keep this NIC unnumbered. For an existing historical SO01 guest, retain its `so01-span` target. For automatic mirroring review the [optional hook](01-virtualization-kvm/qemu-span-hook.sh). On systems supporting qemu.d, install a separate executable under /etc/libvirt/hooks/qemu.d/ without replacing existing hooks, restore its SELinux context, and arrange a maintenance restart of the relevant libvirt daemon if required. Check for previous lab mirrors before installing. No stale mirrors are removed automatically. Confirm the mirror and both NICs using `sudo ovs-vsctl list Mirror` and `sudo ovs-vsctl show`. Confirm an actual DNS transaction reaches Zeek. Mirror configuration alone is not proof. Use the [first ticket](05-siem-and-ir/README.md).
6. **DFIR01 / KALI01** — Optional. Keep evidence analysis offline and VLAN 99 quarantined. Use synthetic artifacts only. This build does not require any offensive tools.

## 4. Repeat and recover

```bash
bash lab/01-virtualization-kvm/labctl.sh status core
bash lab/01-virtualization-kvm/labctl.sh start core
bash lab/01-virtualization-kvm/labctl.sh stop core
```

The controller accepts the read-only planning profiles `core`, `business`,
`security` and `forensics` (the historical names `gateway-core`, `web`, `soc`
and `offline` remain aliases). `core` starts DC01 and WS01; `business` starts
DC01, WS01, FS01 and WS02; `security` adds FW01 and SOC01; `forensics`
selects DFIR01 only. These commands still require an explicit operator
invocation and confirmations for FW01/DC01.
See [the profile notes](01-virtualization-kvm/PROFILES.md) before changing
which guests run together.

Use matching profiles for start and stop. Stop dependent machines first. Never stop a shared gateway under a running workload. For the first baseline, shut down cleanly and back up the entire set including VM XML, disks, UEFI variables and TPM state to private storage. Test restore on an isolated copy. Avoid reverting only a domain controller. For rollback of the **new network only**, shut down all attached guests, confirm no ports or consumers remain, then stop and undefine only the lab network and remove only the bridge you created. Keep disks intact.

## References

- [libvirt network XML](https://libvirt.org/formatnetwork.html) · [QEMU hook lifecycle](https://libvirt.org/hooks.html) · [OVS mirroring](https://docs.openvswitch.org/en/latest/faq/configuration/)
- [Security Onion sizing](https://docs.securityonion.net/en/3/main/hardware/) · [Agent mode](https://docs.securityonion.net/en/3/main/elastic-agent/) · [Firewall](https://docs.securityonion.net/en/3/main/firewall/)
- [Windows Server release information](https://learn.microsoft.com/en-us/windows-server/get-started/windows-server-release-info)
