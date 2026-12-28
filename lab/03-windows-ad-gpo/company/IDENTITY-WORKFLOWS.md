# Identity lifecycle workflows

These commands run on the isolated `DC01` after `PREFLIGHT.CMD` and
`VERIFY.CMD` pass. The script refuses accounts outside the owned `SK-Demo`
OU and does not contain passwords. Run a preview or `-WhatIf` before a change;
passwords are entered only at the secure interactive prompt.

The command names below map the requested administrative tool names to the
single reviewed PowerShell entry point:

| Administrative action | Reviewed operation |
| --- | --- |
| `Get-LabEmployee` | `-Operation Get` |
| `New-LabEmployee` | `-Operation New -CsvPath` |
| `Set-LabEmployeeDepartment` | `-Operation Transfer -Department` |
| `Set-LabEmployeeManager` | `-Operation SetManager -ManagerSam` |
| `Disable-LabEmployee` | `-Operation Disable` |
| `Enable-LabEmployee` | `-Operation Enable` |
| `Unlock-LabEmployee` | `-Operation Unlock` |
| `Reset-LabEmployeePassword` | `-Operation ResetPassword` |
| `Get-LabEmployeeAccess` | `-Operation AccessReview` |
| `Get-LabInactiveAccounts` | `-Operation Inactive` |
| `Get-LabGroupMembership` | `-Operation GroupMembership` |
| `Export-LabAccessReview` | `-Operation ExportAccessReview -OutputPath` |

Find the mounted CD by its `SKCOMPANY` volume label, then dot-source the
wrapper. This avoids assuming that Windows assigned a particular drive letter:

```powershell
$media = ((Get-Volume -FileSystemLabel 'SKCOMPANY').DriveLetter + ':')
$tool = Join-Path $media 'IDENTITY-LIFECYCLE.PS1'
. (Join-Path $media 'IDENTITY-CMDLETS.PS1')
```

The dot-sourced wrapper exposes the command names in the table below. The
underlying lifecycle script remains the single reviewed implementation.

## 1. Hire a new employee

Prepare a reviewed CSV with the same columns as `STAFF.CSV`. The operation
validates all rows, duplicate SAM accounts, duplicate employee IDs, target
department OUs, manager scope and fictional email/extension formats before
creating any account.

```powershell
New-LabEmployee -CsvPath 'C:\Temp\approved-new-hire.csv' -WhatIf
New-LabEmployee -CsvPath 'C:\Temp\approved-new-hire.csv'
Get-LabEmployee -SamAccountName 'sk.newhire'
```

New accounts are disabled. Use the approved enable workflow only after the
identity and access review is complete.

## 2. Transfer a department

The transfer removes the old department global-group membership, moves the
user to the target OU, updates the department and adds the new role group.
Require a full sign-out/sign-in before testing access.

```powershell
Set-LabEmployeeDepartment -SamAccountName 'sk.hr' -Department Finance -WhatIf
Set-LabEmployeeDepartment -SamAccountName 'sk.hr' -Department Finance
Get-LabEmployeeAccess -SamAccountName 'sk.hr'
```

## 3. Change a manager

Manager changes reject self-management and reporting cycles.

```powershell
Set-LabEmployeeManager -SamAccountName 'sk.hr' -ManagerSam 'sk.jwong' -WhatIf
Set-LabEmployeeManager -SamAccountName 'sk.hr' -ManagerSam 'sk.jwong'
```

## 4. Reset a forgotten password

Confirm identity through the approved help-desk process first. The secure
prompt is intentionally not accepted through a command-line argument.

```powershell
Reset-LabEmployeePassword -SamAccountName 'sk.hr'
```

## 5. Unlock an account

Review recent failed-logon events before unlocking.

```powershell
Unlock-LabEmployee -SamAccountName 'sk.hr' -WhatIf
Unlock-LabEmployee -SamAccountName 'sk.hr'
```

## 6. Review access and inactive accounts

```powershell
Get-LabEmployeeAccess -SamAccountName 'sk.hr'
Get-LabGroupMembership -SamAccountName 'sk.hr'
Get-LabInactiveAccounts
Export-LabAccessReview -OutputPath 'C:\Temp\sk-access-review.csv'
```

Keep the export private until usernames and other local details are
sanitized.

## 7. Offboard an employee

Disable first, then review group memberships and assigned assets. Existing
sessions and Kerberos tickets can persist; this workflow does not pretend to
terminate them automatically.

```powershell
Disable-LabEmployee -SamAccountName 'sk.hr' -WhatIf
Disable-LabEmployee -SamAccountName 'sk.hr'
Get-LabEmployeeAccess -SamAccountName 'sk.hr'
```

Use the asset offboarding checklist in `lab/10-assets/asset_tools.py` and
record the ticket/approval separately. Do not remove a user or unrelated
group as an improvised rollback.

## 8. Confirm removal of inappropriate access

After an approved transfer or access correction, inspect both the old and new
role paths. The old global group must be absent, the new global group must be
present, and the account's effective resource groups must match the approved
access review.

```powershell
Set-LabEmployeeDepartment -SamAccountName 'sk.hr' -Department Finance -WhatIf
Set-LabEmployeeDepartment -SamAccountName 'sk.hr' -Department Finance
Get-LabEmployeeAccess -SamAccountName 'sk.hr'
Get-LabGroupMembership -SamAccountName 'sk.hr'
Get-ADGroupMember -Identity 'SK-G-HR'
Get-ADGroupMember -Identity 'SK-G-Finance'
```

Then sign out and sign in again on WS01 and run `ACCESS.CMD`. Record both the
denied old-share test and the successful new-share test. If a stale session,
Kerberos ticket or direct ACL still grants access, stop and investigate; do
not improvise a direct user ACL or delete an unrelated group.
