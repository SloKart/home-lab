# Sanitized live-evidence checklist

Use this checklist only after an operator has run the isolated lab. It is a
capture plan, not evidence that any listed result is currently live. Keep
original output private and publish only reviewed, redacted copies.

## Capture rules

- Record UTC start/end, guest name, operator action, command, result and
  software/media version for every evidence item.
- Never capture passwords, password prompts, recovery keys, tokens, private
  keys, raw event exports, full command lines containing secrets, MAC
  addresses or physical host diagnostics.
- Redact personal names if a screenshot is not needed for the fictional
  portfolio; keep only synthetic aliases and the minimum context.
- Hash the private original and the sanitized copy separately. A matching
  hash proves byte equality, not that the evidence is complete.
- Label every item `LIVE-SANITIZED`, `OFFLINE`, or `SIMULATED`; never mix
  simulated fixture output with live command output.

## Required live records

### DC01

- [ ] `PREFLIGHT.CMD` result showing the expected computer, domain, one
      controller, SYSVOL, NETLOGON and DC health checks.
- [ ] `VERIFY.CMD` result showing the owned 30-user company build, group
      nesting, share paths and GPO link.
- [ ] `AD-VALIDATION.CMD` output for AD DS, DNS, DHCP, GPO and SYSVOL/NETLOGON.
- [ ] A screenshot or text capture of the scoped `SK Demo - user screen lock`
      link and the workstation-only baseline link; do not show unrelated
      domain policy details.

### WS01

- [ ] `WS-VALIDATION.CMD` output for DNS, DC Locator, secure channel, Kerberos,
      SYSVOL/NETLOGON, time and resultant policy.
- [ ] `gpresult /r` or a redacted `gpresult /h` report showing only the
      expected scoped policies.
- [ ] A sanitized `ACCESS.CMD` result for `sk.hr` and `sk.finance` before
      transfer.
- [ ] After a full sign-out/sign-in, a transfer result showing old-share
      denial, new-share success and one common/reference access.
- [ ] A new-session disabled-account test, explicitly separated from any
      existing SMB session or Kerberos ticket.

### FS01 and file access

- [ ] `FS01-file-services.ps1 -Mode Verify` result after migration.
- [ ] `FS01-AUDIT.PS1` report showing the nine owned shares, Access-Based
      Enumeration, matching SMB/NTFS group principals, no direct user ACLs and
      measured free space.
- [ ] One authorized and one unauthorized synthetic-file test, with the
      unavailable-resource case recorded separately from Access Denied.

### Network and monitoring

- [ ] Sanitized OPNsense rule review showing default deny, required lab
      exceptions, logging and no WAN exposure.
- [ ] DNS, DHCP, Kerberos, LDAP, SMB, NTP and isolation checks from the
      approved test hosts.
- [ ] WEF subscription name, source list, channels and runtime status.
- [ ] Sysmon local channel/configuration check on WS01/WS02, followed by one
      benign process event correlated with Security 4688 or PowerShell 4104.
- [ ] Security Onion/FW01/SRV01 ingestion evidence, if deployed, with
      addresses and usernames redacted.

### Recovery and portfolio

- [ ] Backup manifest for VM XML, disks, UEFI/TPM state, DC01 system state,
      GPO backup and FS01 data, stored privately.
- [ ] Tabletop or isolated-copy restore record with RTO/RPO observations.
- [ ] Screenshots limited to the requested state; do not publish raw
      Virtual Machine Manager host inventories or physical hardware details.

## Evidence record template

| Field | Value |
| --- | --- |
| Evidence ID | `LIVE-YYYYMMDD-NNN` |
| Classification | `LIVE-SANITIZED` / private original |
| UTC interval | |
| Guest and account alias | |
| Command or screenshot purpose | |
| Expected result | |
| Observed result | |
| Sanitization performed | |
| Original SHA-256 | private record |
| Sanitized SHA-256 | |
| Reviewer and disposition | publish / retain private / repeat |
