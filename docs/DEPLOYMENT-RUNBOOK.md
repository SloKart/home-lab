# Deployment runbook

This runbook is for the isolated lab only. It does not provision live AD,
change host networking or create virtual machines automatically.

## First 30 minutes after waking up

Run these commands from Fedora before opening a guest console:

```bash
cd /home/slokart/Development/home-lab
python3 -m unittest discover -s checks -v
python3 -m unittest discover -s lab -v
python3 lab/virtlab.py --media /home/slokart/Downloads
(cd artifacts && sha256sum -c SK-Company-v14.iso.sha256)
```

In Virtual Machine Manager:

1. Select the `QEMU/KVM system` connection, not the user session.
2. Confirm `DC01` and `WS01` are the existing guests. Do not create or
   replace either guest for this exercise.
3. Start the isolated lab network only if it already exists and is the
   reviewed `ovs-lab` network. Do not attach a physical interface.
4. Start DC01, wait for the desktop and confirm DNS/AD are healthy. Start
   WS01 only after DC01 is ready.
5. Use the CD menu in virt-manager to attach the generated company ISO to
   DC01. Eject it after the work is complete; do not set it to autostart.

On DC01, open the CD drive and run these files by right-clicking them and
choosing **Run as administrator**:

1. `PREFLIGHT.CMD` — read-only; it must pass.
2. `PREVIEW.CMD` — read-only; review the planned OU, groups and shares.
3. `APPLY.CMD` — type `BUILD`, then enter two unique lab-only passwords at
   the secure prompts. Never put either password in a file or command line.
4. `VERIFY.CMD` — stop if it reports a failure; do not repeat an interrupted
   apply over a partial deployment.
5. `AD-VALIDATION.CMD` — capture read-only AD/DNS/DHCP/GPO results.
6. `CAPTURE-LIVE-EVIDENCE.PS1 -Role DC01` — create a private, small CSV
   handoff; review and sanitize it before publication.

Attach the same ISO to WS01, sign in as `SLOKART\sk.hr` or
`SLOKART\sk.finance`, and run `ACCESS.CMD` normally without elevation. Save
then run `WS-VALIDATION.CMD` and save only sanitized observations. Test the transfer by fully signing out of WS01,
running `TRANSFER.CMD` on DC01 and signing in again. `RETURN.CMD` reverses the
demo transfer. `DISABLE.CMD` is optional and does not terminate an existing
session. Run `CAPTURE-LIVE-EVIDENCE.PS1 -Role WS01` after validation. On FS01,
run the same script with `-Role FS01` after the file-service audit.

## Recovery rules

The company apply is deliberately not transactional. On an error, preserve
the first error and inspect AD Users and Computers, shares, folders, GPOs and
the NETLOGON marker. Use a known-good VM backup for a clean retry. `REMOVE.CMD`
is a separately confirmed, ownership-checked cleanup tool; it is not a
general rollback and must not be used to erase an unrelated partial state.

## After live validation

Record the exact ISO SHA-256, sanitized `PREFLIGHT.CMD` result, `VERIFY.CMD`
result, `gpresult /r /scope user`, direct HR/Finance access checks before and
after transfer, and disabled-account behavior. Do not publish credentials,
raw event logs, MAC addresses, host paths or screenshots containing personal
information. Update [validation status](VALIDATION-STATUS.md) only with
evidence actually observed.
