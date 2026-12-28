# Scoped Group Policy plan

The [machine-readable inventory](gpo-inventory.json) is checked offline with
`python3 lab/03-windows-ad-gpo/gpo_inventory.py`. It distinguishes the two
policies represented by current source from six planned controls and rejects
domain-root links or entries without a validation procedure.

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
| SEC-Defender-Workstations / Microsoft Defender Antivirus | Corp-Workstations | Keep real-time protection, cloud protection and tamper protection policy-aligned | Review effective Defender policy and protection state; never disable protection |
| SEC-Firewall-Workstations / Windows Defender Firewall | Corp-Workstations | Enforce domain-profile host firewall with narrow lab exceptions | Get-NetFirewallProfile, Windows Firewall log and a permitted/denied connection test |
| SEC-Update-Workstations / Windows Update | Corp-Workstations | Control update maintenance windows without bypassing security updates | gpresult, Windows Update event log and an approved maintenance test |
| SEC-Removable-Media-Workstations | Corp-Workstations | Prepare removable-storage restrictions after a pilot review | Test an approved device and denial event; do not lock out recovery media |
| SEC-Event-Log-Workstations | Corp-Workstations | Set reviewed log sizes, retention and forwarding prerequisites | Get-WinEvent -ListLog *, WEF runtime status and disk-space review |
| SEC-Standard-Users | Corp-Workstations plus approved security group | Keep ordinary users out of local Administrators and constrain only tested settings | Get-LocalGroupMember Administrators and gpresult |
| SK Demo - Drive Maps / current NETLOGON script | SK-Demo users | Map only the signed-in user's department share | Fresh sign-in, net use and direct authorized/denied share tests |
The scripts do not edit Default Domain Policy or Default Domain Controllers
Policy, do not weaken Defender, and do not apply experimental workstation
restrictions to DC01. Validate the actual Windows release and Microsoft
policy documentation before adding new settings.

The policy names above are an inventory and deployment boundary, not a claim
that every setting is already configured. Use supported Group Policy editors
and Windows security policy interfaces rather than inventing registry values.
Do not use a removable-media or standard-user pilot on DC01.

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

References: [Microsoft Group Policy overview](https://learn.microsoft.com/windows-server/identity/ad-ds/manage/group-policy/group-policy-overview),
[Microsoft Defender Antivirus policy settings](https://learn.microsoft.com/defender-endpoint/configure-defender-endpoints),
and [Windows Firewall with Advanced Security](https://learn.microsoft.com/windows/security/operating-system-security/network-security/windows-firewall/).
