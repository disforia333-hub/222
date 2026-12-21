#!/usr/bin/env python3
"""Apply AstralGram identity and credential-safety settings to pinned Telegram Android source."""
from __future__ import annotations
import argparse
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
    def update_props(text: str) -> str:
        text = replace_once(text, "APP_VERSION_CODE=7421", "APP_VERSION_CODE=1", "Android version code")
        text = replace_once(text, "APP_VERSION_NAME=13.4.6", "APP_VERSION_NAME=0.1.0", "Android version name")
        text = replace_once(text, "APP_PACKAGE=org.telegram.messenger", "APP_PACKAGE=org.astralgram.android", "Android application ID")
        text = re.sub(r"^RELEASE_KEY_(?:PASSWORD|ALIAS)=.*\n", "", text, flags=re.M)
        text = re.sub(r"^RELEASE_STORE_PASSWORD=.*\n", "", text, flags=re.M)
        if "ASTRALGRAM_API_ID=" not in text:
            text += "\n# Optional: set only in CI secrets or ~/.gradle/gradle.properties.\n"
            text += "ASTRALGRAM_API_ID=0\nASTRALGRAM_API_HASH=\n"
        return text
    edit(root / "gradle.properties", update_props, "Android package/version and signing-secret cleanup")

    def update_library(text: str) -> str:
        declaration = """def astralgramApiId = (project.findProperty('ASTRALGRAM_API_ID') ?: System.getenv('ASTRALGRAM_API_ID') ?: '0').toString()
def astralgramApiHash = (project.findProperty('ASTRALGRAM_API_HASH') ?: System.getenv('ASTRALGRAM_API_HASH') ?: '').toString()
if (!(astralgramApiId ==~ /[0-9]+/)) {
    throw new GradleException('ASTRALGRAM_API_ID must be a positive integer')
}
if (astralgramApiId != '0' && !(astralgramApiHash ==~ /(?i)[0-9a-f]{32}/)) {
    throw new GradleException('Set ASTRALGRAM_API_HASH to the 32-character hash for your own Telegram API application')
}
if (astralgramApiId == '0' && !astralgramApiHash.isEmpty()) {
    throw new GradleException('ASTRALGRAM_API_HASH cannot be set while ASTRALGRAM_API_ID is 0')
}
def astralgramApiHashEscaped = astralgramApiHash.replace('\\\\', '\\\\\\\\').replace('"', '\\\\"')

"""
        text = replace_once(text, "android {\n", declaration + "android {\n", "Android Gradle API configuration")
        text = replace_once(
            text,
            "    defaultConfig {\n        minSdk 23",
            '    defaultConfig {\n        buildConfigField "int", "ASTRALGRAM_API_ID", astralgramApiId\n        buildConfigField "String", "ASTRALGRAM_API_HASH", ""\${astralgramApiHashEscaped}""\n        minSdk 23',
            "Android BuildConfig API credentials",
        )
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
        text = re.sub(r'public static String SAFETYNET_KEY = "[^"]*";', 'public static String SAFETYNET_KEY = "";', text, count=1)
        text = re.sub(r'public static String PLAYSTORE_APP_URL = "[^"]*";', 'public static String PLAYSTORE_APP_URL = "";', text, count=1)
        text = re.sub(r'public static String GOOGLE_AUTH_CLIENT_ID = "[^"]*";', 'public static String GOOGLE_AUTH_CLIENT_ID = "";', text, count=1)
        text = re.sub(r'public static String HUAWEI_APP_ID = "[^"]*";', 'public static String HUAWEI_APP_ID = "";', text, count=1)
        text = replace_once(text, "public static boolean SUPPORTS_PASSKEYS = true;", "public static boolean SUPPORTS_PASSKEYS = false;", "Disable official-app-only passkeys")
        return replace_once(text, "public static boolean SUPPORTS_FPNV = true;", "public static boolean SUPPORTS_FPNV = false;", "Disable official-app-only phone verification")
    edit(root / "TMessagesProj/src/main/java/org/telegram/messenger/BuildVars.java", update_build_vars, "Remove Telegram API and identity credentials")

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
