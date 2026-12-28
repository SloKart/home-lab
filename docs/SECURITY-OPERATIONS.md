# Defensive monitoring and investigation guide

This is a defensive, synthetic exercise. No live collector, malware sample,
credential attack or unauthorized scan is part of the repository.

## Collection design

Use Windows Event Forwarding to a dedicated collector when the lab grows:
configure a source-initiated subscription for approved workstation and
server security events, then forward from the collector to the monitoring
guest. Keep the Security log local as the authoritative source during an
incident. Security Onion can receive a separate, reviewed feed or mirrored
traffic; avoid duplicating every log source without a use case.

Recommended sources are Windows Security, PowerShell Operational,
Microsoft-Windows-Sysmon/Operational when Sysmon is deliberately deployed,
DNS Server, Group Policy Operational and Linux journald/audit logs. The
repository's [event fixture](../lab/05-siem-and-ir/events.csv) is synthetic.

## High-value event IDs

| Event ID | Source | Exercise meaning |
| ---: | --- | --- |
| 4624 / 4625 | Security | Successful / failed logon |
| 4740 | Security | Account lockout |
| 4720 / 4725 | Security | User created / disabled |
| 4724 | Security | Password reset attempt |
| 4728 / 4729 | Security | Global security group membership change |
| 4732 | Security | Local security group membership change |
| 4739 | Security | Domain policy change |
| 4719 | Security | Audit policy changed |
| 1102 | Security | Security audit log cleared |
| 4663 | Security | Object access, when SACLs are configured |
| 4688 | Security | Process creation, when enabled |
| 4104 | PowerShell Operational | Script block logging |

Event IDs are clues, not a complete incident narrative. Correlate UTC time,
subject, target, workstation, source address and the relevant change record.

## Safe validation commands

Run only on authorized lab guests:

```powershell
gpresult /h C:\Temp\ws01-gp.html
wevtutil qe Security /q:"*[System[(EventID=4624 or EventID=4625)]]" /c:10 /f:text
wevtutil qe Microsoft-Windows-PowerShell/Operational /q:"*[System[(EventID=4104)]]" /c:10 /f:text
auditpol /get /subcategory:"Process Creation"
Get-WinEvent -LogName Security -MaxEvents 20 | Select-Object TimeCreated,Id,ProviderName,Message
```

The read-only `analyze_events.py` script processes exported CSV fixtures and
prints a high-signal timeline. Mark all exported records as `SIMULATED` or
`LIVE-SANITIZED` before handing them to a portfolio reviewer.

For policy evidence, `gpresult /r` or `gpresult /h` is the supported Windows
resultant-policy report; see [Microsoft's gpresult reference](https://learn.microsoft.com/windows-server/administration/windows-commands/gpresult).
For a future Security Onion guest, the current plan must meet the official
Standalone minimum of 4 CPU cores, 24 GiB RAM and 200 GiB storage; the
[Security Onion hardware guide](https://docs.securityonion.net/en/3/main/hardware/)
also warns that traffic and enabled services can require substantially more.

## Investigation note template

Record: case number, initial report, UTC start, scope, affected identities
and assets, hypothesis, event timeline, evidence filenames and hashes,
containment decision, recovery steps, validation, root cause, gaps and
lessons learned. Preserve originals read-only and analyze a working copy.
Hash equality proves byte equality; it does not prove that a source is
complete or trustworthy.
