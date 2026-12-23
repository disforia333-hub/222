[CmdletBinding()]
param(
    [switch]$ValidateOnly,
    [switch]$SkipAndroid,
    [switch]$SkipDesktop
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$skillRepo = Join-Path $repoRoot 'vendor\ui-ux-pro-max-skill'
$searchScript = Join-Path $skillRepo 'src\ui-ux-pro-max\scripts\search.py'

function Refresh-ProcessPath {
    $machinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = @($machinePath, $userPath, $env:Path) -join ';'

    $extraPaths = @(
        (Join-Path $env:ProgramFiles 'nodejs'),
        (Join-Path $env:ProgramFiles 'Go\bin'),
        (Join-Path $env:USERPROFILE 'go\bin'),
        (Join-Path $env:APPDATA 'npm'),
        (Join-Path $env:APPDATA 'Python\Python312\Scripts'),
        (Join-Path $env:USERPROFILE '.cargo\bin')
    )
    foreach ($path in $extraPaths) {
        if (Test-Path $path) { $env:Path = "$path;$env:Path" }
    }
}

function Install-WingetPackage([string]$Id, [string]$Override = '') {
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $winget) {
        throw "winget is unavailable. Install $Id manually, reopen PowerShell, and rerun this script."
    }

    Write-Host "Installing missing prerequisite: $Id" -ForegroundColor Cyan
    $wingetArgs = @(
        'install', '--id', $Id, '--exact', '--silent',
        '--accept-package-agreements', '--accept-source-agreements',
        '--disable-interactivity'
    )
    if (-not [string]::IsNullOrWhiteSpace($Override)) {
        $wingetArgs += @('--override', $Override)
    }
    & $winget.Source @wingetArgs
    if ($LASTEXITCODE -ne 0) {
        throw "winget failed to install $Id (exit code $LASTEXITCODE)."
    }
    Refresh-ProcessPath
}

function Test-PythonVersion([string]$Version) {
    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) {
        & $py.Source "-$Version" --version *> $null
        if ($LASTEXITCODE -eq 0) { return $true }
    }
    return $false
}

function Test-Go125 {
    $go = Get-Command go -ErrorAction SilentlyContinue
    if (-not $go) { return $false }
    $versionText = (& $go.Source version 2>&1 | Out-String)
    if ($versionText -notmatch 'go(?<version>\d+\.\d+\.\d+)') { return $false }
    return ([version]$Matches.version -ge [version]'1.25.0')
}

function Test-NodeForWeb {
    $node = Get-Command node -ErrorAction SilentlyContinue
    if (-not $node) { return $false }
    $versionText = (& $node.Source -p 'process.versions.node' 2>&1 | Out-String).Trim()
    try { $version = [version]$versionText } catch { return $false }
    return (($version.Major -eq 22 -and $version -ge [version]'22.18.0') -or
            ($version.Major -ge 24 -and $version -ge [version]'24.11.0'))
}

function Find-Jdk17 {
    $roots = @(
        (Join-Path $env:ProgramFiles 'Eclipse Adoptium'),
        (Join-Path $env:ProgramFiles 'Adoptium')
    )
    foreach ($root in $roots) {
        if (-not (Test-Path $root)) { continue }
        $jdk = Get-ChildItem -Path $root -Directory -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -like 'jdk-17*' } |
            Sort-Object Name -Descending |
            Select-Object -First 1
        if ($jdk -and (Test-Path (Join-Path $jdk.FullName 'bin\java.exe'))) { return $jdk.FullName }
    }
    return $null
}

function Test-Java17 {
    $java = Get-Command java -ErrorAction SilentlyContinue
    if (-not $java) { return $false }
    $versionText = (& $java.Source -version 2>&1 | Out-String)
    return ($versionText -match 'version "17\.')
}

function Find-VcVars64 {
    $roots = @(
        (Join-Path $env:ProgramFiles 'Microsoft Visual Studio'),
        (Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio')
    )
    foreach ($root in $roots) {
        if (-not (Test-Path $root)) { continue }
        $found = Get-ChildItem -Path $root -Filter 'vcvars64.bat' -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -match '\\VC\\Auxiliary\\Build\\vcvars64\.bat$' } |
            Select-Object -First 1
        if ($found) { return $found.FullName }
    }
    return $null
}

function Find-SdkManager([string]$SdkRoot) {
    $candidates = @(
        (Join-Path $SdkRoot 'cmdline-tools\latest\bin\sdkmanager.bat'),
        (Join-Path $SdkRoot 'cmdline-tools\bin\sdkmanager.bat')
    )
    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) { return $candidate }
    }
    return $null
}

$parseTokens = $null
$parseErrors = $null
[void][System.Management.Automation.Language.Parser]::ParseFile(
    $PSCommandPath, [ref]$parseTokens, [ref]$parseErrors
)
if ($parseErrors -and $parseErrors.Count -gt 0) {
    throw "PowerShell syntax validation failed: $($parseErrors -join '; ')"
}

