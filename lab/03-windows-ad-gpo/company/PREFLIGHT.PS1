<#
.SYNOPSIS
    Read-only preflight for the fictional SloKart company deployment.

.DESCRIPTION
    Windows PowerShell 5.1 compatible. This script only reads local AD,
    SYSVOL, NETLOGON and Group Policy state. It must be run on DC01 in the
    isolated lab and fails closed when the expected lab identity is absent.
#>
[CmdletBinding()]
param(
    [string]$ExpectedDnsRoot = 'ad.slokart.lab',
    [string]$ExpectedNetBIOS = 'SLOKART',
    [string]$ExpectedComputer = 'DC01'
)
$ErrorActionPreference = 'Stop'

function Assert-Preflight([string]$Name, [bool]$Passed, [string]$Detail) {
    [pscustomobject]@{ Check = $Name; Result = if ($Passed) { 'PASS' } else { 'BLOCK' }; Detail = $Detail }
    if (!$Passed) { $script:PreflightFailed = $true }
}

$PreflightFailed = $false
if ($env:COMPUTERNAME -ne $ExpectedComputer) {
    throw "Run this read-only check on $ExpectedComputer; current host is $env:COMPUTERNAME."
}
Import-Module ActiveDirectory -ErrorAction Stop
Import-Module GroupPolicy -ErrorAction Stop

$domain = Get-ADDomain -ErrorAction Stop
Assert-Preflight 'Domain DNS root' ($domain.DNSRoot -eq $ExpectedDnsRoot) "$($domain.DNSRoot)"
Assert-Preflight 'Domain NetBIOS name' ($domain.NetBIOSName -eq $ExpectedNetBIOS) "$($domain.NetBIOSName)"

$controllers = @(Get-ADDomainController -Filter * -ErrorAction Stop)
Assert-Preflight 'Single lab domain controller' ($controllers.Count -eq 1) (($controllers | Select-Object -ExpandProperty HostName) -join ', ')
$controller = Get-ADDomainController -Identity $env:COMPUTERNAME -ErrorAction Stop
Assert-Preflight 'Current host is a domain controller' ($controller.IsGlobalCatalog -or $controller.Server) "$($controller.HostName)"

$netlogon = Get-SmbShare -Name NETLOGON -ErrorAction SilentlyContinue
$sysvol = Get-SmbShare -Name SYSVOL -ErrorAction SilentlyContinue
Assert-Preflight 'NETLOGON share' ($null -ne $netlogon -and (Test-Path -LiteralPath $netlogon.Path)) $(if ($netlogon) { $netlogon.Path } else { 'missing' })
Assert-Preflight 'SYSVOL share' ($null -ne $sysvol -and (Test-Path -LiteralPath $sysvol.Path)) $(if ($sysvol) { $sysvol.Path } else { 'missing' })
if ($sysvol) {
    $policyPath = Join-Path $sysvol.Path "$($domain.DNSRoot)\Policies"
    Assert-Preflight 'SYSVOL Policies path' (Test-Path -LiteralPath $policyPath) $policyPath
}

$dcdiag = @(& dcdiag.exe /test:Advertising /test:SysVolCheck /test:NetLogons /q 2>&1)
Assert-Preflight 'DC advertising, SYSVOL and NETLOGON' ($LASTEXITCODE -eq 0 -and $dcdiag.Count -eq 0) (($dcdiag -join ' ') -replace '\s+', ' ').Trim()

Write-Host "Preflight target: $ExpectedComputer / $ExpectedDnsRoot ($ExpectedNetBIOS)"
if ($PreflightFailed) {
    throw 'Preflight blocked deployment. No changes were made.'
}
Write-Host 'Preflight passed. No changes were made.'
