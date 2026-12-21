from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare-android-source.py"
SPEC = importlib.util.spec_from_file_location("prepare_android_source", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class PrepareAndroidSourceTests(unittest.TestCase):
    def make_tree(self, root: Path) -> None:
        files = {
            "gradle.properties": (
                "APP_VERSION_CODE=7421\nAPP_VERSION_NAME=13.4.6\n"
                "APP_PACKAGE=org.telegram.messenger\nIS_PRIVATE=false\n"
                "RELEASE_KEY_PASSWORD=android\nRELEASE_KEY_ALIAS=androidkey\n"
                "RELEASE_STORE_PASSWORD=android\n"
            ),
            "TMessagesProj/build.gradle": (
                "plugins { }\nandroid {\n    defaultConfig {\n        minSdk 23\n    }\n}\n"
                "apply plugin: 'com.google.gms.google-services'\n"
            ),
            "TMessagesProj_App/build.gradle": (
                "android {\n    signingConfigs {\n        debug { storeFile file('release.keystore') }\n"
                "        release { storeFile file('release.keystore') }\n    }\n"
                "    buildTypes {\n        debug {\n            signingConfig signingConfigs.debug\n        }\n"
                "        release {\n            signingConfig signingConfigs.release\n        }\n    }\n}\n"
                "apply plugin: 'com.google.gms.google-services'\n"
            ),
            "TMessagesProj/src/main/java/org/telegram/tgnet/ConnectionsManager.java": (
                "        native_init(currentAccount, version, layer, apiId, deviceModel, systemVersion, appVersion, langCode, systemLangCode, configPath, logPath, regId, cFingerprint, installer, packageId, timezoneOffset, userId, userPremium, enablePushConnection, ApplicationLoader.isNetworkOnline(), ApplicationLoader.getCurrentNetworkType(), SharedConfig.measureDevicePerformanceClass());\n"
                "        checkConnection();\n"
            ),
            "TMessagesProj/src/main/java/org/telegram/messenger/BuildVars.java": (
                "public static int APP_ID = 4;\n"
                'public static String APP_HASH = "014b35b6184100b085b0d0572f9b5103";\n'
                'public static String SAFETYNET_KEY = "test";\n'
                'public static String PLAYSTORE_APP_URL = "https://play.google.com/test";\n'
                'public static String GOOGLE_AUTH_CLIENT_ID = "test";\n'
                'public static String HUAWEI_APP_ID = "123";\n'
                "public static boolean SUPPORTS_PASSKEYS = true;\n"
                "public static boolean SUPPORTS_FPNV = true;\n"
            ),
            "TMessagesProj/src/main/res/values/strings.xml": (
                '<string name="AppName">Telegram</string>\n'
                '<string name="AppNameBeta">Telegram Beta</string>\n'
            ),
            "TMessagesProj/config/debug/AndroidManifest.xml": (
                '<meta-data android:name="com.google.android.maps.v2.API_KEY" android:value="AIza-test" />\n'
            ),
        }
        for rel, content in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        for rel in [
            "TMessagesProj/google-services.json",
            "TMessagesProj_App/google-services.json",
        ]:
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("{}", encoding="utf-8")

    def test_prepares_android_identity_without_upstream_credentials(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_tree(root)
            MODULE.prepare(root)

            props = (root / "gradle.properties").read_text()
            self.assertIn("APP_PACKAGE=org.astralgram.android", props)
            self.assertIn("ASTRALGRAM_API_ID=0", props)
            self.assertIn("ASTRALGRAM_SERVER_IP=0.0.0.0", props)
            self.assertIn("ASTRALGRAM_SERVER_PORT=2398", props)
            self.assertIn("RELEASE_STORE_PASSWORD=android", props)  # consumed only by upstream inactive variants

            library = (root / "TMessagesProj/build.gradle").read_text()
            self.assertIn('buildConfigField "int", "ASTRALGRAM_API_ID", astralgramApiId', library)
            self.assertIn('buildConfigField "String", "ASTRALGRAM_API_HASH"', library)
            self.assertIn('buildConfigField "String", "ASTRALGRAM_SERVER_IP"', library)
            self.assertNotIn("com.google.gms.google-services", library)

            app = (root / "TMessagesProj_App/build.gradle").read_text()
            self.assertNotIn("signingConfigs {", app)
            self.assertNotIn("signingConfig signingConfigs.", app)
            self.assertNotIn("com.google.gms.google-services", app)

            build_vars = (root / "TMessagesProj/src/main/java/org/telegram/messenger/BuildVars.java").read_text()
            self.assertIn("BuildConfig.ASTRALGRAM_API_ID", build_vars)
            self.assertIn("BuildConfig.ASTRALGRAM_API_HASH", build_vars)
            self.assertIn("ASTRALGRAM_SERVER_IP = BuildConfig.ASTRALGRAM_SERVER_IP", build_vars)
            self.assertIn("ASTRALGRAM_SERVER_PORT = BuildConfig.ASTRALGRAM_SERVER_PORT", build_vars)
            self.assertNotIn("014b35b6184100b085b0d0572f9b5103", build_vars)
            self.assertNotIn("AIza", build_vars)
            self.assertIn('SUPPORTS_PASSKEYS = false', build_vars)

            strings = (root / "TMessagesProj/src/main/res/values/strings.xml").read_text()
            self.assertIn('name="AppName">AstralGram<', strings)
            self.assertIn('name="AppNameBeta">AstralGram Beta<', strings)

            manifest = (root / "TMessagesProj/config/debug/AndroidManifest.xml").read_text()
            self.assertNotIn("AIza-test", manifest)
            connections = (root / "TMessagesProj/src/main/java/org/telegram/tgnet/ConnectionsManager.java").read_text()
            self.assertIn("native_applyDatacenterAddress(currentAccount, dcId, BuildVars.ASTRALGRAM_SERVER_IP, BuildVars.ASTRALGRAM_SERVER_PORT)", connections)
            self.assertIn("dcId <= 5", connections)
            self.assertFalse((root / "TMessagesProj/google-services.json").exists())
            self.assertFalse((root / "TMessagesProj_App/google-services.json").exists())


if __name__ == "__main__":
    unittest.main()
