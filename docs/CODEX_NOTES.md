# Internal work checklist

- [x] Verify authoritative checkout and `enterprise-identity-management` branch.
- [x] Establish baseline: 61 tests passing before changes (55 lab + 6 checks).
- [x] Harden company roster, scoped removal and lifecycle source.
- [x] Add offline company, operations, event and evidence tests.
- [x] Build and verify a new company ISO without overwriting the old image.
- [x] Document validation states, recovery boundaries and portfolio claims.
- [x] Scope workstation GPOs away from the domain root and prepare FS01 shares.
- [x] Add resource profiles and a high-signal defensive event timeline.
- [x] Prepare LNX01 read-only health checks and Ansible safety notes.
- [x] Fix ISO descriptor scanning and add a later-sector regression test.
- [x] Final regression before the current extension: 65 tests passing (59 lab + 6 checks).
- [x] Extend the company package with common/reference/management shares,
      Windows-native validation launchers, WEF/OPNsense/DFIR runbooks, a
      read-only hypervisor inventory and offline asset-management proposals.
- [x] Final regression after the current extension: 80 tests passing (74 lab + 6 checks).
- [x] Commit/push the current extension and refresh the draft PR.
- [x] Define preview-capable FS01, WS02, LNX01 and canonical SOC01 guest profiles while retaining the SO01 compatibility alias.
- [x] Expose the requested identity lifecycle names as PowerShell wrappers and reject manager cycles in new-hire CSVs.
- [x] Add read-only FS01 storage/ACL reporting, explicit access tests and a scoped print-services plan.
- [x] Add a scoped Sysmon deployment and validation plan for WS01/WS02.
- [x] Add separate stdout-generated exercise and solution views for service-desk tickets.
- [x] Include a fictional contractor in the 30-person roster with a non-privileged access role.
- [ ] Obtain live Windows validation for the new company package.
- [ ] Complete privileged host/hypervisor inventory when an authorized session is available.
- [ ] Validate GPO delivery, FS01 migration, firewall policy, SIEM ingestion and backup recovery in the isolated lab.
