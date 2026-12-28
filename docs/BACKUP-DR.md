# Backup and disaster recovery plan

The machine-readable [recovery plan](../lab/08-backup-recovery/recovery-plan.json)
is checked offline with `python3 lab/08-backup-recovery/recovery_plan.py`. It
does not create backups or restore guests; it catches missing RTO/RPO targets,
single-source recovery plans, absent validation steps and unsafe snapshot-only
assumptions before a live recovery exercise.

Snapshots are convenient short-term checkpoints; they are not backups. A
backup is an independent, restorable copy with a recorded time, scope and
retention policy.

## Recovery objectives

| Service | RTO target | RPO target | Recovery source |
| --- | ---: | ---: | --- |
| DC01 AD/DNS | 4 hours | 24 hours | system-state backup plus VM configuration |
| FS01 shares | 4 hours | 24 hours | file-level or volume backup |
| WS01/WS02 | 8 hours | last user data backup | rebuild from reviewed media |
| LNX01 | 4 hours | 24 hours | configuration and data backup |
| Monitoring | 8 hours | 24 hours | configuration export; fixtures can be regenerated |

Before a risky lab change, export VM XML, disks, UEFI variables and TPM state
to private storage. Back up DC01 with Windows Server Backup system-state
procedures, and back up Group Policy with `Backup-GPO` to a separate reviewed
directory. Do not store passwords, recovery keys or private keys in Git.

Virtualized domain controllers have special restore requirements. Use
supported AD-aware recovery procedures and VM-Generation-ID-aware hypervisor
behavior; do not restore an old controller snapshot as a casual rollback.
After recovery verify DNS, SYSVOL/NETLOGON, replication status (if a second
controller is ever added), time and secure channel before joining clients.

## Tabletop exercises

1. **Deleted departmental file:** identify the file and owner, preserve the
   current state, restore to a separate path, compare hash and permissions,
   then obtain operator approval before replacing anything.
2. **Failed workstation:** isolate the failed guest, confirm user data is in
   the approved backup, rebuild with the reviewed Windows media, join the
   domain and validate the secure channel and GPO.
3. **Corrupt GPO:** capture `gpresult`, back up the current GPO, unlink the
   dedicated scoped GPO if necessary, restore the known-good GPO and validate
   on WS01. Never reset default domain policies as a shortcut.
4. **Failed file server:** keep DC01's initial demonstration shares intact,
   restore FS01 to an isolated path, verify SMB/NTFS permissions, then cut
   over only after an authorized test account succeeds and an unauthorized
   account is denied.
5. **Lost domain controller or DNS:** restore system state or rebuild only
   according to Microsoft AD recovery guidance; validate DNS SRV records,
   Kerberos time and SYSVOL before client recovery.
6. **Compromised fictional account:** disable the account, preserve relevant
   logs, review group membership and active sessions, reset credentials
   interactively and document what the evidence can and cannot establish.

No recovery test in this repository claims a live restore. The next operator
step is a non-destructive tabletop, followed by a restore test on copies.

Reference: [Microsoft: restore a virtualized domain controller](https://learn.microsoft.com/windows-server/identity/ad-ds/manage/virtual-dc/restore-virtualized-domain-controller)
and [Microsoft: safely virtualizing AD DS](https://learn.microsoft.com/windows-server/identity/ad-ds/introduction-to-active-directory-domain-services-ad-ds-virtualization-level-100).
