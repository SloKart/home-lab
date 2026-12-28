# Small-business help-desk knowledge base

These entries support the synthetic tickets in `tickets.csv`. They are
operator checklists, not claims of real customer support work.

## Domain sign-in or share access

Confirm the user is using the lab domain, the endpoint points to DC01 for
DNS, and the account is enabled. Check the user's direct role group and the
matching domain-local group. After a transfer, require a full sign-out and
new sign-in so the Kerberos authorization token is refreshed. Distinguish
`Access Denied` from an unavailable host, DNS failure or a missing share.

## Group Policy not applying

Run `gpresult /r` and `gpresult /h`, check the target OU and security
filtering, then test SYSVOL and NETLOGON. Review Group Policy Operational
events and time synchronization. Do not edit the default policies to make a
scoped lab policy appear to work.

## DNS, DHCP or trust issue

Check the client address, gateway, DNS server, lease and clock first. Query
the AD SRV records, verify DC reachability, then run
`Test-ComputerSecureChannel -Verbose`. A trust repair or rejoin is a later
step after the evidence identifies a machine-account problem.

## Account lifecycle

Verify the approved request, use the lifecycle tool in `-WhatIf` mode when
available, make the smallest scoped change, and export an access review.
Passwords are entered interactively and are never sent in email or written
to project files. For offboarding, disable the account, review group access,
recover assigned equipment and record the validation result.
