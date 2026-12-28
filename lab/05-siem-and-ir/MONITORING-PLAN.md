# Defensive monitoring plan

**State: READY FOR DEPLOYMENT.** This document prepares a small lab for
defensive monitoring; it does not claim that Security Onion, Windows Event
Forwarding or a collector is live.

## Collection design

| Source | Collection target | Useful records | Validation |
| --- | --- | --- | --- |
| DC01 Security log | WEC/Security Onion | 4624/4625, 4740, 4720, 4724, 4725, 4728/4729, 4719, 1102 | Generate ordinary lab activity and correlate UTC timestamps |
| WS01 Security log | WEC/Security Onion | 4624/4625, 4688, 4663, logon and policy events | Confirm the client sends only over the planned management path |
| WS01 PowerShell Operational | WEC/Security Onion | 4104 script-block records | Run a harmless administrative command and verify the record |
| WS01 / WS02 Sysmon Operational | WEC/Security Onion | Reviewed process, network and file telemetry | Confirm the local channel and active configuration before forwarding |
| DC01 DNS Server log | Security Onion or local export | queries, failures and SRV discovery | Compare with `Resolve-DnsName` on WS01 |
| FW01 filterlog | SOC01 over planned syslog path | deny/allow decisions | Validate receiver separately from packet capture |
| SRV01 auditd/rsyslog | SOC01 over DMZ syslog path | exec, SSH, service and file events | Compare a benign command with the host log |

Avoid collecting broad personal data. Use lab aliases and sanitized exports
for portfolio evidence. Keep the unredacted event source private.

## Event review priorities

1. Start with account lockout, disablement, password reset, group changes,
   audit-policy changes and Security log clearing.
2. Correlate subject, target, source host and UTC time before assigning cause.
3. Treat a failed file-access event as an authorization clue, not proof of
   malicious intent; compare it with the requested department role.
4. Preserve the original export, hash a copy with `lab/07-dfir/evidence_manifest.py`,
   and record the analyst decision in an incident notebook.

`analyze_events.py --high-signal` is an offline exercise tool for the checked-
in fixture. It is not a Windows event collector and does not replace WEC,
Elastic Agent, Zeek or Suricata.

## Safe exercise

Use normal domain administration only: lock/unlock the synthetic pilot,
perform an approved group transfer, access a permitted and denied demo file,
and run a harmless PowerShell command. Confirm the expected records, then
remove only temporary test data. Do not perform credential attacks, scanning,
malware execution or evasion tests.
