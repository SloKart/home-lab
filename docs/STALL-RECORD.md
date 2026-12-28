# Development stall record

## 2026-12-28 — live-validation boundary

The offline implementation pass reached a hard boundary: this session could
not access the Windows guests, the privileged `qemu:///system` libvirt
connection, or the isolated lab network services. Therefore it could not
honestly perform or verify the remaining live operations:

- AD/GPO delivery and workstation policy acceptance;
- FS01 migration, SMB effective-permission tests and print validation;
- OPNsense/DHCP/firewall behavior;
- WEF, Sysmon and Security Onion ingestion;
- Linux guest hardening, DFIR operation and backup/restore recovery.

No permissions, host networking, physical interfaces, SELinux policy, virtual
machines or live Windows state were changed to work around the boundary.

The repository remains useful and deployable offline: source guards, operator
runbooks, synthetic fixtures, tests, the sanitized evidence checklist and the
`SK-Company-v14.iso` artifact are present. Resume live validation only from an
authorized maintenance session, starting with the preflight and checksum steps
in `docs/DEPLOYMENT-RUNBOOK.md`; record sanitized results in
`docs/LIVE-EVIDENCE-CHECKLIST.md`.

## Fresh read-only recheck

The later host audit improved the diagnosis but did not remove the boundary:

- `/dev/kvm` is readable and the system libvirt enumeration briefly listed the
  existing `DC01`, `WS01`, `Kali`, `labtainers`, `ol9` and `win2k25` guests;
- the existing guests were reported shut off, and the system networks included
  `default`, `isolated-span` and `ovs-lab`;
- repeated guest/network queries then failed with cancelled system-connection
  authentication, while `ovs-vsctl` was denied access to its database socket;
- the assignment forbids modifying or starting existing VMs, so no sudo,
  authentication workaround or live mutation was attempted.

The remaining live blocker is therefore authorized operator access to the
existing guests and their approved console/session, not missing repository
automation.
