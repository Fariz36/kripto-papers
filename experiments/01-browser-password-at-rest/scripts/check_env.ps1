<#
.SYNOPSIS
  Print the environment facts that the experiment needs.
#>
$ErrorActionPreference = "Continue"

Write-Host "== System =="
Write-Host "User: $env:USERNAME"
Write-Host "Computer: $env:COMPUTERNAME"
(Get-CimInstance Win32_OperatingSystem) | Select-Object Caption, Version, BuildNumber | Format-List

Write-Host "== Python =="
where.exe python
python --version

Write-Host "== Browsers =="
$chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"
$firefox = "C:\Program Files\Mozilla Firefox\firefox.exe"
if (Test-Path $chrome) { Write-Host "Chrome: $((Get-Item $chrome).VersionInfo.ProductVersion)" } else { Write-Host "Chrome: not installed" }
if (Test-Path $firefox) { Write-Host "Firefox: $((Get-Item $firefox).VersionInfo.ProductVersion)" } else { Write-Host "Firefox: not installed" }
if (Test-Path "C:\Program Files\Mozilla Firefox\nss3.dll") { Write-Host "nss3.dll: found" } else { Write-Host "nss3.dll: not found" }

Write-Host "== ABE policy =="
$policy = Get-ItemProperty -Path "HKLM:\SOFTWARE\Policies\Google\Chrome" -Name "ApplicationBoundEncryptionEnabled" -ErrorAction SilentlyContinue
if ($null -eq $policy) { Write-Host "not set (ABE on by default)" } else { Write-Host $policy.ApplicationBoundEncryptionEnabled }

Write-Host "== Experiment root =="
if (Test-Path "C:\kripto-p1") { Get-ChildItem "C:\kripto-p1" | Select-Object Name, Length | Format-Table } else { Write-Host "C:\kripto-p1 not found" }
