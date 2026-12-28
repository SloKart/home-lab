# Operations, backup and recovery notes

## Routine operations

- Use `lab/operations.py` to validate the synthetic service desk and asset
  records. These are training fixtures, not real tickets or inventory.
- Use `lab/05-siem-and-ir/analyze_events.py` for sanitized CSV exports. The
  event IDs are examples for analysis practice, not collected telemetry.
- Use `lab/07-dfir/evidence_manifest.py` against a copied evidence directory.
  Keep the manifest outside the evidence root and compare it before and after
  transfer. The tool hashes files and does not follow symlinks.

## Backup plan

Before a company build or role-change exercise, shut down the affected lab
guests cleanly and copy, as a set, the VM disk, inactive domain XML, UEFI
variable file and TPM state to private storage. Export the OVS/libvirt network
XML and keep a checksum manifest. A VM snapshot is a short-term rollback aid;
it is not a backup and does not replace an AD system-state backup.

For DC01, add a Windows Server system-state backup and a Group Policy backup
to the private recovery set before treating the directory as recoverable. Keep
the only DC's system-state and virtual disk recovery paths documented
separately. Do not restore a domain controller by casually copying an old disk
over a running guest; use supported virtualized-DC recovery procedures and
validate invocation ID, DNS, SYSVOL and time afterward.

Suggested tabletop targets:

1. A department file is deleted: restore a copy, compare its hash and verify
   that permissions remain group-based.
2. The only DC is unavailable: bring up the isolated backup copy, verify DNS,
   SYSVOL and NETLOGON, then validate a workstation trust channel.
3. A policy is corrupted: restore the scoped GPO backup, run `gpresult`, and
   confirm that Default Domain Policy was not changed.
4. An account is compromised: disable it, preserve a sanitized timeline,
   review group membership, reset credentials interactively, and retest access.

Record RTO/RPO for each exercise after measuring the actual storage and
operator time. No live snapshots, restores or guest mutations were performed
as part of offline preparation.
