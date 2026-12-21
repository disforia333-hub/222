from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare-ios-source.py"
SPEC = importlib.util.spec_from_file_location("prepare_ios_source", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class PrepareIOSSourceTests(unittest.TestCase):
    def make_tree(self, root: Path) -> None:
        files = {
            "build-system/template_minimal_development_configuration.json": json.dumps({
                "bundle_id": "org.placeholder.Telegram",
                "api_id": "123",
                "api_hash": "0123456789abcdef0123456789abcdef",
                "team_id": "ABCDE12345",
                "is_internal_build": "true",
                "is_appstore_build": "false",
                "appstore_id": "0",
                "app_specific_url_scheme": "tg",
                "premium_iap_product_id": "",
                "enable_siri": False,
                "enable_icloud": False,
            }),
            "submodules/TelegramCore/Sources/Network/Network.swift": (
                "            apiEnvironment.apiId = arguments.apiId\n"
                "            apiEnvironment.langPack = arguments.languagesCategory\n"
            ),
            "Telegram/Telegram-iOS/Info.plist": (
                "<key>CFBundleDisplayName</key>\n"
                "<string>${APP_NAME}</string>\n"
                "<key>CFBundleURLSchemes</key>\n"
                "<array>\n<string>telegram</string>\n</array>\n"
                "<array>\n<string>tg</string>\n<string>$(APP_SPECIFIC_URL_SCHEME)</string>\n</array>\n"
            ),
        }
        for rel, content in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def test_prepares_ios_identity_and_fail_closed_open_gram_routes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_tree(root)
            with patch.dict("os.environ", {}, clear=True):
                config_path = MODULE.prepare(root)

            config = json.loads(config_path.read_text())
            self.assertEqual(config["bundle_id"], "org.astralgram.ios")
            self.assertEqual(config["api_id"], "0")
            self.assertEqual(config["api_hash"], "")
            self.assertEqual(config["team_id"], "")
            self.assertEqual(config["app_specific_url_scheme"], "astralgram")

            network = (root / "submodules/TelegramCore/Sources/Network/Network.swift").read_text()
            self.assertIn('ip: "0.0.0.0"', network)
            self.assertIn("port: 2398", network)
            self.assertIn("datacenterAddressOverrides", network)
            self.assertEqual(network.count("NSNumber(value:"), 5)

            info = (root / "Telegram/Telegram-iOS/Info.plist").read_text()
            self.assertIn("<string>AstralGram</string>", info)
            self.assertIn("<string>astralgram</string>", info)
            self.assertNotIn("<string>telegram</string>", info)
            self.assertNotIn("<string>tg</string>", info)

    def test_rejects_non_numeric_server_address(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_tree(root)
            with patch.dict("os.environ", {"ASTRALGRAM_SERVER_IP": "mtproto.example.com"}, clear=True):
                with self.assertRaisesRegex(RuntimeError, "numeric IPv4 or IPv6"):
                    MODULE.prepare(root)


if __name__ == "__main__":
    unittest.main()