if (-not (Test-Path $searchScript) -or -not (Test-Path (Join-Path $skillRepo 'LICENSE'))) {
    throw "UI UX Pro Max submodule is missing. Run: git submodule update --init --recursive"
}

if ($ValidateOnly) {
    Write-Host 'PASS: setup script syntax and pinned UI UX Pro Max files are present.'
    exit 0
}

if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    throw 'winget is required for automated Windows setup. Update App Installer from Microsoft Store and rerun.'
}

Refresh-ProcessPath

# Core languages used by the repository: Python tooling, TypeScript/Web and Go server.
if (-not (Test-PythonVersion '3.12')) {
    Install-WingetPackage 'Python.Python.3.12'
    if (-not (Test-PythonVersion '3.12')) { throw 'Python 3.12 was not detected after installation. Reopen PowerShell and rerun.' }
} else { Write-Host 'PASS: Python 3.12 found.' -ForegroundColor Green }

# The pinned Windows Desktop CI uses Python 3.10 for its upstream prepare scripts.
if (-not (Test-PythonVersion '3.10')) {
    Install-WingetPackage 'Python.Python.3.10'
    if (-not (Test-PythonVersion '3.10')) { throw 'Python 3.10 was not detected after installation. Reopen PowerShell and rerun.' }
} else { Write-Host 'PASS: Python 3.10 found.' -ForegroundColor Green }

if (-not (Test-NodeForWeb)) {
    Install-WingetPackage 'OpenJS.NodeJS.LTS'
    if (-not (Test-NodeForWeb)) { throw 'A supported Node.js version (22.18+ or 24.11+) was not detected. Reopen PowerShell and rerun.' }
} else { Write-Host 'PASS: supported Node.js found.' -ForegroundColor Green }

if (-not (Test-Go125)) {
    Install-WingetPackage 'GoLang.Go'
    if (-not (Test-Go125)) { throw 'Go 1.25.0 or newer was not detected. Reopen PowerShell and rerun.' }
} else { Write-Host 'PASS: Go 1.25.0+ found.' -ForegroundColor Green }

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Install-WingetPackage 'Git.Git'
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Git was not detected after installation.' }
} else { Write-Host 'PASS: Git found.' -ForegroundColor Green }

# Java 17 is the pinned Android build runtime. Prefer the pinned JDK even if another Java is installed.
if (-not (Find-Jdk17)) {
    if (-not (Test-Java17)) { Install-WingetPackage 'EclipseAdoptium.Temurin.17.JDK' }
}
$javaHome = Find-Jdk17
if ($javaHome) {
    $env:JAVA_HOME = $javaHome
    $env:Path = "$(Join-Path $javaHome 'bin');$env:Path"
    [Environment]::SetEnvironmentVariable('JAVA_HOME', $javaHome, 'User')
}
if (-not (Test-Java17)) { throw 'JDK 17 was not detected. Reopen PowerShell and rerun.' }
Write-Host 'PASS: JDK 17 configured.' -ForegroundColor Green

if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
    Install-WingetPackage 'GitHub.cli'
}
if (-not (Get-Command rg -ErrorAction SilentlyContinue)) {
    Install-WingetPackage 'BurntSushi.ripgrep.MSVC'
}

# Editor-neutral package tools and static-analysis helpers.
$npm = Get-Command npm -ErrorAction SilentlyContinue
if (-not $npm) { throw 'npm is missing; reinstall Node.js LTS and rerun.' }
& $npm.Source install --global 'pnpm@11.16.0' 'ui-ux-pro-max-cli@latest'
if ($LASTEXITCODE -ne 0) { throw 'npm failed to install pnpm and UI UX Pro Max CLI.' }
Refresh-ProcessPath

$py = Get-Command py -ErrorAction SilentlyContinue
if ($py) {
    & $py.Source -3.12 -m pip install --user --upgrade ruff
    if ($LASTEXITCODE -ne 0) { throw 'Failed to install Ruff for Python linting.' }
}

$go = Get-Command go -ErrorAction SilentlyContinue
if ($go) {
    & $go.Source install github.com/golangci/golangci-lint/cmd/golangci-lint@latest
    if ($LASTEXITCODE -ne 0) { throw 'Failed to install golangci-lint.' }
}

if (-not $SkipDesktop) {
    if (-not (Find-VcVars64)) {
        $vsOverride = '--wait --quiet --norestart --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended'
        Install-WingetPackage 'Microsoft.VisualStudio.2022.BuildTools' $vsOverride
    }
    if (-not (Find-VcVars64)) {
        throw 'Visual Studio 2022 C++ Build Tools were not detected. Reopen PowerShell or run Visual Studio Installer to finish the installation.'
    }

    if (-not (Get-Command cmake -ErrorAction SilentlyContinue)) {
        Install-WingetPackage 'Kitware.CMake'
    }
    if (-not (Get-Command ninja -ErrorAction SilentlyContinue)) {
        Install-WingetPackage 'Ninja-build.Ninja'
    }

    if (-not (Get-Command rustup -ErrorAction SilentlyContinue)) {
        Install-WingetPackage 'Rustlang.Rustup'
    }
    $rustup = Get-Command rustup -ErrorAction SilentlyContinue
    if ($rustup) {
        & $rustup.Source toolchain install stable-x86_64-pc-windows-msvc
        if ($LASTEXITCODE -ne 0) { throw 'Rust stable MSVC toolchain installation failed.' }
        & $rustup.Source default stable-x86_64-pc-windows-msvc
        if ($LASTEXITCODE -ne 0) { throw 'Could not set the Rust MSVC toolchain as the default.' }
    }
    Write-Host 'PASS: Visual Studio C++ Build Tools, CMake/Ninja and Rust toolchain configured.' -ForegroundColor Green
}

