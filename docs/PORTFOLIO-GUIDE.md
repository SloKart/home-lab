# Portfolio and interview guide

This is a personal learning lab. The strongest claims are the ones backed by
the deployment log and local tests; future work must stay labeled as such.

## Transferable competencies

- IT support: DNS, DHCP, domain enrollment, secure-channel checks and
  evidence-based ticket triage.
- Systems administration: AD DS, OU design, AGDLP, scoped GPO preparation,
  SMB/NTFS planning, lifecycle operations and recovery runbooks.
- Infrastructure: KVM/libvirt, OVS VLAN definitions, resource-aware profiles,
  startup ordering and fail-closed preflight checks.
- Defensive operations: Windows event IDs, synthetic log analysis, evidence
  hashing, incident scope and sanitized reporting.

## Truthful resume bullets

- Built and documented a Windows Server 2025 AD DS lab on Fedora KVM and
  verified a Windows 11 domain join and computer secure channel after reboot.
- Developed a read-only, ownership-checked AD demonstration package using
  AGDLP group nesting, scoped user GPOs, departmental shares and transfer
  verification.
- Added Python and shell preflight tests for libvirt/OVS configuration,
  resource checks, malformed media and rollback boundaries.
- Created offline validators for synthetic service tickets, asset records,
  Windows event fixtures and SHA-256 evidence manifests.
- Added machine-validated network and Group Policy inventories plus a single
  acceptance harness that produces reviewable JSON evidence without starting
  guests.
- Added machine-validated recovery objectives that make RTO/RPO, independent
  sources and restore verification explicit without pretending a live restore
  occurred.
- Added a fixture-backed service-desk metrics view for ticket priorities,
  categories, departments and asset lifecycle state.
- Added deterministic synthetic event risk scoring and JSON analyst handoff
  output while preserving the explicit simulated/live evidence boundary.
- Added a conservative credential-safety scan to the offline acceptance gate,
  including regression tests for safe placeholders and suspicious literals.
- Added a static command center dashboard that turns validated lab plans and
  synthetic operational data into a reviewable portfolio artifact.
- Added a portable sanitized evidence bundle with checksums, acceptance output
  and synthetic fixtures while excluding sensitive host and live-system data.

Do not claim production deployment, live GPO delivery, a functioning SIEM,
or professional employment experience from this repository alone.

## Interview prompts

1. Why does Active Directory depend on DNS SRV records?
2. How does AGDLP limit direct ACL assignments during a department transfer?
3. Why can a disabled account still appear to have access in an existing
   session?
4. How would you distinguish DNS failure from an HTTP service failure?
5. Why is a VM snapshot not an AD backup?
6. Which event IDs would you review for failed logons, lockouts, group changes,
   account disablement and event-log clearing?
7. How do the OVS port groups keep CORP separate from ATTACK?
8. What evidence is still required before calling this lab live-validated?
