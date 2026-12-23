# AstralGram developer tooling

This repository now pins the upstream UI UX Pro Max design-intelligence skill as a Git submodule:

- Upstream: https://github.com/nextlevelbuilder/ui-ux-pro-max-skill
- Pinned revision: `da1055ec70df4e4945eb4250e13aeacc01411ae7`
- License: upstream MIT license (see the submodule's `LICENSE` file)
- Local agent entry point: `.agents/skills/ui-ux-pro-max/SKILL.md`
- Engineering workflow: `.agents/skills/astralgram-engineering/SKILL.md`

## Clone/update
Clone with submodules:

```powershell
git clone --branch chore/install-ui-ux-pro-max --recurse-submodules https://github.com/disforia333-hub/222.git AstralGram
cd AstralGram
```

For an existing checkout:

```powershell
git submodule update --init --recursive
```

## One-command local setup (Windows)
Run from the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Install-AstralGram-DevTools.ps1
```

The script checks for Python 3 and Node.js/npm. If missing, it can install the supported tooling through Windows Package Manager (winget), then invokes the official `ui-ux-pro-max-cli` to install the Codex-compatible workspace skill. It does not install every platform SDK, change system security policy, or alter global application configuration beyond installing missing runtimes when winget is used.

To validate paths and script syntax without installing anything:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Install-AstralGram-DevTools.ps1 -ValidateOnly
```

## Other engineering capabilities
- `AGENTS.md` provides repository-wide rules for coding agents.
- `.agents/skills/astralgram-engineering/SKILL.md` covers debugging, test discipline, cross-platform integration, dependency restraint, and measured performance optimization.
- Ponytail/code-simplification is available in the connected assistant environment and is recommended for reducing unnecessary complexity without changing behavior.
- GitHub Actions continues to provide CI; the new agent-tooling workflow verifies the pinned skill and its search data.

## Scope and limitations
This commits the tooling configuration to the AstralGram GitHub branch. It does not remotely execute installers on a personal Windows PC. The Windows setup command must be run in the user's checkout, because this chat has no access to that machine. iOS/Xcode, Android SDK/NDK, Qt/MSVC and Go toolchains are platform-specific and are not installed blindly by this script.
