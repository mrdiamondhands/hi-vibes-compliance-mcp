#!/usr/bin/env python3
"""Check package versions. server.json may stay on the hosted 0.5.0 version."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOSTED_VERSION = "0.5.0"


def pyproject_version() -> str:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    in_project = False
    for line in text.splitlines():
        if line.strip() == "[project]":
            in_project = True
            continue
        if in_project and line.startswith("["):
            break
        if in_project:
            match = re.match(r'version\s*=\s*"([^"]+)"', line.strip())
            if match:
                return match.group(1)
    raise SystemExit("pyproject.toml is missing [project] version")


def main() -> int:
    pkg = pyproject_version()
    init_text = (ROOT / "src" / "hi_vibes_compliance_mcp" / "__init__.py").read_text(encoding="utf-8")
    init_match = re.search(r'__version__\s*=\s*"([^"]+)"', init_text)
    server_text = (ROOT / "src" / "hi_vibes_compliance_mcp" / "server.py").read_text(encoding="utf-8")
    server_match = re.search(r'SERVER_VERSION\s*=\s*"([^"]+)"', server_text)
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    manifest = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    errors: list[str] = []
    if not init_match or init_match.group(1) != pkg:
        errors.append(f"__init__.py version {None if not init_match else init_match.group(1)} != pyproject {pkg}")
    if not server_match or server_match.group(1) != pkg:
        errors.append(f"SERVER_VERSION {None if not server_match else server_match.group(1)} != pyproject {pkg}")
    if pkg not in readme:
        errors.append(f"README.md does not mention package version {pkg}")
    if manifest.get("version") != HOSTED_VERSION:
        errors.append(
            f"server.json version is {manifest.get('version')}; hosted exception is {HOSTED_VERSION}"
        )
    if HOSTED_VERSION not in readme:
        errors.append(f"README.md does not mention hosted version {HOSTED_VERSION}")
    print(f"pyproject.toml: {pkg}")
    print(f"__init__.py: {None if not init_match else init_match.group(1)}")
    print(f"SERVER_VERSION: {None if not server_match else server_match.group(1)}")
    print(f"server.json (hosted exception): {manifest.get('version')}")
    if errors:
        for error in errors:
            print(f"::error::{error}", file=sys.stderr)
        return 1
    print("Package versions line up. server.json tracks the hosted endpoint.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
