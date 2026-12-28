<#
.SYNOPSIS
    Provisioning and security-baseline scripts for DC01 (Windows Server 2025) on VLAN 20 (CORP).
    Run Stage 1 first (auto-reboots), then Stage 2 after logging in as SLOKART\Administrator.
    Fresh lab only. Rename and reboot before promotion. Use unique secrets.
#>

# ==============================================================================
# STAGE 1: Static IP, Rename, AD DS Forest Promotion (ad.slokart.lab)
# ==============================================================================
function Invoke-Stage1PromoteDC {
    $ErrorActionPreference = 'Stop'
    if ($env:COMPUTERNAME -ne 'DC01') { throw 'Rename this fresh server DC01 and reboot first.' }
    $adapters = @(Get-NetAdapter | Where-Object Status -eq 'Up')
    if ($adapters.Count -ne 1) { throw 'Expected one connected CORP adapter.' }
    $NIC = $adapters[0].Name
    New-NetIPAddress -InterfaceAlias $NIC -IPAddress 10.10.20.10 -PrefixLength 24 -DefaultGateway 10.10.20.1
    Set-DnsClientServerAddress -InterfaceAlias $NIC -ServerAddresses 127.0.0.1

    Install-WindowsFeature -Name AD-Domain-Services, DHCP -IncludeManagementTools

    Install-ADDSForest `
      -DomainName "ad.slokart.lab" `
      -DomainNetbiosName "SLOKART" `
      -ForestMode WinThreshold `
      -DomainMode WinThreshold `
      -InstallDns:$true `
      -SafeModeAdministratorPassword (Read-Host "Unique DSRM password" -AsSecureString) `
      -Force
}

# ==============================================================================
# STAGE 2: DHCP Scope, OUs, RBAC Groups, Test Accounts, LAPS & Audit GPOs
# ==============================================================================
function Invoke-Stage2ConfigureAD {
    $ErrorActionPreference = "Stop"
    Import-Module ActiveDirectory, GroupPolicy, LAPS
    $BaseDN = "DC=ad,DC=slokart,DC=lab"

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
        $Pass = Read-Host "Unique password for $($u.Sam)" -AsSecureString
        New-ADUser -SamAccountName $u.Sam -UserPrincipalName "$($u.Sam)@ad.slokart.lab" `
          -Name "$($u.Given) $($u.Sur)" -GivenName $u.Given -Surname $u.Sur `
          -Path "OU=$($u.Dept),OU=Corp-Users,$BaseDN" -AccountPassword $Pass -Enabled $true
        Add-ADGroupMember -Identity $u.Grp -Members $u.Sam
    }

    # 4. Windows LAPS & Security Baseline Logging GPO
    Update-LapsADSchema -Confirm:$false
    Set-LapsADComputerSelfPermission -Identity "OU=Corp-Workstations,$BaseDN"

    # Keep workstation policy off the domain root and domain controllers.
    $GpoName = "SEC-Baseline-Workstations"
    New-GPO -Name $GpoName | New-GPLink -Target "OU=Corp-Workstations,$BaseDN" -LinkEnabled Yes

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
