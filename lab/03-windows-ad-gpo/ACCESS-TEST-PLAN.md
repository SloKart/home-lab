# File-access validation plan

This plan is for the isolated lab after the company build or FS01 migration.
It is not a claim that the access results have been observed. Use synthetic
documents only and record the exact account, host, share and UTC time.

## Test matrix

| Test | Account/session | Expected result |
| --- | --- | --- |
| Authorized department read/write | `SLOKART\sk.hr` on WS01 | `\\DC01\SK-HR\Welcome.txt` is readable and a disposable test file can be created only if approved |
| Unauthorized department access | `SLOKART\sk.hr` on WS01 | `\\DC01\SK-Finance\Welcome.txt` returns Access Denied |
| Transfer | `sk.hr` moved to Finance, then fully signed out/in | HR access is denied and Finance access succeeds |
| Disabled account | New sign-in after `Disable-LabEmployee` | Authentication is rejected; existing sessions and tickets are documented separately |
| Administrative recovery | Approved administrator | Share and NTFS inspection remains available without granting employee ACLs |
| Missing resource | Any test account | A missing host/share is reported as unavailable, not classified as Access Denied |

## Operator procedure

1. Verify DNS and `SYSVOL`/`NETLOGON` first. Confirm the user is in the
   expected global and domain-local groups with `Get-LabEmployeeAccess`.
2. Test a known `Welcome.txt` path, then a path in the wrong department.
   Capture the exact exception or SMB status. Do not use `Test-Path` alone:
   it can collapse different failures into `$false`.
3. For a transfer, run the lifecycle `-WhatIf`, apply the approved change,
   sign out fully, sign in again, and repeat both allowed and denied tests.
   A new Kerberos token is required for a meaningful result.
4. For a disabled-account test, use a new session or a separate workstation.
   Do not infer that an already-open SMB session proves the account remains
   authorized.
5. Run `FS01-AUDIT.PS1` on FS01 after migration. Confirm the nine owned shares,
   Access-Based Enumeration, matching SMB/NTFS group principals, no direct
   user ACLs and sufficient free space.

Preserve the read-only command output privately. A network error, DNS failure,
or absent share must be investigated separately from an authorization denial.