if (-not $SkipAndroid) {
    if (-not (Get-Command studio64 -ErrorAction SilentlyContinue) -and
        -not (Test-Path (Join-Path $env:ProgramFiles 'Android\Android Studio\bin\studio64.exe')) -and
        -not (Test-Path (Join-Path $env:LOCALAPPDATA 'Programs\Android Studio\bin\studio64.exe'))) {
        Install-WingetPackage 'Google.AndroidStudio'
    }

    $sdkRoot = if ($env:ANDROID_HOME) { $env:ANDROID_HOME } else { Join-Path $env:LOCALAPPDATA 'Android\Sdk' }
    [Environment]::SetEnvironmentVariable('ANDROID_HOME', $sdkRoot, 'User')
    [Environment]::SetEnvironmentVariable('ANDROID_SDK_ROOT', $sdkRoot, 'User')
    $env:ANDROID_HOME = $sdkRoot
    $env:ANDROID_SDK_ROOT = $sdkRoot

    $sdkManager = Find-SdkManager $sdkRoot
    if ($sdkManager) {
        Write-Host 'Accepting Android SDK licenses...' -ForegroundColor Cyan
        $licenseAnswers = 1..100 | ForEach-Object { 'y' }
        $licenseAnswers | & $sdkManager "--sdk_root=$sdkRoot" --licenses
        if ($LASTEXITCODE -ne 0) { throw 'Android SDK license acceptance failed.' }

        Write-Host 'Installing pinned Android SDK/NDK/CMake packages...' -ForegroundColor Cyan
        $sdkArgs = @(
            "--sdk_root=$sdkRoot", '--install',
            'platform-tools', 'platforms;android-36', 'build-tools;36.0.0',
            'ndk;28.2.13676358', 'cmake;3.22.1'
        )
        & $sdkManager @sdkArgs
        if ($LASTEXITCODE -ne 0) { throw 'Android SDK/NDK package installation failed.' }

        $platformTools = Join-Path $sdkRoot 'platform-tools'
        if (Test-Path $platformTools) {
            $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
            if ($userPath -notlike "*$platformTools*") {
                [Environment]::SetEnvironmentVariable('Path', "$userPath;$platformTools", 'User')
            }
        }
        Write-Host 'PASS: Android SDK, NDK 28.2 and CMake packages installed.' -ForegroundColor Green
    } else {
        Write-Warning 'Android Studio is installed, but sdkmanager is not ready yet. Complete Android Studio Setup Wizard / SDK Manager once, then rerun this script to install API 36, NDK 28.2.13676358 and CMake 3.22.1.'
    }
}

# Install the official Codex-compatible workspace skill.
Refresh-ProcessPath
$uipro = Get-Command uipro -ErrorAction SilentlyContinue
if (-not $uipro) { throw 'The uipro CLI was not found after npm installation.' }
Push-Location $repoRoot
try {
    & $uipro.Source init --ai codex --force
    if ($LASTEXITCODE -ne 0) { throw 'UI UX Pro Max Codex workspace installation failed.' }
} finally {
    Pop-Location
}

# Add common user-level language tool paths without replacing existing PATH entries.
$goBin = Join-Path $env:USERPROFILE 'go\bin'
$cargoBin = Join-Path $env:USERPROFILE '.cargo\bin'
foreach ($path in @($goBin, $cargoBin)) {
    if (Test-Path $path) {
        $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
        if ($userPath -notlike "*$path*") {
            [Environment]::SetEnvironmentVariable('Path', "$userPath;$path", 'User')
        }
    }
}

Write-Host ''
Write-Host 'AstralGram Windows developer toolchain provisioning finished.' -ForegroundColor Green
Write-Host 'Installed/checked: Git, Python 3.12, Node.js, pnpm, Go 1.25+, JDK 17, Ruff, golangci-lint, UI UX Pro Max.'
if (-not $SkipDesktop) { Write-Host 'Desktop: VS 2022 C++ Build Tools, CMake, Ninja, Rust stable (Qt/libs are provisioned by the upstream build script).' }
if (-not $SkipAndroid) { Write-Host 'Android: Android Studio and pinned SDK/NDK if sdkmanager was available.' }
Write-Host 'iOS/Xcode is macOS-only and is built by the repository macOS GitHub Actions runner.'
Write-Host 'Open a new PowerShell window so updated PATH/JAVA_HOME/Android SDK settings are loaded.'
