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
- [x] Add file-service, monitoring, recovery and portfolio operator guidance.
- [x] Run the complete offline suite and review the final diff for secrets.
- [ ] Commit the reviewed source changes; push/PR only if authenticated access
      is available.

## Evidence boundary

The current checkout contains prior live evidence for DC01/WS01 domain
enrollment. Company deployment, GPO delivery, FS01 migration, monitoring and
recovery remain offline-tested or ready-for-deployment until an operator runs
them in the isolated Windows lab and records sanitized results.
