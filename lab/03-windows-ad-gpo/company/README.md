# Department access, role changes and lifecycle helpers

Can a user move from HR to Finance, gain access to Finance files and lose access to HR files? This two-VM exercise checks both outcomes. Live Windows results are pending.

The package creates 30 fictional staff accounts in six department OUs under SK-Demo. `STAFF.CSV` includes employee IDs, managers, reserved lab email addresses, locations, extensions, workstation assignments and access roles. Only sk.hr and sk.finance start enabled. Six department global role groups nest inside six department domain-local groups that grant SMB Change and NTFS Modify on department folders. All employees also receive a common company share, read-only reference share and department managers receive a management-only share through separate AGDLP paths. A screen lock policy applies to the demo OU. Hosting shares on the DC is a shortcut for a disposable lab.

`IDENTITY-LIFECYCLE.PS1` supports scoped `Get`, `New`, `Transfer`, `SetManager`, `Disable`, `Enable`, `Unlock`, `ResetPassword`, `AccessReview`, `Inactive`, `GroupMembership` and `ExportAccessReview` operations. Dot-source `IDENTITY-CMDLETS.PS1` when you want conventional commands such as `New-LabEmployee` and `Get-LabEmployeeAccess`. Both entry points use `SupportsShouldProcess`, accept `-WhatIf`, reject users outside the owned OU, and never store passwords. Run them only on the lab DC after the company build has passed `VERIFY.CMD`.

See [IDENTITY-WORKFLOWS.md](IDENTITY-WORKFLOWS.md) for complete hire,
transfer, manager, password, unlock, access-review and offboarding examples.

## Build on Fedora

From this directory run

```bash
python3 -m venv /tmp/sk-company-venv
/tmp/sk-company-venv/bin/python -m pip install pycdlib==1.23.0
/tmp/sk-company-venv/bin/python build.py --output /home/slokart/Development/home-lab/artifacts/SK-Company-v14.iso
```

The builder reads the committed PowerShell, CSV, workflow, command-wrapper and synthetic document sources, refuses to overwrite an existing image, verifies every file read back from the ISO, and writes a sidecar SHA-256 and source manifest next to the image. ISO timestamps may vary. Keep generated media and sidecars out of Git. The output above produces `/home/slokart/Development/home-lab/artifacts/SK-Company-v14.iso`, `/home/slokart/Development/home-lab/artifacts/SK-Company-v14.iso.sha256` and `/home/slokart/Development/home-lab/artifacts/SK-Company-v14.manifest.txt`.

## Run in the isolated lab

1. Back up the lab first. The scripts expect DC01 as the only controller for ad.slokart.lab (SLOKART) and a domain-joined WS01.
2. Mount the disc on DC01. Read README.TXT and review the scripts and roster. Run PREFLIGHT.CMD as administrator first; it is read-only and must pass. Then run PREVIEW.CMD as administrator. Stop if SYSVOL, NETLOGON, advertising or name checks fail. `MENU.CMD` is an equivalent menu-driven launcher.
3. Run APPLY.CMD as administrator, confirm with BUILD and enter two distinct lab passwords of at least 14 characters that meet domain policy. Run VERIFY.CMD and AD-VALIDATION.CMD elevated. Changes are not transactional. If setup stops midway, inspect the failure before doing anything else. Restore the backup for a clean reset.
4. Mount the disc on WS01. Sign in separately as each pilot and run ACCESS.CMD without elevation. Run WS-VALIDATION.CMD and check the policy in gpresult. Allow time for the S: mapping.
5. Sign sk.hr out fully. Run TRANSFER.CMD elevated on DC01 and confirm with MOVE. Sign back in on WS01 and repeat the test. Sign out before reversing with RETURN.CMD. DISABLE.CMD optionally disables sk.hr without terminating existing sessions.
6. `AD-VALIDATION.CMD` on DC01 and `WS-VALIDATION.CMD` on WS01 are read-only evidence checks for the directory, DNS, secure channel, ports, time and policy path. After validation, run `powershell.exe -NoProfile -File .\CAPTURE-LIVE-EVIDENCE.PS1 -Role DC01` (or `WS01`/`FS01` on the matching guest) to create a small private CSV handoff. Review and sanitize it before publication; it does not repair or reconfigure the guest.
7. `REMOVE.CMD` is a separately invoked, ownership-checked cleanup. It validates the SK-Demo marker, exact share paths and generated NETLOGON marker, then requires `REMOVE-SK-DEMO`. Back up first; removal is not a rollback for unrelated changes.

| Expected session | HR file | Finance file | S: share |
| --- | --- | --- | --- |
| sk.hr before transfer | Read | Denied | SK-HR |
| sk.finance | Denied | Read | SK-Finance |
| sk.hr after transfer | Denied | Read | SK-Finance |

## AGDLP and permissions

Each employee is a member of one `SK-G-<Department>` global role group. That group is nested in the matching `SK-L-<Department>` domain-local resource group. The resource group receives SMB Change and NTFS Modify only on its department folder. Built-in local administrators and SYSTEM retain full control for administration; employees receive no direct ACL entries and IT membership does not grant domain or local administrator rights.

| Resource | Authorized group | SMB | NTFS | Intended users |
| --- | --- | --- | --- | --- |
| `\\DC01\SK-HR` | `SK-L-HR` | Change | Modify | HR role group |
| `\\DC01\SK-Finance` | `SK-L-Finance` | Change | Modify | Finance role group |
| `\\DC01\SK-<Department>` | Matching domain-local group | Change | Modify | Matching department only |
| `\\DC01\SK-Company` | `SK-L-Company` | Change | Modify | All employees |
| `\\DC01\SK-Reference` | `SK-L-Company-Read` | Read | ReadAndExecute | All employees |
| `\\DC01\SK-Management` | `SK-L-Management` | Change | Modify | Executive and department managers |

The current build is a two-VM demonstration. A production-shaped follow-up is to move the folders and shares to FS01 while retaining the global-to-domain-local group model, then validate effective access after a fresh logon and Kerberos ticket refresh. The generated `SK-Drive.cmd` maps only the signed-in user's department and does not overwrite `S:` repeatedly for other departments. The demonstration also copies harmless synthetic reference documents into each department folder.

Record actual results separately. A missing file or network error does not prove access was denied. Keep passwords and raw logs private.

The dedicated-server follow-up includes the read-only [FS01 audit](../FS01-AUDIT.PS1),
[file-access test plan](../ACCESS-TEST-PLAN.md) and [print-services plan](../PRINT-SERVICES-PLAN.md).
