# Windows PowerShell 5.1. For a disposable lab DC only.
[CmdletBinding()]
param([ValidateSet('Preview','Apply','Verify','Transfer','Return','Disable','Remove')][string]$Mode='Preview')
$ErrorActionPreference='Stop'
$staff=@(Import-Csv (Join-Path $PSScriptRoot 'STAFF.CSV'))
$departments=@('Executive','HR','Finance','IT','Engineering','Operations')
$pilots=@('sk.hr','sk.finance')
$policy='SK Demo - user screen lock'
$label='SK Demo Company'
$folder='C:\SK-Demo'
$script='SK-Drive.cmd'
$rootName='SK-Demo'
$sharedResources=@(
    [pscustomobject]@{Share='SK-Company'; Folder='Common'; Group='SK-L-Company'; ShareRight='Change'; FileRight='Modify'}
    [pscustomobject]@{Share='SK-Reference'; Folder='Reference'; Group='SK-L-Company-Read'; ShareRight='Read'; FileRight='ReadAndExecute'}
    [pscustomobject]@{Share='SK-Management'; Folder='Management'; Group='SK-L-Management'; ShareRight='Change'; FileRight='Modify'}
)
$sharedDocuments=@{
    Common=@('Company-Reference.txt','Employee-Handbook.txt')
    Reference=@('Employee-Handbook.txt','IT-Acceptable-Use.txt')
    Management=@('Company-Reference.txt','Department-Readme.txt')
}
$documentMap=@{
    Executive=@('Company-Reference.txt','Employee-Handbook.txt')
    HR=@('Company-Reference.txt','Employee-Handbook.txt')
    Finance=@('Company-Reference.txt','Department-Readme.txt')
    IT=@('Company-Reference.txt','IT-Acceptable-Use.txt','Department-Readme.txt')
    Engineering=@('Company-Reference.txt','Department-Readme.txt')
    Operations=@('Company-Reference.txt','Department-Readme.txt')
}
function Confirm-Action($word) {
    if ((Read-Host "Type $word to continue") -cne $word) { throw 'Canceled.' }
}
function Assert-Plan {
    if ($staff.Count -ne 30 -or @($staff.Sam | Sort-Object -Unique).Count -ne 30) { throw 'Check roster.' }
    if (@($staff.EmployeeId | Sort-Object -Unique).Count -ne 30 -or $staff.EmployeeId -contains '') { throw 'Check employee IDs.' }
    foreach ($u in $staff) {
        if ($u.Sam -notmatch '^sk\.[a-z]{2,15}$' -or $u.Dept -notin $departments -or
            $u.Email -notmatch '^[a-z0-9.]+@ad\.slokart\.lab$' -or
            $u.Extension -notmatch '^2[1-6][0-9]{2}$' -or $u.AccessRole -eq '') { throw 'Unexpected roster entry.' }
    }
    foreach ($d in $departments) {
        if ($d -notin $staff.Dept) { throw "Empty department $d" }
    }
    if (($staff | Where-Object Sam -eq 'sk.hr').Dept -ne 'HR' -or ($staff | Where-Object Sam -eq 'sk.finance').Dept -ne 'Finance') { throw 'Missing pilots.' }
    foreach ($u in $staff | Where-Object ManagerSam) {
        if ($u.ManagerSam -notin $staff.Sam -or $u.ManagerSam -eq $u.Sam) { throw "Invalid manager for $($u.Sam)." }
    }
}
function Get-DemoDocument([string]$document) {
    $source=Join-Path (Join-Path $PSScriptRoot 'DEMO-DOCUMENTS') $document
    if (!(Test-Path -LiteralPath $source)) { $source=Join-Path $PSScriptRoot ('DEMO-'+$document) }
    if (!(Test-Path -LiteralPath $source)) { throw "Missing reviewed demo document: $document" }
    return $source
}
function New-LabFolder($path,$sid,$memberLevel='Modify') {
    $item=New-Item -ItemType Directory -Path $path -ErrorAction Stop
    $acl=New-Object System.Security.AccessControl.DirectorySecurity
    $acl.SetAccessRuleProtection($true,$false)
    foreach ($id in @('S-1-5-18','S-1-5-32-544',$sid)) {
        if (!$id) { continue }
        $level=if ($id -eq $sid) { $memberLevel } else { 'FullControl' }
        $identity=[System.Security.Principal.SecurityIdentifier]::new($id)
        $rule=[System.Security.AccessControl.FileSystemAccessRule]::new($identity,$level,'ContainerInherit,ObjectInherit','None','Allow')
        $acl.AddAccessRule($rule)
    }
    Set-Acl -LiteralPath $item.FullName -AclObject $acl
}
function Get-Pilot {
    $user=Get-ADUser 'sk.hr' -Properties Department,Description,MemberOf
    if ($user.Description -ne $label -or !$user.DistinguishedName.EndsWith(",$root") -or $user.Department -notin @('HR','Finance')) { throw 'Unexpected pilot. Stop.' }
    return $user
}
function Check-Company {
    $users=@(Get-ADUser -Filter * -SearchBase $root -Properties Department,MemberOf,ScriptPath)
    if ($users.Count -ne 30) { throw "Found $($users.Count) users. Inspect the partial build." }
    foreach ($d in $departments) {
        $g=Get-ADGroup "SK-G-$d"
        $l=Get-ADGroup "SK-L-$d"
        $nested=@(Get-ADGroupMember -Identity $l -ErrorAction Stop)
        if ($nested.Count -ne 1 -or $nested[0].DistinguishedName -ne $g.DistinguishedName) { throw "Check nesting for $d" }
        $share=Get-SmbShare -Name "SK-$d"
        if ($share.Path -ne "$folder\$d") { throw "Check share $d" }
        foreach ($document in $documentMap[$d]) {
            if (!(Test-Path -LiteralPath (Join-Path "$folder\$d" $document))) { throw "Missing demo document for $d`: $document" }
        }
        $shareAcl=@(Get-SmbShareAccess -Name "SK-$d" | Where-Object { $_.AccessControlType -eq 'Allow' })
        $resource="$($domain.NetBIOSName)\SK-L-$d"
        if (!($shareAcl | Where-Object { $_.AccountName -eq $resource -and $_.AccessRight -eq 'Change' })) { throw "Check SMB permission for $d" }
        $folderAcl=Get-Acl -LiteralPath "$folder\$d"
        if (!($folderAcl.Access | Where-Object { $_.IdentityReference.Value -eq $resource -and $_.FileSystemRights.ToString() -match 'Modify' })) { throw "Check NTFS permission for $d" }
        foreach ($u in $users) {
            if (($u.Department -eq $d) -ne ($g.DistinguishedName -in $u.MemberOf)) { throw "Check group for $($u.SamAccountName)" }
        }
    }
    foreach ($resource in $sharedResources) {
        $group=Get-ADGroup $resource.Group -Properties Members
        if (!$group.DistinguishedName.EndsWith(",$root")) { throw "Check shared resource group scope: $($resource.Group)" }
        $expectedNested=if ($resource.Group -eq 'SK-L-Management') { 'SK-G-Management' } else { 'SK-G-All-Employees' }
        $nested=@(Get-ADGroupMember -Identity $group -ErrorAction Stop)
        if ($nested.Count -ne 1 -or $nested[0].Name -ne $expectedNested) { throw "Check shared group nesting: $($resource.Group)" }
        $share=Get-SmbShare -Name $resource.Share
        if ($share.Path -ne "$folder\$($resource.Folder)") { throw "Check shared share $($resource.Share)" }
        $shareAcl=@(Get-SmbShareAccess -Name $resource.Share | Where-Object { $_.AccessControlType -eq 'Allow' })
        $resourceAccount="$($domain.NetBIOSName)\$($resource.Group)"
        if ($resource.ShareRight -eq 'Read') {
            if (!($shareAcl | Where-Object { $_.AccountName -eq $resourceAccount -and $_.AccessRight -eq 'Read' })) { throw "Check read SMB permission for $($resource.Share)" }
        } elseif (!($shareAcl | Where-Object { $_.AccountName -eq $resourceAccount -and $_.AccessRight -eq 'Change' })) { throw "Check SMB permission for $($resource.Share)" }
        $folderAcl=Get-Acl -LiteralPath "$folder\$($resource.Folder)"
        if (!($folderAcl.Access | Where-Object { $_.IdentityReference.Value -eq $resourceAccount -and $_.FileSystemRights.ToString() -match $resource.FileRight })) { throw "Check NTFS permission for $($resource.Share)" }
        foreach ($document in $sharedDocuments[$resource.Folder]) {
            if (!(Test-Path -LiteralPath (Join-Path "$folder\$($resource.Folder)" $document))) { throw "Missing shared demo document: $document" }
        }
    }
    $allMembers=@(Get-ADGroupMember -Identity 'SK-G-All-Employees' -ErrorAction Stop | Where-Object objectClass -eq 'user')
    if ($allMembers.Count -ne 30) { throw "Check all-employee membership: found $($allMembers.Count)" }
    $managementMembers=@(Get-ADGroupMember -Identity 'SK-G-Management' -ErrorAction Stop | Where-Object objectClass -eq 'user')
    if ($managementMembers.Count -ne 7) { throw "Check management membership: found $($managementMembers.Count)" }
    foreach ($u in $staff) {
        $actual=Get-ADUser $u.Sam -Properties EmployeeID,Office,telephoneNumber,mail,Manager,Description
        if ($actual.EmployeeID -ne $u.EmployeeId -or $actual.Office -ne $u.Location -or
            $actual.telephoneNumber -ne $u.Extension -or $actual.mail -ne $u.Email -or
            $actual.Description -ne $label) { throw "Check metadata for $($u.Sam)." }
        if ($u.ManagerSam -and $actual.Manager -ne (Get-ADUser $u.ManagerSam).DistinguishedName) { throw "Check manager for $($u.Sam)." }
    }
    $enabled=@($users | Where-Object Enabled)
    if (@($enabled | Where-Object SamAccountName -notin $pilots).Count -or 'sk.finance' -notin $enabled.SamAccountName) { throw 'Inspect enabled accounts.' }
    if ($policy -notin (Get-GPInheritance -Target $root).GpoLinks.DisplayName) { throw 'GPO link missing.' }
    if (!(Test-Path -LiteralPath $logon)) { throw 'Logon script missing.' }
    $enabled | Format-Table SamAccountName,Department,Enabled
    Write-Host 'Directory checks passed. Test real share access and policy from the workstation.'
}
function Remove-Company {
    $rootObject=Get-ADOrganizationalUnit -Identity $root -Properties Description -ErrorAction Stop
    if ($rootObject.Description -ne $label) { throw 'Refusing removal: demo OU ownership marker is missing.' }
    foreach ($d in $departments) {
        $share=Get-SmbShare -Name "SK-$d" -ErrorAction Stop
        if ($share.Path -ne "$folder\$d") { throw "Refusing removal: SK-$d points outside the owned folder." }
        foreach ($prefix in @('SK-G-','SK-L-')) {
            $group=Get-ADGroup "$prefix$d" -ErrorAction Stop
            if (!$group.DistinguishedName.EndsWith(",$root")) { throw "Refusing removal: $($group.Name) is outside the demo OU." }
        }
    }
    foreach ($resource in $sharedResources) {
        $share=Get-SmbShare -Name $resource.Share -ErrorAction Stop
        if ($share.Path -ne "$folder\$($resource.Folder)") { throw "Refusing removal: $($resource.Share) points outside the owned folder." }
        $group=Get-ADGroup $resource.Group -ErrorAction Stop
        if (!$group.DistinguishedName.EndsWith(",$root")) { throw "Refusing removal: $($resource.Group) is outside the demo OU." }
    }
    if (!(Test-Path -LiteralPath $logon) -or !(Select-String -LiteralPath $logon -Pattern 'SK-COMPANY-OWNED' -Quiet)) {
        throw 'Refusing removal: owned NETLOGON marker is missing.'
    }
    Write-Host 'This removes only the owned SK-Demo OU, six owned shares, folders and GPO.'
    Confirm-Action 'REMOVE-SK-DEMO'
    foreach ($d in $departments) { Remove-SmbShare -Name "SK-$d" -Force; Remove-Item -LiteralPath "$folder\$d" -Recurse -Force }
    foreach ($resource in $sharedResources) { Remove-SmbShare -Name $resource.Share -Force; Remove-Item -LiteralPath "$folder\$($resource.Folder)" -Recurse -Force }
    Remove-Item -LiteralPath $logon -Force
    Remove-Item -LiteralPath $folder -Force -ErrorAction SilentlyContinue
    $link=(Get-GPInheritance -Target $root).GpoLinks | Where-Object DisplayName -eq $policy
    if ($link) { Remove-GPLink -Name $policy -Target $root -Confirm:$false }
    if (Get-GPO -Name $policy -ErrorAction SilentlyContinue) { Remove-GPO -Name $policy -Confirm:$false }
    Remove-ADOrganizationalUnit -Identity $root -Recursive -Confirm:$false
    Write-Host 'Owned SK-Demo resources removed.'
}
Assert-Plan
if ($env:COMPUTERNAME -ne 'DC01') { throw 'Run this on the lab DC01 only.' }
Import-Module ActiveDirectory
Import-Module GroupPolicy
$domain=Get-ADDomain
if ($domain.DNSRoot -ne 'ad.slokart.lab' -or $domain.NetBIOSName -ne 'SLOKART' -or @(Get-ADDomainController -Filter *).Count -ne 1) { throw 'Unexpected domain or multiple DCs.' }
$base=$domain.DistinguishedName
$root="OU=$rootName,$base"
$logon=Join-Path (Get-SmbShare -Name NETLOGON).Path $script
$policies=Join-Path (Get-SmbShare -Name SYSVOL).Path "$($domain.DNSRoot)\Policies"
if (!(Test-Path $policies)) { throw 'SYSVOL Policies unavailable.' }
$dcResult=dcdiag.exe /test:Advertising /test:SysVolCheck /test:NetLogons /q 2>&1
if ($LASTEXITCODE -ne 0 -or $dcResult) { $dcResult; throw 'Investigate the DC checks first.' }
if ($Mode -eq 'Remove') { Remove-Company; return }
if ($Mode -eq 'Verify') { Check-Company; return }
if ($Mode -in @('Transfer','Return','Disable')) {
    Check-Company
    $u=Get-Pilot
    if ($Mode -eq 'Disable') {
        Write-Host 'Disable sk.hr. Existing sessions can persist. No automatic reactivation.'
        Confirm-Action 'DISABLE'
        Disable-ADAccount -Identity $u
        Get-ADUser 'sk.hr' | Format-Table SamAccountName,Enabled
        return
    }
    $from='HR'; $to='Finance'; $title='Finance Associate'
    if ($Mode -eq 'Return') { $from='Finance'; $to='HR'; $title='HR Specialist' }
    if (!$u.Enabled -or $u.Department -ne $from) { throw 'Unexpected starting role.' }
    $old=Get-ADGroup "SK-G-$from"
    $new=Get-ADGroup "SK-G-$to"
    foreach ($group in @($old,$new)) {
        if (!$group.DistinguishedName.EndsWith(",$root")) { throw 'Group outside demo.' }
    }
    Write-Host "Sign sk.hr out of Windows before moving from $from to $to."
    Confirm-Action 'MOVE'
    $id=$u.ObjectGUID
    Remove-ADGroupMember -Identity $old -Members $u -Confirm:$false
    Move-ADObject -Identity $id -TargetPath "OU=$to,$root"
    Set-ADUser -Identity $id -Department $to -Title $title
    Add-ADGroupMember -Identity $new -Members (Get-ADUser -Identity $id)
    Check-Company
    return
}
$staff | Group-Object Dept | Format-Table Name,Count
Write-Host "Plan: $root. 30 standard users, 28 disabled, 17 groups, nine shares on this lab DC."
Write-Host 'Two enabled pilots: sk.hr and sk.finance. No admin grants. S: logon mapping.'
Write-Host 'One 15-minute user screen saver lock policy scoped to the new OU only.'
if ((Test-Path $folder) -or (Test-Path $logon) -or (Get-ADOrganizationalUnit -Filter "Name -eq 'SK-Demo'") -or ($policy -in (Get-GPO -All).DisplayName)) { throw 'Existing demo or name conflict. Use VERIFY or inspect manually.' }
$names=@($staff.Sam)
$shares=@(Get-SmbShare).Name
foreach ($d in $departments) {
    if ("SK-$d" -in $shares) { throw 'Share name collision.' }
    $names+="SK-G-$d"; $names+="SK-L-$d"
}
foreach ($resource in $sharedResources) {
    if ($resource.Share -in $shares) { throw "Share name collision: $($resource.Share)" }
    $names+=$resource.Group
}
$names+='SK-G-All-Employees'; $names+='SK-G-Management'
foreach ($n in $names) {
    $upn="$n@$($domain.DNSRoot)"
    if (Get-ADObject -LDAPFilter "(|(sAMAccountName=$n)(userPrincipalName=$upn))") { throw "Name conflict: $n" }
}
if ($Mode -eq 'Preview') { Write-Host 'Preview passed. No changes made.'; return }
Write-Host 'Use a backed-up disposable lab only. A failure can leave a partial build.'
Confirm-Action 'BUILD'
$secrets=@{}
foreach ($sam in $pilots) {
    $secrets[$sam]=Read-Host "New unique lab password for $sam" -AsSecureString
    if ($secrets[$sam].Length -lt 14) { throw 'Use at least 14 characters.' }
}
New-ADOrganizationalUnit -Name $rootName -Path $base -Description $label -ProtectedFromAccidentalDeletion $true
New-LabFolder $folder $null
$admins=([System.Security.Principal.SecurityIdentifier]::new('S-1-5-32-544')).Translate([System.Security.Principal.NTAccount]).Value
$allGlobal=New-ADGroup -Name 'SK-G-All-Employees' -SamAccountName 'SK-G-All-Employees' -GroupScope Global -GroupCategory Security -Path $root -PassThru
$managementGlobal=New-ADGroup -Name 'SK-G-Management' -SamAccountName 'SK-G-Management' -GroupScope Global -GroupCategory Security -Path $root -PassThru
$companyLocal=New-ADGroup -Name 'SK-L-Company' -SamAccountName 'SK-L-Company' -GroupScope DomainLocal -GroupCategory Security -Path $root -PassThru
$referenceLocal=New-ADGroup -Name 'SK-L-Company-Read' -SamAccountName 'SK-L-Company-Read' -GroupScope DomainLocal -GroupCategory Security -Path $root -PassThru
$managementLocal=New-ADGroup -Name 'SK-L-Management' -SamAccountName 'SK-L-Management' -GroupScope DomainLocal -GroupCategory Security -Path $root -PassThru
Add-ADGroupMember -Identity $companyLocal -Members $allGlobal
Add-ADGroupMember -Identity $referenceLocal -Members $allGlobal
Add-ADGroupMember -Identity $managementLocal -Members $managementGlobal
foreach ($resource in $sharedResources) {
    $group=Get-ADGroup $resource.Group
    $level=if ($resource.FileRight -eq 'ReadAndExecute') { 'ReadAndExecute' } else { 'Modify' }
    New-LabFolder "$folder\$($resource.Folder)" $group.SID.Value $level
    Set-Content -LiteralPath "$folder\$($resource.Folder)\Welcome.txt" -Value "Fictional $($resource.Folder) workspace" -Encoding ASCII
    foreach ($document in $sharedDocuments[$resource.Folder]) {
        Copy-Item -LiteralPath (Get-DemoDocument $document) -Destination (Join-Path "$folder\$($resource.Folder)" $document) -Force:$false
    }
    $account="$($domain.NetBIOSName)\$($resource.Group)"
    if ($resource.ShareRight -eq 'Read') {
        New-SmbShare -Name $resource.Share -Path "$folder\$($resource.Folder)" -FullAccess $admins -ReadAccess $account -FolderEnumerationMode AccessBased | Out-Null
    } else {
        New-SmbShare -Name $resource.Share -Path "$folder\$($resource.Folder)" -FullAccess $admins -ChangeAccess $account -FolderEnumerationMode AccessBased | Out-Null
    }
}
$map=@('@echo off','rem SK-COMPANY-OWNED','if exist S:\ exit /b 0')
foreach ($d in $departments) {
    New-ADOrganizationalUnit -Name $d -Path $root -ProtectedFromAccidentalDeletion $true
    $g=New-ADGroup -Name "SK-G-$d" -SamAccountName "SK-G-$d" -GroupScope Global -GroupCategory Security -Path $root -PassThru
    $l=New-ADGroup -Name "SK-L-$d" -SamAccountName "SK-L-$d" -GroupScope DomainLocal -GroupCategory Security -Path $root -PassThru
    Add-ADGroupMember -Identity $l -Members $g
    New-LabFolder "$folder\$d" $l.SID.Value
    Set-Content -LiteralPath "$folder\$d\Welcome.txt" -Value "Fictional $d team workspace" -Encoding ASCII
    foreach ($document in $documentMap[$d]) {
        Copy-Item -LiteralPath (Get-DemoDocument $document) -Destination (Join-Path "$folder\$d" $document) -Force:$false
    }
    $account="$($domain.NetBIOSName)\SK-L-$d"
    New-SmbShare -Name "SK-$d" -Path "$folder\$d" -FullAccess $admins -ChangeAccess $account -FolderEnumerationMode AccessBased | Out-Null
    # One conditional per roster identity prevents the old script from
    # overwriting S: once for every department during the same logon.
    foreach ($employee in ($staff | Where-Object Dept -eq $d)) {
        $map+="if /I `"%USERNAME%`"==`"$($employee.Sam)`" net use S: %LOGONSERVER%\SK-$d /persistent:no"
    }
}
New-Item -Path $logon -ItemType File -Value (($map -join [Environment]::NewLine)+[Environment]::NewLine) | Out-Null
foreach ($u in $staff) {
    $first,$last=$u.Name.Split(' ',2)
    $sam=$u.Sam
    $params=@{Name=$u.Name;GivenName=$first;Surname=$last;DisplayName=$u.Name;SamAccountName=$sam;UserPrincipalName="$sam@$($domain.DNSRoot)";EmployeeID=$u.EmployeeId;Department=$u.Dept;Title=$u.Title;Office=$u.Location;OfficePhone=$u.Extension;EmailAddress=$u.Email;Company='SloKart Technologies';Path="OU=$($u.Dept),$root";Description=$label;ScriptPath=$script;Enabled=$false}
    $person=New-ADUser @params -PassThru
    Add-ADGroupMember -Identity "SK-G-$($u.Dept)" -Members $person
    Add-ADGroupMember -Identity $allGlobal -Members $person
    if ($u.Dept -eq 'Executive' -or $u.Title -like '*Manager') { Add-ADGroupMember -Identity $managementGlobal -Members $person }
}
foreach ($u in $staff | Where-Object ManagerSam) { Set-ADUser -Identity $u.Sam -Manager (Get-ADUser $u.ManagerSam).DistinguishedName }
$null=New-GPO -Name $policy
$key='HKCU\Software\Policies\Microsoft\Windows\Control Panel\Desktop'
foreach ($pair in @('ScreenSaveActive=1','ScreenSaverIsSecure=1','ScreenSaveTimeOut=900','SCRNSAVE.EXE=scrnsave.scr')) {
    $k,$v=$pair.Split('=')
    $null=Set-GPRegistryValue -Name $policy -Key $key -ValueName $k -Type String -Value $v
}
$null=New-GPLink -Name $policy -Target $root -LinkEnabled Yes
foreach ($sam in $pilots) {
    Set-ADAccountPassword -Identity $sam -NewPassword $secrets[$sam] -Reset
    $secrets[$sam].Dispose()
}
foreach ($sam in $pilots) { Enable-ADAccount -Identity $sam }
Check-Company
