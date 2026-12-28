<#
.SYNOPSIS
    Collect a minimal inventory from an authorized Windows lab endpoint.

.DESCRIPTION
    Read-only Windows PowerShell 5.1 script. It gathers the endpoint's own
    computer identity and operating-system fields for an operator-specified
    private CSV. It does not collect users' files, browser data, credentials,
    serials or network neighbor information.
#>
[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidateNotNullOrEmpty()][string]$OutputPath)
$ErrorActionPreference = 'Stop'
$computer = Get-CimInstance Win32_ComputerSystem
$os = Get-CimInstance Win32_OperatingSystem
$record = [pscustomobject]@{
    CollectedUtc = (Get-Date).ToUniversalTime().ToString('o')
    ComputerName = $env:COMPUTERNAME
    Manufacturer = $computer.Manufacturer
    Model = $computer.Model
    Domain = $computer.Domain
    OperatingSystem = $os.Caption
    Version = $os.Version
    LastBootUtc = ([Management.ManagementDateTimeConverter]::ToDateTime($os.LastBootUpTime).ToUniversalTime().ToString('o'))
}
$record | Export-Csv -LiteralPath $OutputPath -NoTypeInformation -Encoding UTF8
Write-Host "Wrote one endpoint record to $OutputPath. Review and keep it private until sanitized."
