[CmdletBinding()]
param(
    [switch]$ValidateOnly,
    [switch]$SkipRuntimeInstall
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$skillRepo = Join-Path $repoRoot 'vendor\ui-ux-pro-max-skill'
$searchScript = Join-Path $skillRepo 'src\ui-ux-pro-max\scripts\search.py'

function Refresh-ProcessPath {
    $machinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = @($machinePath, $userPath, $env:Path) -join ';'

    $knownNode = Join-Path $env:ProgramFiles 'nodejs'
    if (Test-Path $knownNode) { $env:Path = "$knownNode;$env:Path" }
    $knownPython = Join-Path $env:LocalAppData 'Programs\Python'
    if (Test-Path $knownPython) {
        Get-ChildItem $knownPython -Directory -ErrorAction SilentlyContinue |
            ForEach-Object {
                $env:Path = "$($_.FullName);$($_.FullName)\Scripts;$env:Path"
            }
    }
}

function Install-WingetPackage([string]$Id) {
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $winget) {
        throw "winget is unavailable. Install $Id manually, reopen PowerShell, and rerun this script."
    }
    Write-Host "Installing missing prerequisite: $Id" -ForegroundColor Cyan
    & $winget.Source install --id $Id --exact --silent --accept-package-agreements --accept-source-agreements --disable-interactivity
    if ($LASTEXITCODE -ne 0) {
        throw "winget failed to install $Id (exit code $LASTEXITCODE)."
    }
    Refresh-ProcessPath
}

function Test-Python3 {
    foreach ($candidate in @('py', 'python', 'python3')) {
        $command = Get-Command $candidate -ErrorAction SilentlyContinue
        if (-not $command) { continue }
        if ($candidate -eq 'py') {
            & $command.Source -3 --version *> $null
        } else {
            & $command.Source --version *> $null
        }
        if ($LASTEXITCODE -eq 0) { return $candidate }
    }
    return $null
}

if (-not (Test-Path $searchScript)) {
    throw "UI UX Pro Max submodule is missing. Run: git submodule update --init --recursive"
}
if (-not (Test-Path (Join-Path $skillRepo 'LICENSE'))) {
    throw 'The pinned UI UX Pro Max license file is missing.'
}

$parseTokens = $null
$parseErrors = $null
[void][System.Management.Automation.Language.Parser]::ParseFile(
    $PSCommandPath, [ref]$parseTokens, [ref]$parseErrors
)
if ($parseErrors -and $parseErrors.Count -gt 0) {
    throw "PowerShell syntax validation failed: $($parseErrors -join '; ')"
}

if ($ValidateOnly) {
    Write-Host 'PASS: UI UX Pro Max submodule, search script, license, and PowerShell syntax are present.'
    exit 0
}

Refresh-ProcessPath
$pythonCommand = Test-Python3
if (-not $pythonCommand) {
    if ($SkipRuntimeInstall) {
        throw 'Python 3 is required for UI UX Pro Max. Install Python 3 and rerun.'
    }
    Install-WingetPackage 'Python.Python.3.12'
    $pythonCommand = Test-Python3
}
if (-not $pythonCommand) {
    throw 'Python 3 installation could not be detected. Reopen PowerShell and rerun.'
}

$node = Get-Command node -ErrorAction SilentlyContinue
$npm = Get-Command npm -ErrorAction SilentlyContinue
$npx = Get-Command npx -ErrorAction SilentlyContinue
if (-not $node -or -not $npm -or -not $npx) {
    if ($SkipRuntimeInstall) {
        throw 'Node.js LTS/npm/npx is required for the official UI UX Pro Max installer.'
    }
    Install-WingetPackage 'OpenJS.NodeJS.LTS'
    $node = Get-Command node -ErrorAction SilentlyContinue
    $npm = Get-Command npm -ErrorAction SilentlyContinue
    $npx = Get-Command npx -ErrorAction SilentlyContinue
}
if (-not $node -or -not $npm -or -not $npx) {
    throw 'Node.js/npm/npx was not detected after installation. Reopen PowerShell and rerun.'
}

Write-Host 'Installing the official UI UX Pro Max workspace skill for Codex...' -ForegroundColor Cyan
Push-Location $repoRoot
try {
    & $npx.Source --yes ui-ux-pro-max-cli@latest init --ai codex
    if ($LASTEXITCODE -ne 0) {
        throw "UI UX Pro Max installer failed (exit code $LASTEXITCODE)."
    }
} finally {
    Pop-Location
}

$installedSkill = Join-Path $repoRoot '.agents\skills\ui-ux-pro-max\SKILL.md'
if (-not (Test-Path $installedSkill)) {
    throw "Installer exited successfully but expected skill file was not found: $installedSkill"
}

Write-Host 'PASS: UI UX Pro Max is installed for this Codex workspace.' -ForegroundColor Green
Write-Host 'Repository engineering guidance is available through AGENTS.md and .agents/skills/astralgram-engineering/SKILL.md.'
Write-Host 'Run the platform-specific build guide before installing optional Android/iOS/Desktop SDKs.'
