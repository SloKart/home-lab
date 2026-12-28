<#
.SYNOPSIS
    Scoped employee lifecycle helpers for the fictional SK-Demo OU.

.DESCRIPTION
    Windows PowerShell 5.1 / ActiveDirectory module. This file is intended
    for an explicitly authorized lab DC. It never stores or prints passwords.
    Every write supports -WhatIf and is limited to the owned SK-Demo OU.
#>
[CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High')]
param(
    [Parameter(Mandatory=$true)][ValidateSet('Get','New','Transfer','SetManager','Disable','Enable','Unlock','ResetPassword','AccessReview','Inactive','GroupMembership','ExportAccessReview')]
    [string]$Operation,
    [string]$SamAccountName,
    [string]$Department,
    [string]$ManagerSam,
    [string]$CsvPath,
    [string]$OutputPath
)
$ErrorActionPreference='Stop'
$rootName='SK-Demo'
$allowedDepartments=@('Executive','HR','Finance','IT','Engineering','Operations')
Import-Module ActiveDirectory
$domain=Get-ADDomain
if ($env:COMPUTERNAME -ne 'DC01') { throw 'Run this tool on the lab DC01 only.' }
if ($domain.DNSRoot -ne 'ad.slokart.lab' -or $domain.NetBIOSName -ne 'SLOKART') { throw 'Unexpected lab domain.' }
$root=Get-ADOrganizationalUnit -LDAPFilter "(&(objectCategory=organizationalUnit)(ou=$rootName))" -SearchBase $domain.DistinguishedName -Properties Description
if (@($root).Count -ne 1 -or $root.Description -ne 'SK Demo Company') { throw 'SK-Demo ownership marker is missing or ambiguous.' }
function Get-OwnedUser([string]$Sam) {
    if (!$Sam) { throw 'Specify -SamAccountName.' }
    $user=Get-ADUser -Identity $Sam -Properties Department,Manager,Enabled,LastLogonDate,EmployeeID,mail
    if (!$user.DistinguishedName.EndsWith(",$($root.DistinguishedName)")) { throw 'User is outside the owned SK-Demo OU.' }
    return $user
}
function Get-OwnedDepartment([string]$Value) {
    if ($Value -notin $allowedDepartments) { throw "Department must be one of: $($allowedDepartments -join ', ')." }
    return $Value
}
function Assert-ReviewedEmployee([object]$Row) {
    foreach ($field in @('Name','Sam','EmployeeId','Dept','Title','Location','Extension','Email')) {
        if ([string]::IsNullOrWhiteSpace([string]$Row.$field)) { throw "CSV field $field is required for $($Row.Sam)." }
    }
    if ($Row.Sam -notmatch '^sk\.[a-z]{2,15}$') { throw "Invalid lab SAM account: $($Row.Sam)." }
    Get-OwnedDepartment $Row.Dept | Out-Null
    if ($Row.Email -notmatch '^[a-z0-9.]+@ad\.slokart\.lab$') { throw "Invalid fictional email: $($Row.Email)." }
    if ($Row.Extension -notmatch '^2[1-6][0-9]{2}$') { throw "Invalid extension for $($Row.Sam)." }
    if (!(Get-ADOrganizationalUnit -Identity "OU=$($Row.Dept),$($root.DistinguishedName)" -ErrorAction SilentlyContinue)) { throw "Target department OU is missing: $($Row.Dept)." }
    $group=Get-ADGroup "SK-G-$($Row.Dept)" -ErrorAction Stop
    if (!$group.DistinguishedName.EndsWith(",$($root.DistinguishedName)")) { throw "Target role group is outside SK-Demo: $($Row.Dept)." }
}
function Get-ReviewedRows([string]$Path) {
    if (!(Test-Path -LiteralPath $Path -PathType Leaf)) { throw "CSV not found: $Path" }
    $rows=@(Import-Csv -LiteralPath $Path)
    if (!$rows.Count) { throw 'CSV contains no employees.' }
    $sams=@($rows | ForEach-Object Sam)
    $ids=@($rows | ForEach-Object EmployeeId)
    if (@($sams | Sort-Object -Unique).Count -ne $sams.Count) { throw 'CSV contains duplicate SAM accounts.' }
    if (@($ids | Sort-Object -Unique).Count -ne $ids.Count) { throw 'CSV contains duplicate employee IDs.' }
    foreach ($row in $rows) {
        Assert-ReviewedEmployee $row
        $upn="$($row.Sam)@$($domain.DNSRoot)"
        if (@(Get-ADObject -LDAPFilter "(|(sAMAccountName=$($row.Sam))(userPrincipalName=$upn))").Count) { throw "Account or UPN already exists: $($row.Sam)" }
        if ($row.ManagerSam -and $row.ManagerSam -notin $sams) {
            $manager=Get-ADUser -Identity $row.ManagerSam -ErrorAction SilentlyContinue
            if (!$manager -or !$manager.DistinguishedName.EndsWith(",$($root.DistinguishedName)")) { throw "Manager is not an owned lab employee: $($row.ManagerSam)" }
        }
        if ($row.ManagerSam -eq $row.Sam) { throw "Employee cannot manage themself: $($row.Sam)" }
    }
    $managerBySam=@{}
    foreach ($row in $rows) { $managerBySam[$row.Sam]=[string]$row.ManagerSam }
    foreach ($row in $rows) {
        $seen=@{}
        $current=$row.Sam
        while ($managerBySam.ContainsKey($current) -and $managerBySam[$current]) {
            if ($seen.ContainsKey($current)) { throw "CSV contains a manager cycle involving $($row.Sam)." }
            $seen[$current]=$true
            $current=$managerBySam[$current]
        }
    }
    return $rows
}
function Get-AccessRecord([Microsoft.ActiveDirectory.Management.ADUser]$User) {
    $groups=@(Get-ADPrincipalGroupMembership $User | Where-Object Name -like 'SK-G-*' | Select-Object -ExpandProperty Name)
    [pscustomobject]@{ SamAccountName=$User.SamAccountName; Enabled=$User.Enabled; Department=$User.Department; RoleGroups=($groups -join ';'); Manager=$User.Manager; EmployeeID=$User.EmployeeID; Email=$User.mail }
}
function Assert-NoManagerCycle([Microsoft.ActiveDirectory.Management.ADUser]$User, [Microsoft.ActiveDirectory.Management.ADUser]$Manager) {
    $current=$Manager
    while ($current) {
        if ($current.SamAccountName -eq $User.SamAccountName) { throw 'The requested manager would create a reporting cycle.' }
        if (!$current.Manager) { return }
        $current=Get-OwnedUser $current.Manager
    }
}
switch ($Operation) {
    'Get' { if ($SamAccountName) { Get-OwnedUser $SamAccountName } else { Get-ADUser -Filter * -SearchBase $root.DistinguishedName -Properties Department,Enabled,Manager | Sort-Object SamAccountName } }
    'New' {
        if (!$CsvPath) { throw 'Specify -CsvPath for a reviewed employee CSV.' }
        $rows=Get-ReviewedRows $CsvPath
        foreach ($row in $rows) {
            if ($PSCmdlet.ShouldProcess($row.Sam,'Create disabled lab employee')) {
                $new=New-ADUser -Name $row.Name -SamAccountName $row.Sam -UserPrincipalName "$($row.Sam)@$($domain.DNSRoot)" -EmployeeID $row.EmployeeId -Department $row.Dept -Title $row.Title -Office $row.Location -OfficePhone $row.Extension -EmailAddress $row.Email -Company 'SloKart Technologies' -Description 'SK Demo Company' -Path "OU=$($row.Dept),$($root.DistinguishedName)" -Enabled $false -PassThru
                Add-ADGroupMember -Identity "SK-G-$($row.Dept)" -Members $new
            }
        }
        foreach ($row in $rows | Where-Object ManagerSam) {
            if ($PSCmdlet.ShouldProcess($row.Sam,"Set manager to $($row.ManagerSam)")) {
                Set-ADUser -Identity $row.Sam -Manager (Get-OwnedUser $row.ManagerSam)
            }
        }
    }
    'Transfer' {
        $u=Get-OwnedUser $SamAccountName; $dept=Get-OwnedDepartment $Department
        if ($u.Department -eq $dept) { throw "$SamAccountName is already in $dept." }
        $group=Get-ADGroup "SK-G-$($u.Department)"; $new=Get-ADGroup "SK-G-$dept"
        if ($PSCmdlet.ShouldProcess($u.SamAccountName,"Transfer to $dept")) {
            Remove-ADGroupMember -Identity $group -Members $u -Confirm:$false
            Move-ADObject -Identity $u.ObjectGUID -TargetPath "OU=$dept,$($root.DistinguishedName)"
            Set-ADUser -Identity $u.ObjectGUID -Department $dept
            Add-ADGroupMember -Identity $new -Members (Get-ADUser $u.ObjectGUID)
        }
    }
    'SetManager' {
        $u=Get-OwnedUser $SamAccountName; $m=Get-OwnedUser $ManagerSam
        if ($u.SamAccountName -eq $m.SamAccountName) { throw 'An employee cannot manage themself.' }
        Assert-NoManagerCycle $u $m
        if ($PSCmdlet.ShouldProcess($u.SamAccountName,"Set manager to $($m.SamAccountName)")) { Set-ADUser -Identity $u -Manager $m }
    }
    'Disable' { $u=Get-OwnedUser $SamAccountName; if ($PSCmdlet.ShouldProcess($u.SamAccountName,'Disable lab account')) { Disable-ADAccount $u } }
    'Enable' { $u=Get-OwnedUser $SamAccountName; if ($PSCmdlet.ShouldProcess($u.SamAccountName,'Enable lab account')) { Enable-ADAccount $u } }
    'Unlock' { $u=Get-OwnedUser $SamAccountName; if ($PSCmdlet.ShouldProcess($u.SamAccountName,'Unlock lab account')) { Unlock-ADAccount $u } }
    'ResetPassword' { $u=Get-OwnedUser $SamAccountName; if ($PSCmdlet.ShouldProcess($u.SamAccountName,'Reset lab password')) { $secret=Read-Host "New password for $SamAccountName" -AsSecureString; try { Set-ADAccountPassword $u -Reset -NewPassword $secret } finally { $secret.Dispose() } } }
    'AccessReview' { Get-AccessRecord (Get-OwnedUser $SamAccountName) }
    'Inactive' { Get-ADUser -Filter * -SearchBase $root.DistinguishedName -Properties Enabled,LastLogonDate | Where-Object { !$_.Enabled -or !$_.LastLogonDate -or $_.LastLogonDate -lt (Get-Date).AddDays(-90) } | Select-Object SamAccountName,Enabled,LastLogonDate }
    'GroupMembership' { Get-AccessRecord (Get-OwnedUser $SamAccountName) }
    'ExportAccessReview' {
        if (!$OutputPath) { throw 'Specify -OutputPath.' }
        Get-ADUser -Filter * -SearchBase $root.DistinguishedName -Properties Department,Enabled,Manager,EmployeeID,mail | ForEach-Object { Get-AccessRecord $_ } | Export-Csv -LiteralPath $OutputPath -NoTypeInformation -Encoding UTF8
    }
}
