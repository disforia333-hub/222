#!/usr/bin/env python3
"""Validate the pinned Telegram gift asset catalog before AstralGram imports it.

This validates catalog integrity and referenced files only. It does not assert
that the upstream assets are official, that a gift is owned, or that an NFT is
held/transferred on-chain.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

SHORT_NAME = re.compile(r"^[a-z0-9_]+$")
ID_FIELDS = {
    "upgraded": "regular_id",
    "unupgraded": "id",
    "regular_gifts": "id",
}


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: validate-gift-catalog.py <gift-assets-repository>", file=sys.stderr)
        return 2

    root = Path(sys.argv[1]).resolve()
    catalog_path = root / "Gifts_Details.json"
    if not catalog_path.is_file():
        print(f"ERROR: catalog not found: {catalog_path}", file=sys.stderr)
        return 1

    try:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot parse catalog: {exc}", file=sys.stderr)
        return 1

    errors: list[str] = []
    warnings: list[str] = []
    totals: Counter[str] = Counter()
    seen_ids: dict[str, dict[str, str]] = {}
    seen_names: dict[str, dict[str, str]] = {}

    for category, id_field in ID_FIELDS.items():
        entries = catalog.get(category, [])
        if not isinstance(entries, list):
            errors.append(f"{category}: expected an array")
            continue

        totals[category] = len(entries)
        category_ids: dict[str, str] = {}
        category_names: dict[str, str] = {}
        seen_ids[category] = category_ids
        seen_names[category] = category_names
        for index, entry in enumerate(entries):
            label = f"{category}[{index}]"
            if not isinstance(entry, dict):
                errors.append(f"{label}: expected an object")
                continue

            name = entry.get("short_name")
            gift_id = entry.get(id_field)
            if not isinstance(name, str) or not SHORT_NAME.fullmatch(name):
                errors.append(f"{label}: invalid short_name {name!r}")
            else:
                previous = category_names.get(name)
                if previous:
                    errors.append(f"{label}: duplicate short_name {name!r} in {category} (also {previous})")
                else:
                    category_names[name] = label

            if not isinstance(gift_id, str) or not gift_id.isdigit():
                errors.append(f"{label}: {id_field} must be a decimal string")
            else:
                previous = category_ids.get(gift_id)
                if previous:
                    errors.append(f"{label}: duplicate gift ID {gift_id} in {category} (also {previous})")
                else:
                    category_ids[gift_id] = label

            if category == "upgraded":
                model_ref = entry.get("models")
                if not isinstance(model_ref, str) or not model_ref:
                    errors.append(f"{label}: upgraded gift has no models path")
                else:
                    model_path = (root / model_ref).resolve()
                    if root not in model_path.parents or not model_path.is_file():
                        errors.append(f"{label}: missing or unsafe models path {model_ref!r}")

            if category in ("upgraded", "unupgraded") and isinstance(name, str) and SHORT_NAME.fullmatch(name):
                for folder, suffix in (("webp/by_name", ".webp"), ("tgs/by_name", ".tgs")):
                    asset = root / folder / f"{name}{suffix}"
                    if not asset.is_file():
                        warnings.append(f"{label}: missing {folder}/{name}{suffix}")

    if not totals["upgraded"]:
        errors.append("catalog contains no upgraded gifts")
    if not totals["unupgraded"]:
        warnings.append("catalog contains no unupgraded gifts")

    print("Gift catalog validation")
    for category in ID_FIELDS:
        print(f"  {category}: {totals[category]}")
    print("  per-category unique IDs: " + ", ".join(f"{key}={len(value)}" for key, value in seen_ids.items()))
    print("  per-category unique short names: " + ", ".join(f"{key}={len(value)}" for key, value in seen_names.items()))
    print(f"  warnings: {len(warnings)}")
    print(f"  errors: {len(errors)}")

    for warning in warnings[:100]:
        print(f"WARNING: {warning}")
    if len(warnings) > 100:
        print(f"WARNING: ... {len(warnings) - 100} more asset warnings")

    for error in errors:
        print(f"ERROR: {error}")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
