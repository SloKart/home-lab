<#
.SYNOPSIS
    Friendly PowerShell command wrappers for IDENTITY-LIFECYCLE.PS1.

.DESCRIPTION
    Dot-source this file from the mounted administration media on DC01. The
    wrappers retain the reviewed lifecycle implementation as the only
    directory-changing entry point while exposing conventional command names.
    Destructive operations support -WhatIf and pass no password arguments.
#>

$script:IdentityLifecycle = Join-Path $PSScriptRoot 'IDENTITY-LIFECYCLE.PS1'

function Invoke-LabIdentityOperation {
    param([string]$Operation, [hashtable]$Arguments=@{}, [switch]$WhatIf)
    $invoke=@('-Operation', $Operation)
    foreach ($key in $Arguments.Keys) {
        if ($null -ne $Arguments[$key] -and ![string]::IsNullOrWhiteSpace([string]$Arguments[$key])) {
            $invoke += @("-$key", $Arguments[$key])
        }
    }
    if ($WhatIf) { $invoke += '-WhatIf' }
    & $script:IdentityLifecycle @invoke
}

function Get-LabEmployee {
    [CmdletBinding()]
    param([string]$SamAccountName)
    Invoke-LabIdentityOperation 'Get' @{SamAccountName=$SamAccountName}
}

function New-LabEmployee {
    [CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High')]
    param([Parameter(Mandatory=$true)][string]$CsvPath)
    Invoke-LabIdentityOperation 'New' @{CsvPath=$CsvPath} -WhatIf:$WhatIfPreference
}

function Set-LabEmployeeDepartment {
    [CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High')]
    param([Parameter(Mandatory=$true)][string]$SamAccountName,
          [Parameter(Mandatory=$true)][ValidateSet('Executive','HR','Finance','IT','Engineering','Operations')][string]$Department)
    Invoke-LabIdentityOperation 'Transfer' @{SamAccountName=$SamAccountName;Department=$Department} -WhatIf:$WhatIfPreference
}

function Set-LabEmployeeManager {
    [CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High')]
    param([Parameter(Mandatory=$true)][string]$SamAccountName,
          [Parameter(Mandatory=$true)][string]$ManagerSam)
    Invoke-LabIdentityOperation 'SetManager' @{SamAccountName=$SamAccountName;ManagerSam=$ManagerSam} -WhatIf:$WhatIfPreference
}

function Disable-LabEmployee {
    [CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High')]
    param([Parameter(Mandatory=$true)][string]$SamAccountName)
    Invoke-LabIdentityOperation 'Disable' @{SamAccountName=$SamAccountName} -WhatIf:$WhatIfPreference
}

function Enable-LabEmployee {
    [CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High')]
    param([Parameter(Mandatory=$true)][string]$SamAccountName)
    Invoke-LabIdentityOperation 'Enable' @{SamAccountName=$SamAccountName} -WhatIf:$WhatIfPreference
}

function Unlock-LabEmployee {
    [CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High')]
    param([Parameter(Mandatory=$true)][string]$SamAccountName)
    Invoke-LabIdentityOperation 'Unlock' @{SamAccountName=$SamAccountName} -WhatIf:$WhatIfPreference
}

function Reset-LabEmployeePassword {
    [CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High')]
    param([Parameter(Mandatory=$true)][string]$SamAccountName)
    Invoke-LabIdentityOperation 'ResetPassword' @{SamAccountName=$SamAccountName} -WhatIf:$WhatIfPreference
}

function Get-LabEmployeeAccess {
    [CmdletBinding()]
    param([Parameter(Mandatory=$true)][string]$SamAccountName)
    Invoke-LabIdentityOperation 'AccessReview' @{SamAccountName=$SamAccountName}
}

function Get-LabInactiveAccounts {
    [CmdletBinding()]
    param()
    Invoke-LabIdentityOperation 'Inactive'
}

function Get-LabGroupMembership {
    [CmdletBinding()]
    param([Parameter(Mandatory=$true)][string]$SamAccountName)
    Invoke-LabIdentityOperation 'GroupMembership' @{SamAccountName=$SamAccountName}
}

function Export-LabAccessReview {
    [CmdletBinding()]
    param([Parameter(Mandatory=$true)][string]$OutputPath)
    Invoke-LabIdentityOperation 'ExportAccessReview' @{OutputPath=$OutputPath}
}
