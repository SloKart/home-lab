from pathlib import Path
from io import BytesIO
import pycdlib
iso=pycdlib.PyCdlib()
iso.new(interchange_level=3,joliet=3,vol_ident='SKCOMPANY')
data={}
def add(name,txt):
    content=txt.strip().replace('\n','\r\n').encode('ascii')+b'\r\n'
    data[name]=content
    iso.add_fp(BytesIO(content),len(content),iso_path='/'+name+';1',joliet_path='/'+name)
for f in ('COMPANY.PS1','STAFF.CSV'): add(f,(Path(__file__).parent / f).read_text())
for mode in ('Preview','Apply','Verify','Transfer','Return','Disable'):
    add(mode.upper()+'.CMD',r'''@echo off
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
pause'''.replace('MODEHERE',mode))
add('ACCESS.CMD',r'''@echo off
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
add('README.TXT',r'''SLOKART TECHNOLOGIES | Active Directory access lab
Version 1 | Fictional data | Single disposable lab DC only

1. BEFORE
Use an elevated lab administrator session on DC01. Read COMPANY.PS1 and
STAFF.CSV. Back up the lab first. This exercise hosts six test shares on
the DC to keep the two-VM demo small. Use a separate file server in production.
No firewall, schema, DHCP, or default policy changes. No password files.

2. ON DC01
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

3. ON WS01
Mount this same CD. Sign out fully, then sign in as SLOKART\sk.hr.
Double-click ACCESS.CMD normally, without elevation. Repeat as
SLOKART\sk.finance. Look for these results and the policy in gpresult.

Account                      HR       Finance     S: target
sk.hr                        read     denied      SK-HR
sk.finance                   denied   read        SK-Finance
sk.hr after transfer         denied   read        SK-Finance

The logon script maps S: if free. Windows can delay logon scripts.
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

5. SCOPE
SK-Demo OU with six department OUs, 30 accounts, six global role groups,
six domain-local access groups, six SK- shares under C:\SK-Demo,
SK-Drive.cmd in NETLOGON, and one user GPO linked only to SK-Demo.
A user joins a global group, which joins a domain-local group with SMB
Change and NTFS Modify on its own folder. Administrative access is retained.
No automatic cleanup. Restore a known-good lab backup for a full reset.
Record the observed results separately. Never publish credentials or raw logs.
''')
path='SK-Company.iso'
if Path(path).exists(): raise SystemExit('SK-Company.iso already exists')
iso.write(path);iso.close()
iso=pycdlib.PyCdlib();iso.open(path)
for name,b in data.items():
    buf=BytesIO();iso.get_file_from_iso_fp(buf,joliet_path='/'+name);assert buf.getvalue()==b
print('Verified',list(data))
iso.close()
