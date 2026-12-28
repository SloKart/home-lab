# LNX01 Linux administration plan

**State: READY FOR DEPLOYMENT.** LNX01 is a future dedicated administration
guest, not the Fedora workstation. The existing `harden-dmz.yml` is for SRV01
in the DMZ and should not be pointed at the host.

## Safe sequence

1. Install a supported Ubuntu Server guest on the DMZ or management segment
   selected by the network plan, with a separate `labadmin` key.
2. Verify a console fallback and a second SSH session before changing SSH.
3. Run `ansible-playbook --syntax-check`, then `--check --diff` against a
   one-host inventory. Review every change.
4. Apply during a maintenance window, keeping the console available.
5. Run `linux-health.sh` from the guest and verify `sshd -T`, audit rules,
   journald/rsyslog receipt, firewall state, time synchronization and disk
   utilization.

Never apply the playbook to the physical Fedora host. Keep SELinux enforcing
where supported and investigate denials with `ausearch`/`sealert`; do not
disable the control to make a task pass.

## Read-only health check

```bash
bash linux-health.sh
```

The script reports OS, kernel, memory, disk, time, SELinux, SSH and service
state without changing configuration. A failed or inactive optional service
is reported as a finding rather than repaired automatically.
