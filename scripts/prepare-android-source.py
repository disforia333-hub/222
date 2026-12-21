#!/usr/bin/env python3
"""Apply AstralGram identity and credential-safety settings to pinned Telegram Android source."""
from __future__ import annotations
import argparse
import ipaddress
import os
from pathlib import Path
import re
import sys

def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one match, found {count}")
    return text.replace(old, new, 1)

def remove_braced_block(text: str, token: str, label: str) -> str:
    start = text.find(token)
    if start < 0:
        raise RuntimeError(f"{label}: block {token!r} not found")
    brace = text.find("{", start)
    if brace < 0:
        raise RuntimeError(f"{label}: opening brace not found")
    depth, quote, escaped = 0, None, False
    for i in range(brace, len(text)):
        ch = text[i]
        if quote:
            if escaped: escaped = False
            elif ch == "\\": escaped = True
            elif ch == quote: quote = None
            continue
        if ch in ("'", '"'): quote = ch
        elif ch == "{": depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                if end < len(text) and text[end] == "\n": end += 1
                return text[:start] + text[end:]
    raise RuntimeError(f"{label}: unterminated block")

def edit(path: Path, transform, label: str) -> None:
    if not path.is_file(): raise RuntimeError(f"required source file missing: {path}")
    before = path.read_text(encoding="utf-8")
    after = transform(before)
    if before != after: path.write_text(after, encoding="utf-8", newline="\n")
    print(f"prepared: {label}")

