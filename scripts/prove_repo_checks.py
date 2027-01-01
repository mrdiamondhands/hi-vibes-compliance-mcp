#!/usr/bin/env python3
"""Show that each repo check fails on a bad example and passes on this repository."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


def run(args: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return subprocess.run(
        args,
        cwd=cwd or ROOT,
        env=merged,
        text=True,
        capture_output=True,
        check=False,
    )


def expect(name: str, proc: subprocess.CompletedProcess[str], should_pass: bool) -> None:
    print(f"===== {name} =====")
    if proc.stdout:
        print(proc.stdout.rstrip())
    if proc.stderr:
        print(proc.stderr.rstrip())
    passed = proc.returncode == 0
    if passed != should_pass:
        want = "pass" if should_pass else "fail"
        raise SystemExit(f"{name}: expected {want}, exit {proc.returncode}")
    print(f"{name}: {'PASS' if should_pass else 'FAIL as expected'}")


def main() -> int:
    fixtures = ROOT / "tests" / "fixtures"
    expect(
        "README standard on bad fixture",
        run([PYTHON, "scripts/check_readme_standard.py", "--readme", str(fixtures / "readme-bad.md")]),
        False,
    )
    expect(
        "README standard on this repo",
        run([PYTHON, "scripts/check_readme_standard.py", "--readme", "README.md"]),
        True,
    )
    with tempfile.TemporaryDirectory() as tmp:
        stale = Path(tmp) / "README.md"
        stale.write_text(
            (ROOT / "README.md")
            .read_text(encoding="utf-8")
            .replace("$1,500 Agent Spending Controls Audit", "$495 Hi Vibes AI agent audit")
            .replace(
                "https://buy.stripe.com/9B64gyccdcrd4pqdeb3ku0a",
                "https://buy.stripe.com/bJeeVcdgh4YLcVW5LJ3kt3s",
            ),
            encoding="utf-8",
        )
        expect(
            "README standard on retired $495 audit block",
            run([PYTHON, "scripts/check_readme_standard.py", "--readme", str(stale)]),
            False,
        )

    with tempfile.TemporaryDirectory() as tmp:
        drift_root = Path(tmp) / "drift"
        shutil.copytree(ROOT / "schemas", drift_root / "schemas")
        shutil.copytree(ROOT / "docs", drift_root / "docs")
        target = drift_root / "schemas" / "receipt.schema.json"
        target.write_text(target.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        expect(
            "schema drift on mutated copy",
            run(
                [
                    PYTHON,
                    str(ROOT / "scripts" / "check_schema_drift.py"),
                    "--root",
                    str(drift_root),
                    "--skip-fetch",
                ]
            ),
            False,
        )
    expect(
        "schema drift on this repo",
        run([PYTHON, "scripts/check_schema_drift.py"]),
        True,
    )

    expect(
        "PR proof on empty template",
        run(
            [PYTHON, "scripts/check_pr_proof.py", "--body-file", str(fixtures / "pr-body-bad.md")],
            env={"PR_HEAD_SHA": "94b780ee9fa88c61e125473be330a8860ca91280"},
        ),
        False,
    )
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    good_body = (
        "## Proof\n\n"
        f"- Commit SHA: {head}\n"
        "- Screenshots or command output:\n\n"
        "```text\n"
        "115 passed\n"
        "```\n"
    )
    expect(
        "PR proof on filled section",
        run(
            [PYTHON, "scripts/check_pr_proof.py", "--body", good_body, "--head-sha", head],
        ),
        True,
    )

    with tempfile.TemporaryDirectory() as tmp:
        bad_root = Path(tmp) / "release"
        bad_root.mkdir()
        (bad_root / "pyproject.toml").write_text('[project]\nversion = "0.6.1"\n', encoding="utf-8")
        (bad_root / "CHANGELOG.md").write_text("# Changelog\n\n## 0.1.0\n", encoding="utf-8")
        (bad_root / "README.md").write_text("# demo\n\nVersion 0.1.0\n", encoding="utf-8")
        expect(
            "release checklist on mismatched versions",
            run([PYTHON, "scripts/release-checklist", "--root", str(bad_root)]),
            False,
        )
    expect(
        "release checklist on this repo",
        run([PYTHON, "scripts/release-checklist"]),
        True,
    )
    print("All repo checks failed on bad examples and passed on this repository.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
