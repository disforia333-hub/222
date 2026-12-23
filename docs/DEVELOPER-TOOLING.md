# AstralGram developer tooling

## Windows workstation setup

The one-command setup provisions the real project toolchains:

```powershell
git fetch origin chore/install-ui-ux-pro-max
git switch chore/install-ui-ux-pro-max
git submodule update --init --recursive
powershell -ExecutionPolicy Bypass -File .\scripts\Install-AstralGram-DevTools.ps1
```

The installer uses Windows Package Manager (winget) for missing packages and checks for supported versions. By default it installs:

| Tool | Purpose |
|---|---|
| Git | Repository and submodule management |
| GitHub CLI (`gh`) | Remote repository, issue and CI workflows |
| ripgrep (`rg`) | Fast code search across platform source trees |
| Python 3.12 | Project scripts, Ruff and UI UX Pro Max search |
| Python 3.10 | Pinned Windows Desktop source preparation scripts |
| Node.js (22.18+ or 24.11+) | Web client and CLI |
| pnpm 11.16.0 | Pinned Web package manager |
| Go 1.25.0+ | OpenGram server and exporter |
| JDK 17 | Android Gradle builds |
| Ruff | Python linting |
| golangci-lint | Go static analysis |
| UI UX Pro Max CLI | Codex-compatible workspace skill |
| Visual Studio 2022 C++ Build Tools | Windows Desktop MSVC build |
| CMake and Ninja | Native build tooling |
| Rust stable MSVC | Wallet-engine/native dependencies |
| Android Studio + Android SDK | Android IDE and SDK manager |
| Android API 36 / Build Tools 36.0.0 | Android compile target |
| Android NDK 28.2.13676358 / CMake 3.22.1 | Android native toolchain |

The Android SDK packages are installed automatically when Android Studio's `sdkmanager` is available. If Android Studio first-run setup has not completed yet, finish its SDK Manager setup once and rerun the installer.

Optional profile switches:
- `-SkipAndroid` skips Android Studio and SDK packages.
- `-SkipDesktop` skips Visual Studio, CMake/Ninja and Rust.
- `-ValidateOnly` checks the installer script and pinned UI UX Pro Max source without installing packages.

The upstream Windows Desktop preparation script downloads its Qt and third-party libraries on first build; the installer does not duplicate that process.

## Remote development

Open the repository in GitHub Codespaces or VS Code Dev Containers to use the Linux toolchain declared in `.devcontainer/devcontainer.json`. It provisions Python 3.12, Node.js, Go 1.25.0, Java 17 and Rust, then installs pnpm and UI UX Pro Max CLI.

The Linux remote environment can build/test Go, Web and Android when the Android SDK is added to that environment. It cannot build iOS (Xcode requires macOS) or Windows Desktop (MSVC/Windows SDK required).

## CI toolchains and existing platform builds

GitHub Actions already provides native runners for each platform:
- Ubuntu: OpenGram Go server/exporter and Web TypeScript/Vite build.
- Ubuntu: Android Gradle build with Java 17, Android API 36, NDK 28.2.13676358 and CMake 3.22.1.
- macOS: iOS Simulator build with Xcode.
- Windows: OpenGram Desktop MSVC release build.

The workflows cache Go modules, pnpm packages, Android Gradle and the iOS Bazel cache to reduce repeat build time. Platform builds are compile gates; they do not prove phone login, messaging, payments, gifts, push, or TON production readiness.

## iOS limitation

Xcode, iOS Simulator runtimes and Apple signing tools cannot be installed on Windows. The repository's macOS GitHub Actions workflow is the remote build environment for iOS Simulator. Physical-device IPA signing still requires the operator's Apple Developer account, certificates and provisioning profiles.

## Secrets and safety

Never place API hashes, SMS credentials, signing keys, wallet seeds or deployment secrets in source files or committed configuration. Use local environment variables or GitHub Actions secrets. Compile-only defaults are intentionally unable to authenticate to a real server.
