[CmdletBinding()]
param(
    [string]$InstallDir = (Join-Path $HOME "AstralGram-OpenGram-Server")
)

$ErrorActionPreference = "Stop"
$ServerRepo = "https://github.com/owpengram/owpengram-server.git"
$PinnedCommit = "98012cfc30c0e4b6a08f0fbe9378cb1d1f9282dd"

function Stop-WithMessage([string]$Message) {
    Write-Error $Message
    exit 1
}

if (-not $IsWindows -and $env:OS -ne "Windows_NT") {
    Stop-WithMessage "This launcher is for Windows only."
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Stop-WithMessage "Git is required. Install Git for Windows, then run this script again."
}
if (-not (Get-Command go -ErrorAction SilentlyContinue)) {
    Stop-WithMessage "Go 1.25.0 or newer is required. Install it from https://go.dev/dl/ and reopen PowerShell."
}

$versionOutput = (& go version 2>&1 | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $versionOutput -notmatch '\bgo(\d+)\.(\d+)(?:\.(\d+))?') {
    Stop-WithMessage "Could not determine the installed Go version: $versionOutput"
}
$major = [int]$Matches[1]
$minor = [int]$Matches[2]
if (($major -lt 1) -or ($major -eq 1 -and $minor -lt 25)) {
    Stop-WithMessage "Go 1.25.0+ is required by the pinned server. Found: $versionOutput"
}
Write-Host "[OK] $versionOutput"

$InstallDir = [IO.Path]::GetFullPath($InstallDir)
if (Test-Path -LiteralPath $InstallDir) {
    if (-not (Test-Path -LiteralPath (Join-Path $InstallDir ".git"))) {
        Stop-WithMessage "Target exists but is not a Git checkout: $InstallDir. Choose another -InstallDir; nothing was changed."
    }
    $origin = (& git -C $InstallDir remote get-url origin 2>&1 | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $origin -ne $ServerRepo) {
        Stop-WithMessage "Existing checkout has an unexpected origin. Expected $ServerRepo; found $origin. Nothing was changed."
    }
    $head = (& git -C $InstallDir rev-parse HEAD 2>&1 | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $head -ne $PinnedCommit) {
        Stop-WithMessage "Existing checkout is not at the required pinned commit $PinnedCommit. Nothing was changed."
    }
    $changes = (& git -C $InstallDir status --porcelain 2>&1 | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $changes) {
        Stop-WithMessage "Existing checkout has local changes. Commit or back them up, then retry. Nothing was changed."
    }
    Write-Host "[OK] Reusing clean checkout at pinned commit."
}
else {
    $parent = Split-Path -Parent $InstallDir
    if (-not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    Write-Host "[INFO] Cloning OpenGram Server..."
    & git clone --no-checkout $ServerRepo $InstallDir
    if ($LASTEXITCODE -ne 0) {
        Stop-WithMessage "git clone failed. Check network access and try again."
    }
    & git -C $InstallDir checkout --detach $PinnedCommit
    if ($LASTEXITCODE -ne 0) {
        Stop-WithMessage "Could not check out the pinned server commit."
    }
}

$actual = (& git -C $InstallDir rev-parse HEAD 2>&1 | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $actual -ne $PinnedCommit) {
    Stop-WithMessage "Pinned revision verification failed. Expected $PinnedCommit; got $actual."
}
Write-Host "[OK] OpenGram Server revision: $actual"

$launcher = Join-Path $InstallDir "owpengram-server.bat"
if (-not (Test-Path -LiteralPath $launcher)) {
    Stop-WithMessage "Pinned checkout does not contain owpengram-server.bat."
}

Write-Host ""
Write-Host "The upstream launcher will build and start the server/admin supervisor."
Write-Host "On first run, it prints a private admin-panel URL and an initial password."
Write-Host "Complete setup in that panel: choose embedded PostgreSQL and local-disk media storage."
Write-Host "Keep the admin panel private. Configure the client-facing server address for loopback."
Write-Host "Use the actual MTProto port shown by your server configuration in Desktop."
Write-Host "The development OTP (12345 by default) is for isolated local testing only."
Write-Host "This script does not install Go, change Windows settings, configure SMS/TLS, or configure Desktop."
Write-Host ""
Write-Host "[INFO] Starting pinned upstream launcher. Keep this window open; Ctrl+C stops it."
Push-Location $InstallDir
try {
    & $launcher
    if ($LASTEXITCODE -ne 0) {
        Stop-WithMessage "The upstream launcher exited with code $LASTEXITCODE. Review the output above."
    }
}
finally {
    Pop-Location
}
