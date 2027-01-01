# Release notes: hi-vibes-compliance-mcp v0.6.1

These notes are prepared for a GitHub release tagged `v0.6.1`. They are not a release. Do not tag, publish, or upload packages from this file alone.

## Status on 1 January 2027

| Place | Version |
|---|---|
| This repository (`pyproject.toml`, `__version__`, `SERVER_VERSION`) | 0.6.1 |
| PyPI `hi-vibes-compliance-mcp` | 0.6.1 |
| Hosted endpoint `https://mcp.hivibesllc.com/mcp` and `server.json` | 0.5.0 |
| GitHub Releases | `v0.1.0` only. The v0.1.0 release also has 0.6.0 and 0.6.1 wheel and sdist assets attached to that older tag. |

## What 0.6.1 contains in this repository

- Local stdio `tools/list` returns eight read-only tools: `check_ai_hiring_jurisdiction_scope`, `check_legal_citation_format`, `get_hi_vibes_service_catalog`, `get_buyer_procurement_packet`, `estimate_compliance_exposure`, `get_compliance_docs`, `create_scope_intake`, and `map_receipt_controls`.
- Service category name `dual_perspective_red_team_review`.
- `tools-manifest.json` updated to the public category name. The previous detached signature was removed because it no longer matched. The repository copy is unsigned until a new signature is published.
- Hybrid Ed25519 + ML-DSA-65 verifier in `receipt_verify.py`, with sample files in `examples/two-tier/`.
- Evidence exporter for GRC JSON, OWASP-aligned records, a 4-year retention manifest, and optional SARIF linkage.

## What still needs doing (needs a person's OK)

1. Create tag `v0.6.1` on the commit that should be released. The release workflow refuses to replace assets on an existing release, and it currently expects the tag to match the package version.
2. Publish GitHub Release `v0.6.1` with notes from this file. Do not reuse `v0.1.0`.
3. Decide whether PyPI 0.6.1 should be yanked or replaced. The wheel on PyPI reports version 0.6.1 but also ships `pre_action.py` and two extra tools, `pre_action_check` and `verify_pre_action_receipts`, which are not in this GitHub repository. PyPI does not allow replacing files on an existing version, so a corrected package needs a new version number.
4. Re-sign `tools-manifest.json` with pqc-receipt-signer. The signing key is not in this repository.
5. Align the hosted endpoint with the package, or keep documenting 0.5.0 as the hosted version.

Not legal advice. Hi Vibes LLC is not a law firm.
