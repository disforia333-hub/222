import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate-gift-catalog.py"


class GiftCatalogValidatorTests(unittest.TestCase):
    def make_catalog(self, root: Path, *, duplicate_id: bool = False, unsafe_model: bool = False) -> None:
        (root / "models" / "rose").mkdir(parents=True)
        (root / "webp" / "by_name").mkdir(parents=True)
        (root / "tgs" / "by_name").mkdir(parents=True)
        (root / "models" / "rose" / "prices.json").write_text("{}", encoding="utf-8")
        (root / "webp" / "by_name" / "rose.webp").write_bytes(b"webp")
        (root / "tgs" / "by_name" / "rose.tgs").write_bytes(b"tgs")
        (root / "webp" / "by_name" / "bird.webp").write_bytes(b"webp")
        (root / "tgs" / "by_name" / "bird.tgs").write_bytes(b"tgs")
        catalog = {
            "upgraded": [{
                "full_name": "Rose", "short_name": "rose", "regular_id": "100",
                "models": "../outside.json" if unsafe_model else "models/rose/prices.json"
            }],
            "unupgraded": [{
                "full_name": "Bird", "short_name": "bird", "id": "200"
            }] + ([{
                "full_name": "Duplicate Bird", "short_name": "bird_copy", "id": "200"
            }] if duplicate_id else []),
            "regular_gifts": []
        }
        (root / "Gifts_Details.json").write_text(json.dumps(catalog), encoding="utf-8")

    def run_validator(self, root: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(root)],
            check=False, capture_output=True, text=True,
        )

    def test_valid_catalog_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_catalog(root)
            result = self.run_validator(root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_duplicate_ids_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_catalog(root, duplicate_id=True)
            result = self.run_validator(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("duplicate gift ID", result.stdout)


    def test_same_short_name_across_lifecycle_categories_is_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_catalog(root)
            path = root / "Gifts_Details.json"
            catalog = json.loads(path.read_text(encoding="utf-8"))
            catalog["unupgraded"][0]["short_name"] = "rose"
            catalog["unupgraded"][0]["id"] = "300"
            path.write_text(json.dumps(catalog), encoding="utf-8")
            result = self.run_validator(root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_unsafe_model_path_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_catalog(root, unsafe_model=True)
            result = self.run_validator(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("missing or unsafe models path", result.stdout)


if __name__ == "__main__":
    unittest.main()