def prepare(root: Path) -> None:
    server_ip = os.getenv("ASTRALGRAM_SERVER_IP", "0.0.0.0").strip()
    try:
        ipaddress.ip_address(server_ip)
    except ValueError as exc:
        raise RuntimeError("ASTRALGRAM_SERVER_IP must be a numeric IPv4 or IPv6 address") from exc
    server_port = os.getenv("ASTRALGRAM_SERVER_PORT", "2398").strip()
    if not server_port.isdigit() or not (1 <= int(server_port) <= 65535):
        raise RuntimeError("ASTRALGRAM_SERVER_PORT must be between 1 and 65535")

    def update_props(text: str) -> str:
        text = replace_once(text, "APP_VERSION_CODE=7421", "APP_VERSION_CODE=1", "Android version code")
        text = replace_once(text, "APP_VERSION_NAME=13.4.6", "APP_VERSION_NAME=0.1.0", "Android version name")
        text = replace_once(text, "APP_PACKAGE=org.telegram.messenger", "APP_PACKAGE=org.astralgram.android", "Android application ID")
        if "ASTRALGRAM_API_ID=" not in text:
            text += "\n# Optional: set only in CI secrets or ~/.gradle/gradle.properties.\n"
            text += "ASTRALGRAM_API_ID=0\nASTRALGRAM_API_HASH=\n"
        if "ASTRALGRAM_SERVER_IP=" not in text:
            text += "ASTRALGRAM_SERVER_IP=0.0.0.0\nASTRALGRAM_SERVER_PORT=2398\n"
        return text
    edit(root / "gradle.properties", update_props, "Android package/version identity")

    def update_library(text: str) -> str:
        declaration = """def astralgramApiId = (System.getenv('ASTRALGRAM_API_ID') ?: project.findProperty('ASTRALGRAM_API_ID') ?: '0').toString()
def astralgramApiHash = (System.getenv('ASTRALGRAM_API_HASH') ?: project.findProperty('ASTRALGRAM_API_HASH') ?: '').toString()
def astralgramServerIp = (System.getenv('ASTRALGRAM_SERVER_IP') ?: project.findProperty('ASTRALGRAM_SERVER_IP') ?: '0.0.0.0').toString()
def astralgramServerPort = (System.getenv('ASTRALGRAM_SERVER_PORT') ?: project.findProperty('ASTRALGRAM_SERVER_PORT') ?: '2398').toString()
if (!(astralgramServerIp ==~ /[0-9a-fA-F:.]+/) || !(astralgramServerPort ==~ /[0-9]+/) || astralgramServerPort.toInteger() < 1 || astralgramServerPort.toInteger() > 65535) {
    throw new GradleException('ASTRALGRAM_SERVER_IP must be a numeric IP and ASTRALGRAM_SERVER_PORT must be 1..65535')
}
if (!(astralgramApiId ==~ /[0-9]+/)) {
    throw new GradleException('ASTRALGRAM_API_ID must be a positive integer')
}
if (astralgramApiId != '0' && !(astralgramApiHash ==~ /(?i)[0-9a-f]{32}/)) {
    throw new GradleException('Set ASTRALGRAM_API_HASH to the 32-character hash for your own Telegram API application')
}
if (astralgramApiId == '0' && !astralgramApiHash.isEmpty()) {
    throw new GradleException('ASTRALGRAM_API_HASH cannot be set while ASTRALGRAM_API_ID is 0')
}
"""
        text = replace_once(text, "android {\n", declaration + "android {\n", "Android Gradle API configuration")
        build_fields = """    defaultConfig {
        buildConfigField "int", "ASTRALGRAM_API_ID", astralgramApiId
        buildConfigField "String", "ASTRALGRAM_API_HASH", "\\"__API_HASH__\\""
        buildConfigField "String", "ASTRALGRAM_SERVER_IP", "\\"__SERVER_IP__\\""
        buildConfigField "int", "ASTRALGRAM_SERVER_PORT", astralgramServerPort
        minSdk 23""".replace("__API_HASH__", "$" + "{astralgramApiHash}").replace("__SERVER_IP__", "$" + "{astralgramServerIp}")
        text = replace_once(text, "    defaultConfig {\n        minSdk 23", build_fields, "Android BuildConfig API credentials")
        return replace_once(text, "apply plugin: 'com.google.gms.google-services'\n", "// Firebase/FCM is disabled until AstralGram supplies its own google-services.json.\n", "Android library Firebase config")

    edit(root / "TMessagesProj/build.gradle", update_library, "Android API credential injection and Firebase isolation")

    def update_app(text: str) -> str:
        text = remove_braced_block(text, "    signingConfigs {", "Android app signing")
        text = re.sub(r"^\s*signingConfig signingConfigs\.(?:debug|release)\s*\n", "", text, flags=re.M)
        return replace_once(text, "apply plugin: 'com.google.gms.google-services'\n", "// Firebase/FCM is disabled until AstralGram supplies its own google-services.json.\n", "Android app Firebase config")
    edit(root / "TMessagesProj_App/build.gradle", update_app, "Android build without upstream Telegram signing keystore")

    def update_build_vars(text: str) -> str:
        text = replace_once(text, "public static int APP_ID = 4;", "public static int APP_ID = BuildConfig.ASTRALGRAM_API_ID;", "Android API ID")
        text = replace_once(text, 'public static String APP_HASH = "014b35b6184100b085b0d0572f9b5103";', "public static String APP_HASH = BuildConfig.ASTRALGRAM_API_HASH;", "Android API hash")
        server_fields = "public static String APP_HASH = BuildConfig.ASTRALGRAM_API_HASH;" + "\n    public static String ASTRALGRAM_SERVER_IP = BuildConfig.ASTRALGRAM_SERVER_IP;" + "\n    public static int ASTRALGRAM_SERVER_PORT = BuildConfig.ASTRALGRAM_SERVER_PORT;"
        text = replace_once(text, "public static String APP_HASH = BuildConfig.ASTRALGRAM_API_HASH;", server_fields, "Android OpenGram server configuration")
        text = re.sub(r'public static String SAFETYNET_KEY = "[^"]*";', 'public static String SAFETYNET_KEY = "";', text, count=1)
        text = re.sub(r'public static String PLAYSTORE_APP_URL = "[^"]*";', 'public static String PLAYSTORE_APP_URL = "";', text, count=1)
        text = re.sub(r'public static String GOOGLE_AUTH_CLIENT_ID = "[^"]*";', 'public static String GOOGLE_AUTH_CLIENT_ID = "";', text, count=1)
        text = re.sub(r'public static String HUAWEI_APP_ID = "[^"]*";', 'public static String HUAWEI_APP_ID = "";', text, count=1)
        text = replace_once(text, "public static boolean SUPPORTS_PASSKEYS = true;", "public static boolean SUPPORTS_PASSKEYS = false;", "Disable official-app-only passkeys")
        return replace_once(text, "public static boolean SUPPORTS_FPNV = true;", "public static boolean SUPPORTS_FPNV = false;", "Disable official-app-only phone verification")
    edit(root / "TMessagesProj/src/main/java/org/telegram/messenger/BuildVars.java", update_build_vars, "Remove Telegram API and identity credentials")

    def update_connections(text: str) -> str:
        marker = "        native_init(currentAccount, version, layer, apiId, deviceModel, systemVersion, appVersion, langCode, systemLangCode, configPath, logPath, regId, cFingerprint, installer, packageId, timezoneOffset, userId, userPremium, enablePushConnection, ApplicationLoader.isNetworkOnline(), ApplicationLoader.getCurrentNetworkType(), SharedConfig.measureDevicePerformanceClass());\n        checkConnection();"
        replacement = marker.replace(
            "\n        checkConnection();",
            "\n        for (int dcId = 1; dcId <= 5; dcId++) {\n            native_applyDatacenterAddress(currentAccount, dcId, BuildVars.ASTRALGRAM_SERVER_IP, BuildVars.ASTRALGRAM_SERVER_PORT);\n        }\n        checkConnection();",
        )
        return replace_once(text, marker, replacement, "Android OpenGram DC routing")

    edit(root / "TMessagesProj/src/main/java/org/telegram/tgnet/ConnectionsManager.java", update_connections, "Route Android MTProto DCs to OpenGram")

    def update_strings(text: str) -> str:
        text = replace_once(text, '<string name="AppName">Telegram</string>', '<string name="AppName">AstralGram</string>', "Android app label")
        return replace_once(text, '<string name="AppNameBeta">Telegram Beta</string>', '<string name="AppNameBeta">AstralGram Beta</string>', "Android beta label")
    edit(root / "TMessagesProj/src/main/res/values/strings.xml", update_strings, "Android app branding")

    manifests = [
        root / "TMessagesProj/config/debug/AndroidManifest.xml",
        root / "TMessagesProj/config/release/AndroidManifest.xml",
        root / "TMessagesProj/config/release/AndroidManifest_SDK23.xml",
        root / "TMessagesProj/config/release/AndroidManifest_standalone.xml",
    ]
    for manifest in manifests:
        if manifest.exists():
            text = manifest.read_text(encoding="utf-8")
            text = re.sub(r"^.*com\.google\.android\.maps\.v2\.API_KEY.*\n", "", text, flags=re.M)
            manifest.write_text(text, encoding="utf-8", newline="\n")
            print(f"prepared: removed upstream Maps API key from {manifest.relative_to(root)}")

    for rel in [
        "TMessagesProj/google-services.json", "TMessagesProj_App/google-services.json",
        "TMessagesProj_AppHockeyApp/google-services.json", "TMessagesProj_AppHuawei/google-services.json",
        "TMessagesProj_AppStandalone/google-services.json",
    ]:
        path = root / rel
        if path.exists():
            path.unlink()
            print(f"prepared: removed upstream Firebase config {rel}")

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("android_root", type=Path)
    args = parser.parse_args()
    try: prepare(args.android_root.resolve())
    except Exception as exc:
        print(f"Android source preparation failed: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
