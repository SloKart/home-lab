"""Build a credential-free CD for a fresh WS01 on the isolated corp VLAN.
Run as your normal Fedora user. Mount after Windows setup, then run JOIN.CMD.
"""
from pathlib import Path
import subprocess
import tempfile

JOIN = r"""
$ErrorActionPreference = 'Stop'
$cs = Get-CimInstance Win32_ComputerSystem
$os = Get-CimInstance Win32_OperatingSystem
if ($cs.PartOfDomain -or $os.ProductType -ne 1 -or $os.Caption -notmatch 'Windows 11 (Pro|Enterprise)' -or $cs.Model -notmatch 'Q35|Standard PC|KVM|QEMU') { throw 'Use only on a fresh Windows 11 Pro or Enterprise lab VM.' }
$nic = @(Get-NetAdapter | Where-Object Status -eq Up)
if ($nic.Count -ne 1) { throw 'Expected a single connected adapter.' }
$i = $nic[0].ifIndex
$ip = '10.10.20.20'
$dns = '10.10.20.10'
$domain = 'ad.slokart.lab'
if (Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue) { throw 'Unexpected gateway. Confirm corp VLAN 20 only.' }
$existing = @(Get-NetIPAddress -InterfaceIndex $i -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object IPAddress -notlike '169.254.*')
if ($existing.Count -gt 1 -or ($existing.Count -eq 1 -and ($existing[0].IPAddress -ne $ip -or $existing[0].PrefixLength -ne 24))) { throw 'Existing IP differs. No changes made.' }
Write-Host 'Configure this VM as WS01 with 10.10.20.20/24 and DNS 10.10.20.10. Join ad.slokart.lab and restart. Save work first.'
if ((Read-Host 'Type Y to proceed') -ne 'Y') { exit }
if ($existing.Count -eq 0) { New-NetIPAddress -InterfaceIndex $i -IPAddress $ip -PrefixLength 24 | Out-Null }
Set-DnsClientServerAddress -InterfaceIndex $i -ServerAddresses $dns
Start-Sleep 4
if (!(Get-NetIPAddress -IPAddress $ip -AddressState Preferred)) { throw 'Check for duplicate IP.' }
$dc = Resolve-DnsName '_ldap._tcp.dc._msdcs.ad.slokart.lab' -Type SRV -Server $dns -DnsOnly
if (!($dc | Where-Object NameTarget -match '^dc01\.ad\.slokart\.lab\.?$')) { throw 'DC01 not found in DNS.' }
$cred = Get-Credential -Message 'Enter a SLOKART account allowed to join computers'
if (!$cred) { throw 'Cancelled.' }
$params = @{DomainName=$domain;Credential=$cred;PassThru=$true;Force=$true}
if ($env:COMPUTERNAME -ne 'WS01') { $params.NewName = 'WS01' }
$result = Add-Computer @params
if (!$result.HasSucceeded) { throw 'Join failed. See Windows debug NetSetup.log.' }
Write-Host 'Join accepted. Restarting. Run CHECK.CMD after login.'
Restart-Computer
"""

CHECK = r"""
$ErrorActionPreference = 'Stop'
$cs = Get-CimInstance Win32_ComputerSystem
if ($cs.Name -ne 'WS01' -or !$cs.PartOfDomain -or $cs.Domain -ne 'ad.slokart.lab') { throw 'WS01 membership not confirmed.' }
if (!(Test-ComputerSecureChannel)) { throw 'Secure channel failed.' }
Write-Host 'PASS: WS01 membership and secure channel'
whoami
if (Test-Path '\\ad.slokart.lab\SYSVOL\ad.slokart.lab\Policies') { Write-Host 'PASS: SYSVOL Policies readable' } else { Write-Warning 'SYSVOL unavailable to this user. Check with a domain login.' }
"""


def launcher(name, body):
    ps = "; ".join(line.strip() for line in body.splitlines() if line.strip())
    assert '"' not in ps and len(ps) < 7000
    return (
        "@echo off\r\n"
        "cd /d \"%~dp0\"\r\n"
        "fltmc >nul 2>&1\r\n"
        "if errorlevel 1 (\r\n"
        f"  powershell.exe -NoProfile -Command \"Start-Process -FilePath '%~dp0{name}.CMD' -Verb RunAs\"\r\n"
        "  exit /b\r\n"
        ")\r\n"
        f'powershell.exe -NoProfile -Command "try {{ {ps} }} catch {{ Write-Host $_.Exception.Message -ForegroundColor Red; exit 1 }}"\r\n'
        "pause\r\n"
    ).encode("ascii")


def main():
    dest = Path.cwd() / "WS01-tools.iso"
    with tempfile.TemporaryDirectory() as temp:
        for name, body in (("JOIN", JOIN), ("CHECK", CHECK)):
            (Path(temp) / (name + ".CMD")).write_bytes(launcher(name, body))
        with dest.open("xb") as out:
            try:
                subprocess.run(["xorriso", "-as", "mkisofs", "-J", "-V", "WS01TOOLS",
                                "-o", "-", temp], stdout=out, check=True)
            except BaseException:
                dest.unlink()
                raise
    print(dest)


if __name__ == "__main__":
    main()
