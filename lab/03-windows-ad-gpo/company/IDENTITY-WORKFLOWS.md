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

Set a private path for the script when working from the mounted CD:

```powershell
$tool = 'D:\IDENTITY-LIFECYCLE.PS1'
```

## 1. Hire a new employee

Prepare a reviewed CSV with the same columns as `STAFF.CSV`. The operation
validates all rows, duplicate SAM accounts, duplicate employee IDs, target
department OUs, manager scope and fictional email/extension formats before
creating any account.

```powershell
& $tool -Operation New -CsvPath 'C:\Temp\approved-new-hire.csv' -WhatIf
& $tool -Operation New -CsvPath 'C:\Temp\approved-new-hire.csv'
& $tool -Operation Get -SamAccountName 'sk.newhire'
```

New accounts are disabled. Use the approved enable workflow only after the
identity and access review is complete.

## 2. Transfer a department

The transfer removes the old department global-group membership, moves the
user to the target OU, updates the department and adds the new role group.
Require a full sign-out/sign-in before testing access.

```powershell
& $tool -Operation Transfer -SamAccountName 'sk.hr' -Department Finance -WhatIf
& $tool -Operation Transfer -SamAccountName 'sk.hr' -Department Finance
& $tool -Operation AccessReview -SamAccountName 'sk.hr'
```

## 3. Change a manager

Manager changes reject self-management and reporting cycles.

```powershell
& $tool -Operation SetManager -SamAccountName 'sk.hr' -ManagerSam 'sk.jwong' -WhatIf
& $tool -Operation SetManager -SamAccountName 'sk.hr' -ManagerSam 'sk.jwong'
```

## 4. Reset a forgotten password

Confirm identity through the approved help-desk process first. The secure
prompt is intentionally not accepted through a command-line argument.

```powershell
& $tool -Operation ResetPassword -SamAccountName 'sk.hr'
```

## 5. Unlock an account

Review recent failed-logon events before unlocking.

```powershell
& $tool -Operation Unlock -SamAccountName 'sk.hr' -WhatIf
& $tool -Operation Unlock -SamAccountName 'sk.hr'
```

## 6. Review access and inactive accounts

```powershell
& $tool -Operation AccessReview -SamAccountName 'sk.hr'
& $tool -Operation GroupMembership -SamAccountName 'sk.hr'
& $tool -Operation Inactive
& $tool -Operation ExportAccessReview -OutputPath 'C:\Temp\sk-access-review.csv'
```

Keep the export private until usernames and other local details are
sanitized.

## 7. Offboard an employee

Disable first, then review group memberships and assigned assets. Existing
sessions and Kerberos tickets can persist; this workflow does not pretend to
terminate them automatically.

```powershell
& $tool -Operation Disable -SamAccountName 'sk.hr' -WhatIf
& $tool -Operation Disable -SamAccountName 'sk.hr'
& $tool -Operation AccessReview -SamAccountName 'sk.hr'
```

Use the asset offboarding checklist in `lab/10-assets/asset_tools.py` and
record the ticket/approval separately. Do not remove a user or unrelated
group as an improvised rollback.
