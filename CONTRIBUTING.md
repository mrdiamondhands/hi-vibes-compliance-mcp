# Contributing

Thank you for helping with hi-vibes-compliance-mcp.

1. Open a pull request against `main`. Do not push to `main` directly.
2. Keep the tools read-only. Do not add network calls, stored state, or API keys to the local stdio server.
3. Keep receipt wording stable: SHA-256 hash-chained tamper-evident receipts, not a SEC Rule 17a-4 compliant recordkeeping archive.
4. If you change a vendored schema or the sidecar spec, copy the canonical file and update `schemas/SOURCE.json`. CI fails if a copy drifts.
5. Run the same checks CI runs:

```bash
python -m pip install -e ".[dev]"
python -m ruff check src tests scripts
python -m pytest -q
python scripts/check_versions.py
python scripts/check_wording.py
python scripts/check_readme_standard.py
python scripts/check_schema_drift.py
python scripts/release-checklist
python scripts/prove_repo_checks.py
sha256sum -c SHA256SUMS.txt
```

6. Fill in the pull request template. The Proof section is required: screenshots or real command output, plus the commit SHA.

Public copy must keep the "Not legal advice" line and follow the Hi Vibes wording rules.

By contributing, you agree that your contribution is licensed under the MIT License.
