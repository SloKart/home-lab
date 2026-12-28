<#
.SYNOPSIS
    Read-only validation of the isolated WS01 domain and policy path.

.DESCRIPTION
    Windows PowerShell 5.1 compatible. Run on WS01 in a normal or approved
    administrator session. It checks DNS, DC Locator, secure channel, time,
    SYSVOL/NETLOGON and Group Policy. It never repairs or reconfigures WS01.
#>
[CmdletBinding()]
param([string]$ExpectedDnsRoot = 'ad.slokart.lab', [string]$ExpectedDc = 'DC01')
$ErrorActionPreference = 'Stop'
$script:Failed = $false
function Add-Check([string]$Name, [bool]$Passed, [string]$Detail) {
    [pscustomobject]@{ Check = $Name; Result = if ($Passed) { 'PASS' } else { 'BLOCK' }; Detail = $Detail }
    if (!$Passed) { $script:Failed = $true }
}
if ($env:COMPUTERNAME -ne 'WS01') { throw 'Run this validation on WS01 only.' }
$dns = @(Get-DnsClientServerAddress -AddressFamily IPv4 | ForEach-Object ServerAddresses)
Add-Check 'DC DNS resolver' ($dns -contains '10.10.20.10') ($dns -join ', ')
try {
    $srv = Resolve-DnsName -Type SRV "_ldap._tcp.dc._msdcs.$ExpectedDnsRoot" -ErrorAction Stop
    Add-Check 'AD DNS SRV record' $true (($srv | Select-Object -First 1 -ExpandProperty NameTarget).TrimEnd('.'))
} catch { Add-Check 'AD DNS SRV record' $false $_.Exception.Message }
try {
    $locator = & nltest.exe "/dsgetdc:$ExpectedDnsRoot" 2>&1
    Add-Check 'DC Locator' ($LASTEXITCODE -eq 0 -and (($locator -join ' ') -match $ExpectedDc)) (($locator -join ' ') -replace '\s+', ' ')
} catch { Add-Check 'DC Locator' $false $_.Exception.Message }
try { Add-Check 'Computer secure channel' (Test-ComputerSecureChannel -Verbose) 'Test-ComputerSecureChannel' } catch { Add-Check 'Computer secure channel' $false $_.Exception.Message }
try { Add-Check 'SYSVOL reachable' (Test-Path -LiteralPath "\\$ExpectedDc\SYSVOL\$ExpectedDnsRoot") "\\$ExpectedDc\SYSVOL\$ExpectedDnsRoot" } catch { Add-Check 'SYSVOL reachable' $false $_.Exception.Message }
try { Add-Check 'NETLOGON reachable' (Test-Path -LiteralPath "\\$ExpectedDc\NETLOGON") "\\$ExpectedDc\NETLOGON" } catch { Add-Check 'NETLOGON reachable' $false $_.Exception.Message }
try { Add-Check 'Kerberos ticket query' ((& klist.exe 2>&1; $LASTEXITCODE) -eq 0) 'klist.exe' } catch { Add-Check 'Kerberos ticket query' $false $_.Exception.Message }
try { Add-Check 'Domain DNS port' (Test-NetConnection -ComputerName $ExpectedDc -Port 53 -InformationLevel Quiet) "$ExpectedDc`:53" } catch { Add-Check 'Domain DNS port' $false $_.Exception.Message }
try { Add-Check 'Kerberos port' (Test-NetConnection -ComputerName $ExpectedDc -Port 88 -InformationLevel Quiet) "$ExpectedDc`:88" } catch { Add-Check 'Kerberos port' $false $_.Exception.Message }
try { Add-Check 'LDAP port' (Test-NetConnection -ComputerName $ExpectedDc -Port 389 -InformationLevel Quiet) "$ExpectedDc`:389" } catch { Add-Check 'LDAP port' $false $_.Exception.Message }
try { Add-Check 'SMB port' (Test-NetConnection -ComputerName $ExpectedDc -Port 445 -InformationLevel Quiet) "$ExpectedDc`:445" } catch { Add-Check 'SMB port' $false $_.Exception.Message }
try { Add-Check 'Time service status' ((& w32tm.exe /query /status 2>&1; $LASTEXITCODE) -eq 0) 'w32tm.exe /query /status' } catch { Add-Check 'Time service status' $false $_.Exception.Message }
Write-Host 'Policy report follows; inspect the user and computer sections for expected scoped GPOs.'
gpresult.exe /r /scope computer
gpresult.exe /r /scope user
if ($script:Failed) { throw 'One or more WS01 validation checks blocked acceptance. No changes were made.' }
Write-Host 'WS01 validation passed. No changes were made.'
