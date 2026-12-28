<#
.SYNOPSIS
    Provisioning and security-baseline scripts for DC01 (Windows Server 2025) on VLAN 20 (CORP).
    Run Stage 1 first (auto-reboots), then Stage 2 after logging in as SLOKART\Administrator.
    Passwords below are isolated lab defaults; replace before running.
#>

# ==============================================================================
# STAGE 1: Static IP, Rename, AD DS Forest Promotion (ad.slokart.lab)
# ==============================================================================
function Invoke-Stage1PromoteDC {
    $NIC = (Get-NetAdapter | Where-Object Status -eq 'Up')[0].Name
    New-NetIPAddress -InterfaceAlias $NIC -IPAddress 10.10.20.10 -PrefixLength 24 -DefaultGateway 10.10.20.1
    Set-DnsClientServerAddress -InterfaceAlias $NIC -ServerAddresses 127.0.0.1

    Rename-Computer -NewName "DC01" -Force
    Install-WindowsFeature -Name AD-Domain-Services, DHCP -IncludeManagementTools

    Install-ADDSForest `
      -DomainName "ad.slokart.lab" `
      -DomainNetbiosName "SLOKART" `
      -ForestMode WinThreshold `
      -DomainMode WinThreshold `
      -InstallDns:$true `
      -SafeModeAdministratorPassword (ConvertTo-SecureString "LabDSRM!2026#" -AsPlainText -Force) `
      -Force
}

# ==============================================================================
# STAGE 2: DHCP Scope, OUs, RBAC Groups, Test Accounts, LAPS & Audit GPOs
# ==============================================================================
function Invoke-Stage2ConfigureAD {
    Import-Module ActiveDirectory, GroupPolicy, LAPS
    $BaseDN = "DC=ad,DC=slokart,DC=lab"
    $Pass   = ConvertTo-SecureString "SloKartLab!2026" -AsPlainText -Force

    # 1. DNS Forwarder & CORP DHCP Scope
    Add-DnsServerForwarder -IPAddress 10.10.20.1
    Add-DhcpServerInDC -DnsName "dc01.ad.slokart.lab" -IPAddress 10.10.20.10
    Add-DhcpServerv4Scope -Name "CORP-VLAN20" -StartRange 10.10.20.100 -EndRange 10.10.20.199 -SubnetMask 255.255.255.0 -State Active
    Set-DhcpServerv4OptionValue -ScopeId 10.10.20.0 -Router 10.10.20.1 -DnsServer 10.10.20.10 -DnsDomain "ad.slokart.lab"
    Set-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\ServerManager\Roles\12" -Name ConfigurationState -Value 2

    # 2. Organizational Units
    foreach ($ou in @("Corp-Users", "Corp-Workstations", "Corp-Servers", "Service-Accounts")) {
        New-ADOrganizationalUnit -Name $ou -Path $BaseDN -ProtectedFromAccidentalDeletion $false
    }
    foreach ($dept in @("IT-Admins", "Finance", "Engineering")) {
        New-ADOrganizationalUnit -Name $dept -Path "OU=Corp-Users,$BaseDN" -ProtectedFromAccidentalDeletion $false
    }

    # 3. RBAC Security Groups & Lab Accounts
    New-ADGroup -Name "GRP-IT-Admins"   -GroupScope Global -Path "OU=IT-Admins,OU=Corp-Users,$BaseDN"
    New-ADGroup -Name "GRP-Finance"     -GroupScope Global -Path "OU=Finance,OU=Corp-Users,$BaseDN"
    New-ADGroup -Name "GRP-Engineering" -GroupScope Global -Path "OU=Engineering,OU=Corp-Users,$BaseDN"

    $Users = @(
        @{ Sam="j.admin"; Given="Jordan"; Sur="Admin"; Dept="IT-Admins";   Grp="GRP-IT-Admins" },
        @{ Sam="m.chen";  Given="Maya";   Sur="Chen";  Dept="Finance";     Grp="GRP-Finance" },
        @{ Sam="d.patel"; Given="Dev";    Sur="Patel"; Dept="Engineering"; Grp="GRP-Engineering" }
    )
    foreach ($u in $Users) {
        New-ADUser -SamAccountName $u.Sam -UserPrincipalName "$($u.Sam)@ad.slokart.lab" `
          -Name "$($u.Given) $($u.Sur)" -GivenName $u.Given -Surname $u.Sur `
          -Path "OU=$($u.Dept),OU=Corp-Users,$BaseDN" -AccountPassword $Pass -Enabled $true
        Add-ADGroupMember -Identity $u.Grp -Members $u.Sam
    }

    # 4. Controlled Kerberoasting Detection Target (remediated in Phase 5)
    $WeakSvcPass = ConvertTo-SecureString "Autumn2026!" -AsPlainText -Force
    New-ADUser -SamAccountName "svc_backup" -UserPrincipalName "svc_backup@ad.slokart.lab" `
      -Name "Backup Service" -Path "OU=Service-Accounts,$BaseDN" `
      -AccountPassword $WeakSvcPass -PasswordNeverExpires $true -Enabled $true
    setspn -S "MSSQLSvc/dc01.ad.slokart.lab:1433" svc_backup

    # 5. Windows LAPS & Security Baseline Logging GPO
    Update-LapsADSchema -Confirm:$false
    Set-LapsADComputerSelfPermission -Identity "OU=Corp-Workstations,$BaseDN"

    $GpoName = "SEC-Baseline-Logging-Hardening"
    New-GPO -Name $GpoName | New-GPLink -Target $BaseDN -LinkEnabled Yes

    # PowerShell Script Block Logging (Event ID 4104)
    Set-GPRegistryValue -Name $GpoName `
      -Key "HKLM\SOFTWARE\Policies\Microsoft\Windows\PowerShell\ScriptBlockLogging" `
      -ValueName "EnableScriptBlockLogging" -Type DWord -Value 1

    # Command Line in Process Creation Events (Event ID 4688)
    Set-GPRegistryValue -Name $GpoName `
      -Key "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System\Audit" `
      -ValueName "ProcessCreationIncludeCmdLine_Enabled" -Type DWord -Value 1

    # Enforce SMB Signing
    Set-GPRegistryValue -Name $GpoName `
      -Key "HKLM\SYSTEM\CurrentControlSet\Services\LanmanServer\Parameters" `
      -ValueName "RequireSecuritySignature" -Type DWord -Value 1

    # LAPS AD Backup Policy
    Set-GPRegistryValue -Name $GpoName `
      -Key "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\LAPS" `
      -ValueName "BackupDirectory" -Type DWord -Value 2
    Set-GPRegistryValue -Name $GpoName `
      -Key "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\LAPS" `
      -ValueName "PasswordLength" -Type DWord -Value 16

    # Local Advanced Audit Policy on DC01
    auditpol /set /subcategory:"Process Creation" /success:enable /failure:enable
    auditpol /set /subcategory:"Kerberos Service Ticket Operations" /success:enable /failure:enable
    auditpol /set /subcategory:"Logon" /success:enable /failure:enable
}
