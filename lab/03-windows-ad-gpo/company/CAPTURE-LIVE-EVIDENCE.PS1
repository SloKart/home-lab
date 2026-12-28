<#
.SYNOPSIS
    Capture a small evidence report without changing Windows.

.DESCRIPTION
    Windows PowerShell 5.1 compatible. Run only in the isolated lab after the
    operator has reviewed the live-evidence checklist. The CSV is a private
    collection artifact until it has been reviewed and sanitized. This script
    does not collect passwords, MAC addresses, raw event logs or private keys,
    and it does not repair or reconfigure the host.
#>
[CmdletBinding()]
param(
    [ValidateSet('DC01', 'WS01', 'FS01')]
    [string]$Role = 'WS01',
    [string]$OutputDirectory = (Join-Path $PSScriptRoot 'Evidence')
)
$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ne $Role) {
    throw "Run this capture on $Role; current host is $env:COMPUTERNAME."
}

New-Item -ItemType Directory -Path $OutputDirectory -Force | Out-Null
$records = New-Object System.Collections.Generic.List[object]

function Add-Evidence([string]$Check, [string]$Result, [string]$Detail) {
    $clean = (($Detail | Out-String).Trim() -replace '\s+', ' ')
    [void]$records.Add([pscustomobject]@{
        EvidenceUtc = (Get-Date).ToUniversalTime().ToString('o')
        Host = $env:COMPUTERNAME
        Role = $Role
        Check = $Check
        Result = $Result
        Detail = $clean
    })
}

function Invoke-ReadOnlyEvidence([string]$Check, [scriptblock]$Action) {
    try {
        Add-Evidence $Check 'PASS' (& $Action)
    } catch {
        Add-Evidence $Check 'BLOCK' $_.Exception.Message
    }
}

Invoke-ReadOnlyEvidence 'Computer and domain identity' {
    $computer = Get-CimInstance Win32_ComputerSystem
    "Computer=$($computer.Name); Domain=$($computer.Domain); DomainJoined=$($computer.PartOfDomain)"
}
Invoke-ReadOnlyEvidence 'UTC collection clock' { (Get-Date).ToUniversalTime().ToString('o') }

if ($Role -eq 'DC01') {
    Import-Module ActiveDirectory -ErrorAction Stop
    Invoke-ReadOnlyEvidence 'AD domain identity' {
        $domain = Get-ADDomain
        "DNSRoot=$($domain.DNSRoot); NetBIOS=$($domain.NetBIOSName)"
    }
    Invoke-ReadOnlyEvidence 'SYSVOL and NETLOGON reachability' {
        $sysvol = Test-Path -LiteralPath '\\DC01\SYSVOL\ad.slokart.lab'
        $netlogon = Test-Path -LiteralPath '\\DC01\NETLOGON'
        "SYSVOL=$sysvol; NETLOGON=$netlogon"
    }
    Invoke-ReadOnlyEvidence 'DC diagnostics' {
        $result = @(& dcdiag.exe /test:Advertising /test:SysVolCheck /test:NetLogons /q 2>&1)
        if ($LASTEXITCODE -ne 0 -or $result.Count -gt 0) { throw (($result -join ' ') -replace '\s+', ' ') }
        'dcdiag selected tests passed'
    }
} elseif ($Role -eq 'WS01') {
    Invoke-ReadOnlyEvidence 'Computer secure channel' { "SecureChannel=$(Test-ComputerSecureChannel)" }
    Invoke-ReadOnlyEvidence 'AD DNS discovery' {
        $srv = Resolve-DnsName -Type SRV '_ldap._tcp.dc._msdcs.ad.slokart.lab' -ErrorAction Stop | Select-Object -First 1
        "NameTarget=$($srv.NameTarget.TrimEnd('.')); Port=$($srv.Port)"
    }
    Invoke-ReadOnlyEvidence 'Policy result summary' {
        $result = @(& gpresult.exe /r /scope computer 2>&1)
        if ($LASTEXITCODE -ne 0) { throw ($result -join ' ') }
        (($result | Select-String 'Applied Group Policy Objects|The computer is a part of the following security groups' | ForEach-Object Line) -join ' | ')
    }
} else {
    Invoke-ReadOnlyEvidence 'File-service shares' {
        $shares = @(Get-SmbShare | Where-Object Name -notin @('ADMIN$', 'C$', 'IPC$') | Select-Object -ExpandProperty Name)
        "Shares=$($shares -join ',')"
    }
    Invoke-ReadOnlyEvidence 'File-service free space' {
        $volume = Get-Volume -FileSystemLabel 'SKCOMPANY' -ErrorAction Stop
        "Drive=$($volume.DriveLetter); Size=$($volume.Size); Free=$($volume.SizeRemaining)"
    }
}

$stamp = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
$output = Join-Path $OutputDirectory "$Role-live-evidence-$stamp.csv"
$records | Export-Csv -LiteralPath $output -NoTypeInformation -Encoding UTF8
Write-Host "Wrote private evidence report: $output"
Write-Host 'Review and sanitize the report before publication. No system state was changed.'
