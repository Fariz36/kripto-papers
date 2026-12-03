<#
.SYNOPSIS
  Turn Chrome App-Bound Encryption on or off, or query the current state.

.DESCRIPTION
  The policy is machine-wide. Setting it to off weakens Chrome for every user
  on the machine. Restore it immediately after the ABE-off cell.

.PARAMETER State
  on, off, or query.
#>
param(
    [ValidateSet("on", "off", "query")]
    [string]$State = "query"
)

$ErrorActionPreference = "Stop"
$policyPath = "HKLM:\SOFTWARE\Policies\Google\Chrome"
$policyName = "ApplicationBoundEncryptionEnabled"

function Assert-Admin {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw "Run this script from an elevated PowerShell window."
    }
}

function Show-State {
    $value = Get-ItemProperty -Path $policyPath -Name $policyName -ErrorAction SilentlyContinue
    if ($null -eq $value) {
        Write-Host "ApplicationBoundEncryptionEnabled: not set (ABE on by default)"
    } else {
        Write-Host "ApplicationBoundEncryptionEnabled: $($value.$policyName)"
    }
}

switch ($State) {
    "query" {
        Show-State
    }
    "off" {
        Assert-Admin
        New-Item -Path $policyPath -Force | Out-Null
        New-ItemProperty -Path $policyPath -Name $policyName -Value 0 -PropertyType DWord -Force | Out-Null
        Write-Host "ABE disabled for new Chrome data."
        Write-Host "Restart Chrome and create a fresh profile."
        Show-State
    }
    "on" {
        Assert-Admin
        New-Item -Path $policyPath -Force | Out-Null
        New-ItemProperty -Path $policyPath -Name $policyName -Value 1 -PropertyType DWord -Force | Out-Null
        Write-Host "ABE enabled. Restart Chrome."
        Show-State
    }
}
