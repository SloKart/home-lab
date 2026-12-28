"""Build reproducible, read-only administration media for the fictional lab."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pycdlib

ROOT = Path(__file__).parent
MEDIA_VERSION = '14'


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('SK-Company.iso'))
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise SystemExit(f'{output} already exists; choose a new output path')
    output.parent.mkdir(parents=True, exist_ok=True)

    iso = pycdlib.PyCdlib()
    iso.new(interchange_level=3, joliet=3, vol_ident='SKCOMPANY')
    data = {}

    def add(name, text):
        content = text.strip().replace('\n', '\r\n').encode('ascii') + b'\r\n'
        data[name] = content
        # ISO9660 level 3 accepts only A-Z, 0-9 and underscore in this path;
        # Windows uses the Joliet path, which retains the reviewed filename.
        iso_name = name.replace('.', '_').replace('-', '_').upper()
        iso.add_fp(BytesIO(content), len(content), iso_path='/' + iso_name + ';1', joliet_path='/' + name)

    for filename in ('COMPANY.PS1', 'IDENTITY-LIFECYCLE.PS1', 'IDENTITY-CMDLETS.PS1', 'PREFLIGHT.PS1',
                     'AD-VALIDATION.PS1', 'WS-VALIDATION.PS1', 'CAPTURE-LIVE-EVIDENCE.PS1', 'STAFF.CSV'):
        add(filename, (ROOT / filename).read_text(encoding='utf-8'))
    add('IDENTITY-WORKFLOWS.MD', (ROOT / 'IDENTITY-WORKFLOWS.md').read_text(encoding='utf-8'))
    for document in sorted((ROOT / 'DEMO-DOCUMENTS').glob('*.txt')):
        add('DEMO-' + document.name, document.read_text(encoding='utf-8'))
    add('PREFLIGHT.CMD', r'''@echo off
cd /d "%~dp0"
if /I not "%COMPUTERNAME%"=="DC01" (
 echo Use this launcher on DC01 only.
 pause
 exit /b 1
)
powershell.exe -NoProfile -File "%~dp0PREFLIGHT.PS1"
if errorlevel 1 echo STOP. No changes were made; review the blocked check.
pause''')
    add('AD-VALIDATION.CMD', r'''@echo off
cd /d "%~dp0"
if /I not "%COMPUTERNAME%"=="DC01" echo Use this launcher on DC01 only.&pause&exit /b 1
fltmc >nul 2>&1
if errorlevel 1 echo Run this launcher as administrator.&pause&exit /b 1
powershell.exe -NoProfile -File "%~dp0AD-VALIDATION.PS1"
if errorlevel 1 echo STOP. Review the blocked validation check.
pause''')
    add('WS-VALIDATION.CMD', r'''@echo off
cd /d "%~dp0"
if /I not "%COMPUTERNAME%"=="WS01" echo Use this launcher on WS01 only.&pause&exit /b 1
powershell.exe -NoProfile -File "%~dp0WS-VALIDATION.PS1"
if errorlevel 1 echo STOP. Review the blocked validation check.
pause''')
    for mode in ('Preview', 'Apply', 'Verify', 'Transfer', 'Return', 'Disable', 'Remove'):
        add(mode.upper() + '.CMD', r'''@echo off
cd /d "%~dp0"
if /I not "%COMPUTERNAME%"=="DC01" (
 echo Use this launcher on DC01 only.
 pause
 exit /b 1
)
fltmc >nul 2>&1
if errorlevel 1 (
 echo Right-click this file and choose Run as administrator.
 pause
 exit /b 1
)
powershell.exe -NoProfile -File "%~dp0COMPANY.PS1" -Mode MODEHERE
if errorlevel 1 echo STOP. Review the first error. Do not repeat a partial build.
pause'''.replace('MODEHERE', mode))
    add('MENU.CMD', r'''@echo off
setlocal
cd /d "%~dp0"
if /I not "%COMPUTERNAME%"=="DC01" echo Use this launcher on DC01 only.&pause&exit /b 1
fltmc >nul 2>&1
if errorlevel 1 echo Run this launcher as administrator.&pause&exit /b 1
:menu
cls
echo SloKart company lab - choose an operation
echo 1 Preflight  2 Preview  3 Apply  4 Verify  5 Transfer  6 Return  7 Disable  8 Remove  0 Exit
set /p choice=Choice:
if "%choice%"=="0" exit /b 0
set mode=
if "%choice%"=="1" set mode=Preflight
if "%choice%"=="2" set mode=Preview
if "%choice%"=="3" set mode=Apply
if "%choice%"=="4" set mode=Verify
if "%choice%"=="5" set mode=Transfer
if "%choice%"=="6" set mode=Return
if "%choice%"=="7" set mode=Disable
if "%choice%"=="8" set mode=Remove
if not defined mode echo Invalid choice.&pause&goto menu
if /I "%mode%"=="Preflight" powershell.exe -NoProfile -File "%~dp0PREFLIGHT.PS1"
if /I not "%mode%"=="Preflight" powershell.exe -NoProfile -File "%~dp0COMPANY.PS1" -Mode %mode%
pause
goto menu''')
    add('ACCESS.CMD', r'''@echo off
setlocal
if /I not "%COMPUTERNAME%"=="WS01" goto wrong
if /I not "%USERDOMAIN%"=="SLOKART" goto wrong
if /I "%USERNAME%"=="sk.hr" goto run
if /I "%USERNAME%"=="sk.finance" goto run
:wrong
echo Sign in to WS01 as a demo domain user. Run normally, without elevation.
pause
exit /b 1
:run
whoami
echo Compare both results with the table in README.TXT.
powershell.exe -NoProfile -Command "foreach ($dept in 'HR','Finance') { try { Get-Content ('\\DC01\SK-'+$dept+'\Welcome.txt') -ErrorAction Stop; Write-Host $dept READABLE } catch [System.UnauthorizedAccessException] { Write-Host $dept DENIED } catch { Write-Host $dept 'CHECK MANUALLY' $_.Exception.Message } }"
net use S:
gpresult /r /scope user
pause''')
    add('README.TXT', fr'''SLOKART TECHNOLOGIES | Active Directory access lab
Version {MEDIA_VERSION} | Fictional data | Single disposable lab DC only

1. BEFORE
Use an elevated lab administrator session on DC01. Read COMPANY.PS1,
IDENTITY-LIFECYCLE.PS1, IDENTITY-CMDLETS.PS1 and STAFF.CSV. Back up the lab first. This exercise
hosts nine test shares on the DC to keep the two-VM demo small. Use a separate
file server in production. No firewall, schema, DHCP, or default policy
changes. No password files.

2. ON DC01
Run PREFLIGHT.CMD first. It is read-only and confirms the expected computer,
domain, single controller, SYSVOL, NETLOGON and DC health checks. It must pass
before any other launcher is used.
After the build, run AD-VALIDATION.CMD to record read-only AD/DNS/DHCP/GPO
evidence. It does not repair or change the directory.
Right-click PREVIEW.CMD > Run as administrator. Check the domain and
preflight results. If SYSVOL, NETLOGON, advertising or name checks fail,
stop and investigate. If PowerShell policy blocks scripts, do not weaken it.
Right-click APPLY.CMD > Run as administrator. Type BUILD. Enter two different
new lab passwords of at least 14 characters meeting domain complexity rules.
The prompts are for sk.hr and sk.finance. Keep both in your password manager.
All other demo users are disabled. No demo account has administrative rights.
If a change fails, stop and inspect it. Setup is not transactional. Do not
delete an existing OU or rerun the installer over a partial deployment.
Use VERIFY.CMD as administrator to check directory state after the build.
MENU.CMD offers the same operations from one menu.
For named lifecycle commands, open PowerShell and dot-source
IDENTITY-CMDLETS.PS1 from the mounted SKCOMPANY volume. Use the examples in
IDENTITY-WORKFLOWS.MD; passwords are always entered at the secure prompt.

3. ON WS01
Mount this same CD. Sign out fully, then sign in as SLOKART\sk.hr.
Double-click ACCESS.CMD normally, without elevation. Repeat as
SLOKART\sk.finance. Look for these results and the policy in gpresult.
Run WS-VALIDATION.CMD after sign-in to check DNS, DC Locator, secure channel,
Kerberos, SYSVOL/NETLOGON, ports, time and the resulting policy report. It is
read-only.

Account                      HR       Finance     S: target
sk.hr                        read     denied      SK-HR
sk.finance                   denied   read        SK-Finance
sk.hr after transfer         denied   read        SK-Finance

The generated logon script maps S: once to the signed-in user's department if
the drive is free. Windows can delay logon scripts.
Check direct share access first. If S: is late, wait a few minutes.
The policy is SK Demo - user screen lock (15 minutes). A missing file,
network error or missing policy is not proof of access denial. Check DNS,
SYSVOL, user context and the actual error. No tests write or delete data.

4. ROLE CHANGE
Sign sk.hr out of WS01. On DC01, run TRANSFER.CMD elevated and type MOVE.
Sign back in to WS01 as sk.hr and repeat ACCESS.CMD. The account name stays
the same, while group, department, OU, title and resulting access change.
Sign out and run RETURN.CMD elevated on DC01 to reverse the transfer.
DISABLE.CMD is optional. It disables sk.hr after DISABLE confirmation.
It does not end existing sessions or delete files. To re-enable that account
use Active Directory Users and Computers after reviewing its memberships.

5. CONTROLLED REMOVAL
REMOVE.CMD is separate from normal operations. It checks the SK-Demo
ownership marker, exact share paths and the generated NETLOGON marker, then
requires REMOVE-SK-DEMO. It removes only the nine owned shares, folders, GPO
and SK-Demo OU. Use it only after a backup and after confirming the scope.

6. SCOPE
SK-Demo OU with six department OUs, 30 accounts, eight global role groups,
nine domain-local access groups, nine SK- shares under C:\SK-Demo,
SK-Drive.cmd in NETLOGON, and one user GPO linked only to SK-Demo.
A user joins a department global group, which joins a domain-local group with
SMB Change and NTFS Modify on its own folder. All employees also receive the
common and read-only reference groups; Executive and department managers
receive the management-only group. Administrative access is retained.
Record observed results separately. Never publish credentials or raw logs.
''')
    iso.write(str(output))
    iso.close()

    reader = pycdlib.PyCdlib()
    reader.open(str(output))
    for name, content in data.items():
        buffer = BytesIO()
        reader.get_file_from_iso_fp(buffer, joliet_path='/' + name)
        if buffer.getvalue() != content:
            raise SystemExit(f'ISO content mismatch: {name}')
    reader.close()

    digest = sha256(output.read_bytes()).hexdigest()
    output.with_suffix(output.suffix + '.sha256').write_text(f'{digest}  {output.name}\n', encoding='ascii')
    manifest = output.with_suffix('.manifest.txt')
    manifest.write_text('\n'.join(f'{name} {sha256(content).hexdigest()} {len(content)}' for name, content in data.items()) + '\n', encoding='ascii')
    print('Verified', list(data))
    print('ISO', output)
    print('SHA256', digest)


if __name__ == '__main__':
    main()
