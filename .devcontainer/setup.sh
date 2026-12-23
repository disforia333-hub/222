#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

npm install --global pnpm@11.16.0 ui-ux-pro-max-cli@latest

if [[ -d .git ]]; then
  git submodule update --init --depth 1 vendor/ui-ux-pro-max-skill
fi

if command -v uipro >/dev/null 2>&1; then
  uipro init --ai codex
fi

printf '\nAstralGram remote development environment is ready.\n'
printf 'Python: '; python3 --version
printf 'Node: '; node --version
printf 'pnpm: '; pnpm --version
printf 'Go: '; go version
printf 'Java: '; java -version 2>&1 | head -n 1
printf 'Rust: '; rustc --version
