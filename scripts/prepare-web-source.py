#!/usr/bin/env python3
"""Prepare the pinned Telegram Web K source for AstralGram/OpenGram."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys

def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one match, found {count}")
    return text.replace(old, new, 1)

def edit(path: Path, transform, label: str) -> None:
    if not path.is_file():
        raise RuntimeError(f"required source file missing: {path}")
    before = path.read_text(encoding="utf-8")
    after = transform(before)
    if before != after:
        path.write_text(after, encoding="utf-8", newline="\n")
    print(f"prepared: {label}")

def prepare(root: Path) -> None:
    app = root / "src/config/app.ts"
    def update_app(text: str) -> str:
        text = replace_once(text, "Telegram Web", "AstralGram Web", "Web app version branding")
        official = """if(App.isMainDomain) {
  App.id = 2496;
  App.hash = '8da85b0d5bfe62527e5b244c209159c3';
  App.pushServerKey = 'BHEbKOXt-GD8MCTTYiAYT3I5R4MB0epIE7Tbbymj1uR0xJRE_7m27eXTVAC_P19TeZnO9413lRz-0oZ87JRPKPM';
}

"""
        return replace_once(text, official, "", "Remove Telegram-owned web API and push credentials")
    edit(app, update_app, "Web app identity and API credential isolation")

    dc = root / "src/lib/mtproto/dcConfigurator.ts"
    def update_dc(text: str) -> str:
        insertion = """  const customBase = import.meta.env.VITE_MTPROTO_WS_URL;
  if(!customBase || !/^wss?:\\/\\//i.test(customBase)) {
    throw new Error('AstralGram requires VITE_MTPROTO_WS_URL (ws:// or wss://) for the OpenGram server.');
  }
  // OpenGram is one physical DC and intentionally aliases Telegram DC IDs 1..5.
  // Upload/download/client transports share its /apiws endpoint on the same origin.
  return customBase.replace(/\\/+$/, '') + '/' + path;
"""
        marker = "  const path = connectionType !== 'client' ? 'apiws' + TEST_SUFFIX + (premium ? PREMIUM_SUFFIX : '') : ('apiws' + TEST_SUFFIX);\n  const chosenServer = "
        return replace_once(text, marker, marker.replace("  const chosenServer = ", insertion + "  const chosenServer = "), "OpenGram WebSocket endpoint")
    edit(dc, update_dc, "Custom OpenGram WebSocket transport endpoint")

    auth = root / "src/lib/accounts/authKeyFingerprint.ts"
    def update_auth(text: str) -> str:
        old = "// free of imports: the preview's Vite config seeds a session with it too (vite.preview.config.ts)\n\n/** The DC whose auth key an account's state is kept under: a new key there drops the state */\nexport const BASE_DC_ID = 2;"
        new = """import type {TrueDcId} from '@types';

/** The DC whose auth key an account's state is kept under: a new key there drops the state. */
const configuredDcId = Number(import.meta.env.VITE_MTPROTO_DC_ID || 2);
export const BASE_DC_ID = (configuredDcId >= 1 && configuredDcId <= 5 ? configuredDcId : 2) as TrueDcId;"""
        return replace_once(text, old, new, "Configurable OpenGram base DC")
    edit(auth, update_auth, "Configurable base DC")

    vite = root / "vite.config.ts"
    def update_vite(text: str) -> str:
        text = replace_once(text, "title: 'Telegram Web',", "title: 'AstralGram Web',", "Vite page title")
        text = replace_once(
            text,
            "description: 'Telegram is a cloud-based mobile and desktop messaging app with a focus on security and speed.',",
            "description: 'AstralGram is a cloud messaging client connected to an OpenGram server.',",
            "Vite page description",
        )
        text = replace_once(text, "url: 'https://web.telegram.org/k/',", "url: process.env.VITE_PUBLIC_URL || 'http://localhost:8080/',", "Vite public URL")
        return replace_once(text, "origin: 'https://web.telegram.org/'", "origin: process.env.VITE_PUBLIC_URL || 'http://localhost:8080/'", "Vite public origin")
    edit(vite, update_vite, "Web page branding and public URL")

    index = root / "index.html"
    def update_index(text: str) -> str:
        text = replace_once(text, "Please update your browser, or use the Telegram app.", "Please update your browser to use AstralGram.", "Unsupported browser message")
        link = '<a href="https://telegram.org/apps">Get the Telegram app</a>'
        if link not in text:
            raise RuntimeError("Unsupported browser link: Telegram app link not found")
        return text.replace(link, '<a href="/">Return to AstralGram</a>')
    edit(index, update_index, "Web unsupported-browser branding")

    env = root / ".env.local"
    if not env.exists():
        env.write_text(
            "# Compile-only defaults. Supply your own API credentials and server URL for login.\n"
            "VITE_API_ID=0\n"
            "VITE_API_HASH=\n"
            "VITE_PUSH_SERVER_KEY=\n"
            "VITE_VERSION=0.1.0\n"
            "VITE_VERSION_FULL=0.1.0\n"
            "VITE_BUILD=1\n"
            "VITE_LANG_PACK_VERSION=1\n"
            "VITE_MTPROTO_DC_ID=2\n"
            "VITE_MTPROTO_WS_URL=ws://127.0.0.1:2398\n"
            "VITE_MTPROTO_HAS_WS=true\n"
            "VITE_MTPROTO_HAS_HTTP=\n"
            "VITE_MTPROTO_HTTP=\n"
            "VITE_MTPROTO_SW=\n",
            encoding="utf-8",
            newline="\n",
        )
        print("prepared: generated ignored .env.local with safe compile-only defaults")
    else:
        print("kept: existing .env.local (operator configuration)")

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("web_root", type=Path)
    args = parser.parse_args()
    try:
        prepare(args.web_root.resolve())
    except Exception as exc:
        print(f"Web source preparation failed: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
