<#
.SYNOPSIS
    Read-only validation of the isolated SloKart AD/DNS/DC state.

.DESCRIPTION
    Windows PowerShell 5.1 compatible. Run on DC01 after deployment. The
    script reports evidence for domain identity, DC Locator/DNS, SYSVOL,
    NETLOGON, DHCP, Group Policy and the owned company OU. It makes no
    directory, policy, network or account changes.
#>
[CmdletBinding()]
param(
    [string]$ExpectedDnsRoot = 'ad.slokart.lab',
    [string]$ExpectedNetBIOS = 'SLOKART'
)
$ErrorActionPreference = 'Stop'
$script:Failed = $false

function Add-Check([string]$Name, [bool]$Passed, [string]$Detail) {
    [pscustomobject]@{ Check = $Name; Result = if ($Passed) { 'PASS' } else { 'BLOCK' }; Detail = $Detail }
    if (!$Passed) { $script:Failed = $true }
}
function Invoke-ReadOnlyCheck([string]$Name, [scriptblock]$Action) {
    try {
        $value = & $Action
        Add-Check $Name $true (($value | Out-String).Trim() -replace '\s+', ' ')
    } catch {
        Add-Check $Name $false $_.Exception.Message
    }
}

if ($env:COMPUTERNAME -ne 'DC01') { throw 'Run this validation on DC01 only.' }
Import-Module ActiveDirectory -ErrorAction Stop
Import-Module GroupPolicy -ErrorAction Stop
$domain = Get-ADDomain -ErrorAction Stop
$controllers = @(Get-ADDomainController -Filter * -ErrorAction Stop)
Add-Check 'Domain DNS root' ($domain.DNSRoot -eq $ExpectedDnsRoot) $domain.DNSRoot
Add-Check 'Domain NetBIOS name' ($domain.NetBIOSName -eq $ExpectedNetBIOS) $domain.NetBIOSName
Add-Check 'Single controller lab assumption' ($controllers.Count -eq 1) (($controllers | Select-Object -ExpandProperty HostName) -join ', ')
Invoke-ReadOnlyCheck 'Current domain controller identity' { Get-ADDomainController -Identity $env:COMPUTERNAME | Select-Object HostName,Site,IsGlobalCatalog }

$netlogon = Get-SmbShare -Name NETLOGON -ErrorAction SilentlyContinue
$sysvol = Get-SmbShare -Name SYSVOL -ErrorAction SilentlyContinue
Add-Check 'NETLOGON share and path' ($null -ne $netlogon -and (Test-Path -LiteralPath $netlogon.Path)) $(if ($netlogon) { $netlogon.Path } else { 'missing' })
Add-Check 'SYSVOL share and path' ($null -ne $sysvol -and (Test-Path -LiteralPath $sysvol.Path)) $(if ($sysvol) { $sysvol.Path } else { 'missing' })
if ($sysvol) {
    $policies = Join-Path $sysvol.Path "$ExpectedDnsRoot\Policies"
    Add-Check 'SYSVOL Policies path' (Test-Path -LiteralPath $policies) $policies
}

$dcdiag = @(& dcdiag.exe /test:Advertising /test:SysVolCheck /test:NetLogons /q 2>&1)
Add-Check 'dcdiag advertising/SYSVOL/NETLOGON' ($LASTEXITCODE -eq 0 -and $dcdiag.Count -eq 0) (($dcdiag -join ' ') -replace '\s+', ' ').Trim()
Invoke-ReadOnlyCheck 'AD DNS SRV discovery' { Resolve-DnsName -Type SRV "_ldap._tcp.dc._msdcs.$ExpectedDnsRoot" -ErrorAction Stop | Select-Object Name,NameTarget,Port }
Invoke-ReadOnlyCheck 'DHCP scopes' { Get-DhcpServerv4Scope -ErrorAction Stop | Select-Object ScopeId,Name,State,StartRange,EndRange }

$company = Get-ADOrganizationalUnit -LDAPFilter '(&(objectCategory=organizationalUnit)(ou=SK-Demo))' -SearchBase $domain.DistinguishedName -Properties Description
Add-Check 'Owned company OU' (@($company).Count -eq 1 -and $company.Description -eq 'SK Demo Company') $(if ($company) { $company.DistinguishedName } else { 'missing' })
Invoke-ReadOnlyCheck 'Scoped company GPO link' { Get-GPInheritance -Target $company.DistinguishedName | Select-Object -ExpandProperty GpoLinks | Where-Object DisplayName -eq 'SK Demo - user screen lock' | Select-Object DisplayName,Enabled,Enforced }

if ($script:Failed) { throw 'One or more AD validation checks blocked acceptance. No changes were made.' }
Write-Host 'AD validation passed. No changes were made.'
