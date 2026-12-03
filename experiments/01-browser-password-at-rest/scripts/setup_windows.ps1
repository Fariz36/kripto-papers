<#
.SYNOPSIS
  Prepare the Paper 1 test environment on Windows.

.DESCRIPTION
  Creates a local test user, copies the experiment folder to a writable root,
  and installs Chrome and Firefox. Run this script from an elevated PowerShell
  window.

  The script does not change the ABE policy. Use abe_policy.ps1 for that.

.PARAMETER User
  Local user name. Default: pwtest.

.PARAMETER Root
  Writable experiment root. Default: C:\kripto-p1.

.PARAMETER Source
  Experiment folder to copy. Default: the parent of this script.
#>
param(
    [string]$User = "pwtest",
    [string]$Root = "C:\kripto-p1",
    [string]$Source = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = "Stop"

function Assert-Admin {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw "Run this script from an elevated PowerShell window."
    }
}

Assert-Admin

Write-Host "== Test user =="
if (Get-LocalUser -Name $User -ErrorAction SilentlyContinue) {
    Write-Host "user $User already exists"
} else {
    $password = Read-Host -AsSecureString "Password for local user $User"
    New-LocalUser -Name $User -Password $password -PasswordNeverExpires -AccountNeverExpires | Out-Null
    Add-LocalGroupMember -Group "Users" -Member $User
    Write-Host "created user $User"
}

Write-Host "== Experiment root =="
New-Item -ItemType Directory -Force -Path $Root | Out-Null
if ((Resolve-Path $Source).Path -ne (Resolve-Path $Root).Path) {
    robocopy $Source $Root /E /XD .venv .venv-win profiles .git __pycache__ .pytest_cache .pytest-tmp data-win /XF *.pyc | Out-Null
    if ($LASTEXITCODE -ge 8) {
        throw "robocopy failed with exit code $LASTEXITCODE"
    }
}
icacls $Root /grant "${User}:(OI)(CI)M" /T | Out-Null
Write-Host "copied experiment to $Root and granted $User modify"

Write-Host "== Browsers =="
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$chromePath = "C:\Program Files\Google\Chrome\Application\chrome.exe"
if (-not (Test-Path $chromePath)) {
    $chromeMsi = Join-Path $env:TEMP "chrome-enterprise64.msi"
    Write-Host "downloading Chrome"
    Invoke-WebRequest "https://dl.google.com/dl/chrome/install/googlechromestandaloneenterprise64.msi" -OutFile $chromeMsi
    Start-Process msiexec.exe -ArgumentList @("/i", "`"$chromeMsi`"", "/qn", "/norestart") -Wait
} else {
    Write-Host "Chrome already installed"
}

$firefoxPath = "C:\Program Files\Mozilla Firefox\firefox.exe"
if (-not (Test-Path $firefoxPath)) {
    $firefoxSetup = Join-Path $env:TEMP "firefox-setup.exe"
    Write-Host "downloading Firefox"
    Invoke-WebRequest "https://download.mozilla.org/?product=firefox-latest-ssl&os=win64&lang=en-US" -OutFile $firefoxSetup
    Start-Process -FilePath $firefoxSetup -ArgumentList "/S" -Wait
} else {
    Write-Host "Firefox already installed"
}

Write-Host "== Installed versions =="
if (Test-Path $chromePath) {
    $chromeVersion = (Get-Item $chromePath).VersionInfo.ProductVersion
    Write-Host "Chrome: $chromeVersion"
}
if (Test-Path $firefoxPath) {
    $firefoxVersion = (Get-Item $firefoxPath).VersionInfo.ProductVersion
    Write-Host "Firefox: $firefoxVersion"
}

Write-Host ""
Write-Host "Next:"
Write-Host "  1. Log in as $User."
Write-Host "  2. Open $Root\WINDOWS.md and follow the profile steps."
Write-Host "  3. Use abe_policy.ps1 -State off only for the ABE-off cell."
Write-Host "  4. Restore the policy with abe_policy.ps1 -State on."
