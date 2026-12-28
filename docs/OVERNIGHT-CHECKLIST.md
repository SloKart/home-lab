# Overnight implementation checklist

This file is a working record for the current development pass. It is not a
claim of live deployment.

- [x] Confirm the repository checkout and development branch.
- [x] Run the existing offline test suites before edits: 61 tests passed.
- [x] Inspect host capacity, available media and libvirt access boundaries.
- [x] Harden the company preflight and correct the generated logon mapping.
- [x] Add conservative, repeatable identity lifecycle validation.
- [x] Add offline regression tests for the Windows source and media manifest.
- [x] Rebuild the company ISO from the reviewed source and verify its digest.
- [x] Add a scoped read-only Windows evidence capture script and package it.
- [x] Add machine-validated network and Group Policy inventories.
- [x] Add a single offline acceptance harness and CI media gate.
- [x] Publish the CI acceptance JSON as a downloadable workflow artifact.
- [x] Add a high-confidence credential safety scan to the acceptance gate.
- [x] Add a static offline command center dashboard and publish it in CI.
- [x] Add a sanitized offline evidence bundle with a manifest and CI upload.
- [x] Add a read-only host readiness diagnostic for the stalled live boundary.
- [x] Add machine-validated RTO/RPO and recovery-source controls.
- [x] Add file-service, monitoring, recovery and portfolio operator guidance.
- [x] Add preview-capable FS01, WS02, LNX01 and SOC01 guest definitions.
- [x] Add lifecycle command wrappers, access-removal validation, FS01 audit,
      print planning and the complete scoped workstation GPO inventory.
- [x] Run the complete offline suite and review the final diff for secrets.
- [x] Commit and push the reviewed source changes; refresh the draft PR.

## Evidence boundary

The current checkout contains prior live evidence for DC01/WS01 domain
enrollment. The final offline regression is 108 tests (102 lab + 6 checks), and
SK-Company-v14.iso has a verified SHA-256 sidecar. Company deployment, GPO
delivery, FS01 migration, monitoring and recovery remain offline-tested or
ready-for-deployment until an operator runs them in the isolated Windows lab
and records sanitized results.

## Stall record

The autonomous pass stalled at the live-validation boundary because this
session has no authorized access to the Windows guests, libvirt's privileged
system connection, or the lab network services. No attempt was made to bypass
that boundary. Offline source work may continue; live deployment, firewall,
GPO, telemetry, backup/restore and DFIR acceptance must wait for an authorized
operator session. See the [live-evidence checklist](LIVE-EVIDENCE-CHECKLIST.md)
for the minimum evidence to collect when that session is available.

The fresh read-only host recheck is recorded in [STALL-RECORD.md](STALL-RECORD.md):
some libvirt enumeration became visible, but the guests remain shut off and
repeated guest/network queries still require unavailable authorization.
