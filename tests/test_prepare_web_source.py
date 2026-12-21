from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare-web-source.py"
SPEC = importlib.util.spec_from_file_location("prepare_web_source", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class PrepareWebSourceTests(unittest.TestCase):
    def make_tree(self, root: Path) -> None:
        files = {
            "src/config/app.ts": (
                "const App = { id: +import.meta.env.VITE_API_ID, hash: import.meta.env.VITE_API_HASH };\n"
                "export function getAppVersionText() { return `Telegram Web${App.suffix} ${App.version} (${App.build})`; }\n"
                "if(App.isMainDomain) {\n"
                "  App.id = 2496;\n"
                "  App.hash = '8da85b0d5bfe62527e5b244c209159c3';\n"
                "  App.pushServerKey = 'BHEbKOXt-GD8MCTTYiAYT3I5R4MB0epIE7Tbbymj1uR0xJRE_7m27eXTVAC_P19TeZnO9413lRz-0oZ87JRPKPM';\n"
                "}\n\n"
            ),
            "src/lib/mtproto/dcConfigurator.ts": (
                "  const path = connectionType !== 'client' ? 'apiws' + TEST_SUFFIX + (premium ? PREMIUM_SUFFIX : '') : ('apiws' + TEST_SUFFIX);\n"
                "  const chosenServer = `wss://${App.suffix.toLowerCase()}ws${dcId}${suffix}.web.telegram.org/${path}`;\n"
                "  const chosenServer = 'https://dc.example';\n"
            ),
            "src/lib/accounts/authKeyFingerprint.ts": (
                "// free of imports: the preview's Vite config seeds a session with it too (vite.preview.config.ts)\n\n"
                "/** The DC whose auth key an account's state is kept under: a new key there drops the state */\n"
                "export const BASE_DC_ID = 2;"
            ),
            "vite.config.ts": (
                "title: 'Telegram Web',\n"
                "description: 'Telegram is a cloud-based mobile and desktop messaging app with a focus on security and speed.',\n"
                "url: 'https://web.telegram.org/k/',\n"
                "origin: 'https://web.telegram.org/'\n"
            ),
            "index.html": (
                "Please update your browser, or use the Telegram app.\n"
                '<a href="https://telegram.org/apps">Get the Telegram app</a>\n'
            ),
        }
        for rel, content in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def test_prepares_web_identity_and_open_gram_transport(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_tree(root)
            MODULE.prepare(root)

            app = (root / "src/config/app.ts").read_text()
            self.assertIn("AstralGram Web", app)
            self.assertNotIn("2496", app)
            self.assertNotIn("8da85b0d5bfe62527e5b244c209159c3", app)
            self.assertNotIn("BHEbKOXt", app)

            dc = (root / "src/lib/mtproto/dcConfigurator.ts").read_text()
            self.assertIn("VITE_MTPROTO_WS_URL", dc)
            self.assertIn("/apiws", dc)
            self.assertIn("requires VITE_MTPROTO_WS_URL", dc)
            self.assertLess(dc.index("requires VITE_MTPROTO_WS_URL"), dc.index("web.telegram.org"))  # guard runs before upstream fallback

            auth = (root / "src/lib/accounts/authKeyFingerprint.ts").read_text()
            self.assertIn("VITE_MTPROTO_DC_ID", auth)
            self.assertIn("TrueDcId", auth)

            vite = (root / "vite.config.ts").read_text()
            self.assertIn("AstralGram Web", vite)
            self.assertNotIn("web.telegram.org", vite)

            index = (root / "index.html").read_text()
            self.assertIn("use AstralGram", index)
            self.assertNotIn("telegram.org/apps", index)

            env = (root / ".env.local").read_text()
            self.assertIn("VITE_API_ID=0", env)
            self.assertIn("VITE_MTPROTO_WS_URL=ws://127.0.0.1:2398", env)
            self.assertIn("VITE_MTPROTO_DC_ID=2", env)


if __name__ == "__main__":
    unittest.main()
