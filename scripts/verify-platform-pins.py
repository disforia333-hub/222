#!/usr/bin/env python3
"""Verify AstralGram upstream pins without cloning the large submodules."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / "integrations/platform-sources.lock.json").read_text(encoding="utf-8"))
gitmodules = (ROOT / ".gitmodules").read_text(encoding="utf-8")

errors = []
for key, item in manifest["sources"].items():
    target = item["target"]
    expected = item["commit"]
    url = item["repository"].removesuffix(".git")
    result = subprocess.run(
        ["git", "ls-tree", "HEAD", target],
        cwd=ROOT, text=True, capture_output=True, check=False,
    )
    if result.returncode:
        errors.append(f"{key}: git ls-tree failed: {result.stderr.strip()}")
        continue
    fields = result.stdout.strip().split()
    if len(fields) < 3 or fields[0] != "160000" or fields[1] != "commit":
        errors.append(f"{key}: {target} is not a git submodule gitlink")
        continue
    actual = fields[2]
    if actual != expected:
        errors.append(f"{key}: gitlink {actual} != manifest {expected}")
    if url not in gitmodules:
        errors.append(f"{key}: repository URL {url} missing from .gitmodules")

if errors:
    print("Platform pin verification FAILED:")
    print("\n".join(f"- {error}" for error in errors))
    sys.exit(1)
print(f"Verified {len(manifest['sources'])} pinned platform sources.")
