<#
.SYNOPSIS
  Enable or disable a clean Edge test mode for the canary experiment.

.DESCRIPTION
  The test mode disables Edge sync, browser sign-in, saved-password import on
  first run, and the first-run experience. It is machine-wide. Restore it with
  -State off after the canary run.

.PARAMETER State
  on, off, or query.
#>
param(
    [ValidateSet("on", "off", "query")]
    [string]$State = "query"
)

$ErrorActionPreference = "Stop"
$policyPath = "HKLM:\SOFTWARE\Policies\Microsoft\Edge"
$values = @{
    SyncDisabled             = 1
    BrowserSignin            = 0
    ImportSavedPasswords     = 0
    HideFirstRunExperience   = 1
}

function Assert-Admin {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw "Run this script from an elevated PowerShell window."
    }
}

function Show-State {
    foreach ($name in $values.Keys) {
        $item = Get-ItemProperty -Path $policyPath -Name $name -ErrorAction SilentlyContinue
        if ($null -eq $item) {
            Write-Host "$name : not set"
        } else {
            Write-Host "$name : $($item.$name)"
        }
    }
}

switch ($State) {
    "query" {
        Show-State
    }
    "on" {
        Assert-Admin
        New-Item -Path $policyPath -Force | Out-Null
        foreach ($name in $values.Keys) {
            New-ItemProperty -Path $policyPath -Name $name -Value $values[$name] -PropertyType DWord -Force | Out-Null
        }
        Write-Host "Edge test mode enabled. Restart Edge before creating the profile."
        Show-State
    }
    "off" {
        Assert-Admin
        foreach ($name in $values.Keys) {
            Remove-ItemProperty -Path $policyPath -Name $name -ErrorAction SilentlyContinue
        }
        Write-Host "Edge test mode disabled. Restart Edge."
        Show-State
    }
}
