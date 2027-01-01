#!/usr/bin/env python3
"""Fail if a vendored receipt schema or sidecar spec drifts from SOURCE.json or canonical GitHub copies."""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "schemas" / "SOURCE.json"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "hi-vibes-compliance-mcp-schema-drift"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def main() -> int:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    errors: list[str] = []
    for item in source["files"]:
        path = ROOT / item["path"]
        if not path.is_file():
            errors.append(f"missing vendored file: {item['path']}")
            continue
        local = path.read_bytes()
        local_hash = sha256_bytes(local)
        if local_hash != item["sha256"]:
            errors.append(
                f"{item['path']} SHA-256 is {local_hash}, SOURCE.json records {item['sha256']}"
            )
        try:
            remote = fetch(item["canonical_url"])
        except (urllib.error.URLError, TimeoutError) as exc:
            errors.append(f"could not fetch canonical {item['canonical_url']}: {exc}")
            continue
        remote_hash = sha256_bytes(remote)
        if remote != local:
            errors.append(
                f"{item['path']} drifted from {item['canonical_url']} "
                f"(local {local_hash}, canonical {remote_hash})"
            )
        else:
            print(f"OK {item['path']} matches {item['source_repo']} ({local_hash})")
    if errors:
        for error in errors:
            print(f"::error::{error}", file=sys.stderr)
        return 1
    print("Vendored receipt schemas and sidecar spec match the canonical copies.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
