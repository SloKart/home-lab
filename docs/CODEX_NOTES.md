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
- [x] Final regression: 65 tests passing (59 lab + 6 checks).
- [ ] Obtain live Windows validation for the new company package.
- [ ] Complete privileged host/hypervisor inventory when an authorized session is available.
- [ ] Validate GPO delivery, FS01 migration, firewall policy, SIEM ingestion and backup recovery in the isolated lab.
