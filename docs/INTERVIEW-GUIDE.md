# Portfolio and interview guide

This project demonstrates a personal lab, not paid enterprise employment.
Use only the verified claims in [validation status](VALIDATION-STATUS.md).

## Honest portfolio bullets

Verified or offline-tested examples:

- Built a Windows Server 2025 AD/DNS lab on Fedora KVM and verified a Windows
  11 workstation's domain membership and computer secure channel after reboot.
- Designed a scoped AGDLP identity model for 30 fictional employees across
  six departments, with explicit ownership markers and offline regression
  tests.
- Wrote PowerShell 5.1-compatible deployment and lifecycle tooling with
  Preview/Verify modes, secure interactive password prompts, `-WhatIf`, and
  conservative resource checks.
- Created reproducible offline ISO media with source read-back verification,
  SHA-256 output and a documented live-validation boundary.
- Built synthetic event, ticket, asset and evidence-manifest exercises that
  distinguish simulated analysis from live evidence.

Do not claim that the company package, FS01 migration, GPO delivery, SIEM,
firewall or disaster recovery has been live-validated until the evidence is
recorded.

## Interview prompts and answer guide

**Why does AD need DNS?** AD publishes service records used for domain
controller discovery, Kerberos and LDAP. A client pointed at an unrelated DNS
resolver may still have network reachability but fail domain operations.

**How is access assigned?** Accounts enter a global role group; the global
group is nested in a domain-local resource group; the resource group receives
SMB and NTFS permissions. A transfer changes the account's OU, department and
role membership, then a fresh logon refreshes the authorization token.

**How would you diagnose a failed domain logon?** Check time, client DNS,
SRV resolution, reachability to the DC, account status and lockout, secure
channel, SYSVOL/NETLOGON and the relevant Security log events. I would avoid
resetting policies or rejoining the machine before evidence shows that is
necessary.

**How does isolation work?** OVS port groups represent lab VLANs and FW01
provides explicit routed policy. The training VLAN has no physical uplink or
default route. A mirror is observation traffic, not a management path.

**What is a key limitation?** Most new work is offline-tested or ready for
deployment. Desktop tests cannot prove Windows cmdlet behavior, GPO delivery,
effective ACLs, live event forwarding or restore success; those require the
isolated lab and sanitized evidence.

**What would you do after a suspicious account event?** Preserve and hash
the relevant exports, establish a UTC timeline, disable the fictional
account if authorized, review group changes and sessions, contain narrowly,
then recover and record gaps. I would not run credential attacks or alter
evidence to make the case fit a hypothesis.
