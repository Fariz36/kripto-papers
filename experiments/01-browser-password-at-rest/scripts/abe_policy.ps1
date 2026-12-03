<#
.SYNOPSIS
  Turn App-Bound Encryption on or off for Edge, Brave, or Chrome.

.DESCRIPTION
  The policy is machine-wide. Setting it to off weakens the browser for every
  user on the machine. Restore it immediately after the ABE-off cell.

.PARAMETER Browser
  edge, brave, or chrome. Default: edge.

.PARAMETER State
  on, off, or query.
#>
param(
    [ValidateSet("edge", "brave", "chrome")]
    [string]$Browser = "edge",

    [ValidateSet("on", "off", "query")]
    [string]$State = "query"
)

$ErrorActionPreference = "Stop"

$paths = @{
    edge   = "HKLM:\SOFTWARE\Policies\Microsoft\Edge"
    brave  = "HKLM:\SOFTWARE\Policies\BraveSoftware\Brave"
    chrome = "HKLM:\SOFTWARE\Policies\Google\Chrome"
}
$policyPath = $paths[$Browser]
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
        Write-Host "$Browser ApplicationBoundEncryptionEnabled: not set (ABE on by default)"
    } else {
        Write-Host "$Browser ApplicationBoundEncryptionEnabled: $($value.$policyName)"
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
        Write-Host "$Browser ABE disabled for new data."
        Write-Host "Restart $Browser and create a fresh profile."
        Show-State
    }
    "on" {
        Assert-Admin
        New-Item -Path $policyPath -Force | Out-Null
        New-ItemProperty -Path $policyPath -Name $policyName -Value 1 -PropertyType DWord -Force | Out-Null
        Write-Host "$Browser ABE enabled. Restart $Browser."
        Show-State
    }
}
