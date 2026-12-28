# Department access and role changes

Can a user move from HR to Finance, gain access to Finance files and lose access to HR files? This two-VM exercise checks both outcomes. Live Windows results are pending.

The script creates 30 fictional staff accounts in six department OUs under SK-Demo. Only sk.hr and sk.finance start enabled. Six global role groups nest inside six domain-local groups that grant SMB Change and NTFS Modify on department folders. A screen lock policy applies to the demo OU. Hosting shares on the DC is a shortcut for a disposable lab.

## Build on Fedora

From this directory run

```bash
python3 -m venv /tmp/sk-company-venv
/tmp/sk-company-venv/bin/python -m pip install pycdlib==1.23.0
/tmp/sk-company-venv/bin/python build.py
```

The builder reads COMPANY.PS1 and STAFF.CSV, creates SK-Company.iso in the working directory and checks all ten files. ISO timestamps may vary. Keep the generated image out of Git.

## Run in the isolated lab

1. Back up the lab first. The scripts expect DC01 as the only controller for ad.slokart.lab (SLOKART) and a domain-joined WS01.
2. Mount the disc on DC01. Read README.TXT and review the script and roster. Run PREVIEW.CMD as administrator. Stop if SYSVOL, NETLOGON, advertising or name checks fail.
3. Run APPLY.CMD as administrator, confirm with BUILD and enter two distinct lab passwords of at least 14 characters that meet domain policy. Run VERIFY.CMD elevated. Changes are not transactional. If setup stops midway, inspect the failure before doing anything else. Restore the backup for a clean reset.
4. Mount the disc on WS01. Sign in separately as each pilot and run ACCESS.CMD without elevation. Check the policy in gpresult and allow time for the S: mapping.
5. Sign sk.hr out fully. Run TRANSFER.CMD elevated on DC01 and confirm with MOVE. Sign back in on WS01 and repeat the test. Sign out before reversing with RETURN.CMD. DISABLE.CMD optionally disables sk.hr without terminating existing sessions.

| Expected session | HR file | Finance file | S: share |
| --- | --- | --- | --- |
| sk.hr before transfer | Read | Denied | SK-HR |
| sk.finance | Denied | Read | SK-Finance |
| sk.hr after transfer | Denied | Read | SK-Finance |

Record actual results separately. A missing file or network error does not prove access was denied. Keep passwords and raw logs private.
