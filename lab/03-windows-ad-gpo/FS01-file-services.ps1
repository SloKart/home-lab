<#
.SYNOPSIS
    Prepare departmental file shares on a dedicated FS01 member server.

.DESCRIPTION
    Windows PowerShell 5.1 / ActiveDirectory / SmbShare. This is a future
    migration target for the current DC-hosted demonstration. It creates only
    the six department shares whose SK-L-* groups are owned by SK-Demo.
    The default is Preview; Apply requires -Mode Apply and supports -WhatIf.
#>
[CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High')]
param(
    [ValidateSet('Preview','Apply','Verify')][string]$Mode='Preview',
    [string]$Root='D:\Shares\SK-Demo'
)
$ErrorActionPreference='Stop'
$departments=@('Executive','HR','Finance','IT','Engineering','Operations')
$ownerMarker='.sk-company-owned'
if ($env:COMPUTERNAME -ne 'FS01') { throw 'Run this migration target script on FS01 only.' }
Import-Module ActiveDirectory
Import-Module SmbShare
$domain=Get-ADDomain
if ($domain.DNSRoot -ne 'ad.slokart.lab' -or $domain.NetBIOSName -ne 'SLOKART') { throw 'Unexpected lab domain.' }
$rootObject=Get-ADOrganizationalUnit -LDAPFilter '(&(objectCategory=organizationalUnit)(ou=SK-Demo))' -SearchBase $domain.DistinguishedName -Properties Description
if (@($rootObject).Count -ne 1 -or $rootObject.Description -ne 'SK Demo Company') { throw 'SK-Demo ownership marker is missing or ambiguous.' }

function Get-SharePlan {
    foreach ($dept in $departments) {
        [pscustomobject]@{ Name="SK-$dept"; Path=Join-Path $Root $dept; Group="$($domain.NetBIOSName)\SK-L-$dept" }
    }
}
function Get-OwnedGroup([string]$Name) {
    $group=Get-ADGroup $Name -Properties Description -ErrorAction Stop
    if (!$group.DistinguishedName.EndsWith(",$($rootObject.DistinguishedName)")) { throw "Refusing group outside SK-Demo: $Name" }
    return $group
}
function Set-DepartmentAcl($Path,$GroupSid) {
    $acl=New-Object System.Security.AccessControl.DirectorySecurity
    $acl.SetAccessRuleProtection($true,$false)
    foreach ($sid in @('S-1-5-18','S-1-5-32-544')) {
        $identity=[System.Security.Principal.SecurityIdentifier]::new($sid)
        $acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($identity,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
    }
    $group=[System.Security.Principal.SecurityIdentifier]::new($GroupSid)
    $acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($group,'Modify','ContainerInherit,ObjectInherit','None','Allow'))
    Set-Acl -LiteralPath $Path -AclObject $acl
}
if ([IO.Path]::GetFullPath($Root) -notlike 'D:\Shares\SK-Demo*') { throw 'Root must remain below D:\Shares\SK-Demo.' }
$plan=@(Get-SharePlan)
foreach ($item in $plan) { Get-OwnedGroup ($item.Group.Split('\')[-1]) | Out-Null }
if ($Mode -eq 'Preview') { $plan | Format-Table -AutoSize; Write-Host 'Preview passed. No changes made.'; return }
if ($Mode -eq 'Apply' -and (Test-Path -LiteralPath $Root)) { throw 'Refusing to reuse an existing root. Inspect it and choose a clean migration target.' }
if ($Mode -eq 'Verify') {
    foreach ($item in $plan) {
        $share=Get-SmbShare -Name $item.Name -ErrorAction Stop
        if ($share.Path -ne $item.Path) { throw "Share path mismatch: $($item.Name)" }
        $acl=Get-Acl -LiteralPath $item.Path
        if (!($acl.Access.IdentityReference.Value -contains $item.Group)) { throw "Missing NTFS group: $($item.Group)" }
    }
    Write-Host 'FS01 departmental share verification passed.'
    return
}
if ($PSCmdlet.ShouldProcess($Root,'Create owned FS01 departmental shares')) {
    New-Item -ItemType Directory -Path $Root -Force:$false | Out-Null
    Set-Content -LiteralPath (Join-Path $Root $ownerMarker) -Value 'SK-COMPANY-OWNED FS01' -Encoding ASCII -NoNewline
    foreach ($item in $plan) {
        $group=Get-OwnedGroup ($item.Group.Split('\')[-1])
        New-Item -ItemType Directory -Path $item.Path -Force:$false | Out-Null
        Set-DepartmentAcl $item.Path $group.SID.Value
        New-SmbShare -Name $item.Name -Path $item.Path -FullAccess 'BUILTIN\Administrators' -ChangeAccess $item.Group -FolderEnumerationMode AccessBased | Out-Null
    }
    Write-Host 'FS01 shares created. Run -Mode Verify from a separate administrator session.'
}
