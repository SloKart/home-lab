# Scoped Group Policy plan

The existing provisioning script now links `SEC-Baseline-Workstations` to
`OU=Corp-Workstations,DC=ad,DC=slokart,DC=lab`, rather than the domain root.
That prevents the workstation baseline from applying to DC01 merely because
it is a member of the domain. The company demonstration's user GPO remains
linked only to `OU=SK-Demo,...`.

| GPO / setting | Target | Purpose | Validation |
| --- | --- | --- | --- |
| `SEC-Baseline-Workstations` / PowerShell Script Block Logging | Corp-Workstations | Event 4104 visibility | `gpresult /h`, registry policy and PowerShell Operational log |
| `SEC-Baseline-Workstations` / process command-line auditing | Corp-Workstations | Event 4688 includes command line | `auditpol`, Security log and `gpresult` |
| `SEC-Baseline-Workstations` / SMB server signing | Corp-Workstations | Harden member workstations that serve SMB | `Get-SmbServerConfiguration` |
| `SEC-Baseline-Workstations` / Windows LAPS readiness | Corp-Workstations | Prepare managed local admin rotation | Confirm schema and policy metadata without exposing a password |
| `SK Demo - user screen lock` | SK-Demo users | 15-minute user lock exercise | `gpresult /r /scope user` and resultant-set review |

The scripts do not edit Default Domain Policy or Default Domain Controllers
Policy, do not weaken Defender, and do not apply experimental workstation
restrictions to DC01. Validate the actual Windows release and Microsoft
policy documentation before adding new settings.

## Deployment and rollback

On DC01, review `provision-ad-and-gpos.ps1` and run only its documented stage
after a backup. On an existing domain, use Group Policy Management to confirm
the link target before running `gpupdate`. Roll back by disabling or removing
the dedicated link/GPO after capturing `gpresult`; do not reset the default
domain policies. Record GPO GUIDs and link order in the live validation log.

## Expected checks

```powershell
gpresult /h C:\Temp\ws01-gp.html
gpresult /r /scope computer
Get-GPInheritance -Target 'OU=Corp-Workstations,DC=ad,DC=slokart,DC=lab'
wevtutil qe Microsoft-Windows-PowerShell/Operational /q:'*[System[(EventID=4104)]]' /c:5 /f:text
auditpol /get /subcategory:'Process Creation'
```

The company media also includes read-only `AD-VALIDATION.CMD` and
`WS-VALIDATION.CMD` launchers. Run them after `VERIFY.CMD` and after a fresh
workstation sign-in; they record evidence but do not repair policy, secure
channel or DNS state.

Offline tests establish scope and source safety only. They do not prove that
Windows applied the GPO or that the policy values are effective.
