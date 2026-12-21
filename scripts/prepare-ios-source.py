#!/usr/bin/env python3
"""Prepare pinned Telegram iOS source for an AstralGram simulator build."""
from __future__ import annotations
import argparse
import ipaddress
import json
import os
from pathlib import Path
import re
import sys


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one match, found {count}")
    return text.replace(old, new, 1)


def prepare(root: Path) -> Path:
    template_path = root / "build-system/template_minimal_development_configuration.json"
    if not template_path.is_file():
        raise RuntimeError(f"missing iOS build configuration template: {template_path}")
    config = json.loads(template_path.read_text(encoding="utf-8"))

    api_id = os.getenv("ASTRALGRAM_API_ID", "0").strip()
    api_hash = os.getenv("ASTRALGRAM_API_HASH", "").strip()
    if not re.fullmatch(r"[0-9]+", api_id):
        raise RuntimeError("ASTRALGRAM_API_ID must be numeric")
    if api_id != "0" and not re.fullmatch(r"[0-9a-fA-F]{32}", api_hash):
        raise RuntimeError("ASTRALGRAM_API_HASH must be a 32-character hexadecimal hash for a nonzero API ID")
    if api_id == "0" and api_hash:
        raise RuntimeError("ASTRALGRAM_API_HASH must be empty while ASTRALGRAM_API_ID is 0")

    bundle_id = os.getenv("ASTRALGRAM_IOS_BUNDLE_ID", "org.astralgram.ios").strip()
    if not re.fullmatch(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", bundle_id):
        raise RuntimeError("ASTRALGRAM_IOS_BUNDLE_ID must be a valid reverse-DNS bundle identifier")

    config.update({
        "bundle_id": bundle_id,
        "api_id": api_id,
        "api_hash": api_hash,
        "team_id": os.getenv("ASTRALGRAM_IOS_TEAM_ID", "").strip(),
        "is_internal_build": "true",
        "is_appstore_build": "false",
        "appstore_id": "0",
        "app_specific_url_scheme": "astralgram",
        "premium_iap_product_id": "",
        "enable_siri": False,
        "enable_icloud": False,
    })
    config_path = root / "build-system/astralgram-development-configuration.json"
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    print("prepared: AstralGram iOS bundle, URL scheme and API credentials")

    server_ip = os.getenv("ASTRALGRAM_SERVER_IP", "0.0.0.0").strip()
    try:
        ipaddress.ip_address(server_ip)
    except ValueError as exc:
        raise RuntimeError("ASTRALGRAM_SERVER_IP must be a numeric IPv4 or IPv6 address") from exc
    port_text = os.getenv("ASTRALGRAM_SERVER_PORT", "2398").strip()
    if not port_text.isdigit() or not (1 <= int(port_text) <= 65535):
        raise RuntimeError("ASTRALGRAM_SERVER_PORT must be between 1 and 65535")
    port = int(port_text)

    network = root / "submodules/TelegramCore/Sources/Network/Network.swift"
    if not network.is_file():
        raise RuntimeError(f"missing iOS Network.swift: {network}")
    text = network.read_text(encoding="utf-8")
    marker = "            apiEnvironment.apiId = arguments.apiId\n"
    snippet = f"""            apiEnvironment.apiId = arguments.apiId

            // AstralGram uses one physical OpenGram server for protocol DC IDs 1..5.
            // 0.0.0.0 is a compile-only fail-closed default; production builds must
            // provide ASTRALGRAM_SERVER_IP and ASTRALGRAM_SERVER_PORT at preparation time.
            let astralgramServerAddress = MTDatacenterAddress(
                ip: "{server_ip}",
                port: {port},
                preferForMedia: false,
                restrictToTcp: true,
                cdn: false,
                preferForProxy: false,
                secret: nil
            )
            apiEnvironment.datacenterAddressOverrides = [
                NSNumber(value: 1): [astralgramServerAddress],
                NSNumber(value: 2): [astralgramServerAddress],
                NSNumber(value: 3): [astralgramServerAddress],
                NSNumber(value: 4): [astralgramServerAddress],
                NSNumber(value: 5): [astralgramServerAddress]
            ]
"""
    text = replace_once(text, marker, snippet, "iOS OpenGram DC override")
    network.write_text(text, encoding="utf-8", newline="\n")
    print(f"prepared: OpenGram MTProto TCP endpoint {server_ip}:{port} for DC IDs 1-5")

    info = root / "Telegram/Telegram-iOS/Info.plist"
    if not info.is_file():
        raise RuntimeError(f"missing main iOS Info.plist: {info}")
    text = info.read_text(encoding="utf-8")
    app_name_token = "$" + "{APP_NAME}"
    text = replace_once(text, "<string>" + app_name_token + "</string>", "<string>AstralGram</string>", "iOS app display name")
    text = replace_once(text, "<string>telegram</string>", "<string>astralgram</string>", "iOS app URL scheme")
    text = replace_once(text, "<string>tg</string>\n", "", "Remove Telegram universal URL scheme")
    info.write_text(text, encoding="utf-8", newline="\n")
    for localized in (root / "Telegram/Telegram-iOS").glob("*.lproj/InfoPlist.strings"):
        localized_text = localized.read_text(encoding="utf-8")
        localized_text = localized_text.replace('CFBundleDisplayName = "Telegram";', 'CFBundleDisplayName = "AstralGram";')
        localized.write_text(localized_text, encoding="utf-8", newline="\n")
    print("prepared: iOS display name and AstralGram URL scheme")
    return config_path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("ios_root", type=Path)
    args = parser.parse_args()
    try:
        prepare(args.ios_root.resolve())
    except Exception as exc:
        print(f"iOS source preparation failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
