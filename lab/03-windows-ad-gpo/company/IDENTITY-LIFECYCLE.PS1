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
        foreach ($row in (Import-Csv -LiteralPath $CsvPath)) {
            Get-OwnedDepartment $row.Dept | Out-Null
            if (Get-ADUser -Filter "SamAccountName -eq '$($row.Sam)'" -ErrorAction SilentlyContinue) { throw "Account already exists: $($row.Sam)" }
            if ($PSCmdlet.ShouldProcess($row.Sam,'Create disabled lab employee')) {
                $new=New-ADUser -Name $row.Name -SamAccountName $row.Sam -UserPrincipalName "$($row.Sam)@$($domain.DNSRoot)" -EmployeeID $row.EmployeeId -Department $row.Dept -Title $row.Title -Office $row.Location -OfficePhone $row.Extension -EmailAddress $row.Email -Company 'SloKart Technologies' -Description 'SK Demo Company' -Path "OU=$($row.Dept),$($root.DistinguishedName)" -Enabled $false -PassThru
                Add-ADGroupMember -Identity "SK-G-$($row.Dept)" -Members $new
                if ($row.ManagerSam) { Set-ADUser -Identity $new -Manager (Get-OwnedUser $row.ManagerSam) }
            }
        }
    }
    'Transfer' {
        $u=Get-OwnedUser $SamAccountName; $dept=Get-OwnedDepartment $Department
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
    'ResetPassword' { $u=Get-OwnedUser $SamAccountName; $secret=Read-Host "New password for $SamAccountName" -AsSecureString; try { if ($PSCmdlet.ShouldProcess($u.SamAccountName,'Reset lab password')) { Set-ADAccountPassword $u -Reset -NewPassword $secret } } finally { $secret.Dispose() } }
    'AccessReview' { Get-AccessRecord (Get-OwnedUser $SamAccountName) }
    'Inactive' { Get-ADUser -Filter * -SearchBase $root.DistinguishedName -Properties Enabled,LastLogonDate | Where-Object { !$_.Enabled -or !$_.LastLogonDate -or $_.LastLogonDate -lt (Get-Date).AddDays(-90) } | Select-Object SamAccountName,Enabled,LastLogonDate }
    'GroupMembership' { Get-AccessRecord (Get-OwnedUser $SamAccountName) }
    'ExportAccessReview' {
        if (!$OutputPath) { throw 'Specify -OutputPath.' }
        Get-ADUser -Filter * -SearchBase $root.DistinguishedName -Properties Department,Enabled,Manager,EmployeeID,mail | ForEach-Object { Get-AccessRecord $_ } | Export-Csv -LiteralPath $OutputPath -NoTypeInformation -Encoding UTF8
    }
}
