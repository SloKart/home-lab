<#
.SYNOPSIS
    Read-only FS01 storage, share and permission report.

.DESCRIPTION
    Windows PowerShell 5.1 / ActiveDirectory / SmbShare. This script does not
    create shares, change ACLs or write inside the audited root. An optional
    OutputPath receives a review export outside the share tree.
#>
[CmdletBinding()]
param(
    [string]$Root='D:\Shares\SK-Demo',
    [string]$OutputPath
)
$ErrorActionPreference='Stop'
if ($env:COMPUTERNAME -ne 'FS01') { throw 'Run this report on FS01 only.' }
Import-Module ActiveDirectory
Import-Module SmbShare
$domain=Get-ADDomain
if ($domain.DNSRoot -ne 'ad.slokart.lab' -or $domain.NetBIOSName -ne 'SLOKART') { throw 'Unexpected lab domain.' }
if (![IO.Path]::GetFullPath($Root).TrimEnd('\').Equals('D:\Shares\SK-Demo',[System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'Root must be exactly D:\Shares\SK-Demo.'
}
if (!(Test-Path -LiteralPath (Join-Path $Root '.sk-company-owned') -PathType Leaf)) {
    throw 'FS01 ownership marker is missing.'
}
$shares=@(
    [pscustomobject]@{Name='SK-Executive';Folder='Executive';Group='SK-L-Executive'}
    [pscustomobject]@{Name='SK-HR';Folder='HR';Group='SK-L-HR'}
    [pscustomobject]@{Name='SK-Finance';Folder='Finance';Group='SK-L-Finance'}
    [pscustomobject]@{Name='SK-IT';Folder='IT';Group='SK-L-IT'}
    [pscustomobject]@{Name='SK-Engineering';Folder='Engineering';Group='SK-L-Engineering'}
    [pscustomobject]@{Name='SK-Operations';Folder='Operations';Group='SK-L-Operations'}
    [pscustomobject]@{Name='SK-Company';Folder='Common';Group='SK-L-Company'}
    [pscustomobject]@{Name='SK-Reference';Folder='Reference';Group='SK-L-Company-Read'}
    [pscustomobject]@{Name='SK-Management';Folder='Management';Group='SK-L-Management'}
)
$drive=Get-PSDrive -Name $Root.Substring(0,1) -ErrorAction Stop
$report=foreach ($item in $shares) {
    $share=Get-SmbShare -Name $item.Name -ErrorAction Stop
    $path=Join-Path $Root $item.Folder
    if ($share.Path -ne $path) { throw "Share path mismatch: $($item.Name)" }
    $group="$($domain.NetBIOSName)\$($item.Group)"
    $shareAcl=@(Get-SmbShareAccess -Name $item.Name | Where-Object AccessControlType -eq 'Allow')
    $ntfsAcl=Get-Acl -LiteralPath $path
    [pscustomobject]@{
        Share=$item.Name
        Path=$path
        Group=$group
        FolderEnumerationMode=$share.FolderEnumerationMode
        SmbGroupPresent=[bool]($shareAcl | Where-Object AccountName -eq $group)
        NtfsGroupPresent=[bool]($ntfsAcl.Access | Where-Object { $_.IdentityReference.Value -eq $group })
        DirectUserAclCount=@($ntfsAcl.Access | Where-Object { $_.IdentityReference.Value -match '\\sk\.' }).Count
        DriveFreeGiB=[math]::Round($drive.Free / 1GB, 2)
        DriveUsedGiB=[math]::Round($drive.Used / 1GB, 2)
    }
}
$report | Format-Table -AutoSize
if ($OutputPath) { $report | Export-Csv -LiteralPath $OutputPath -NoTypeInformation -Encoding UTF8 }
