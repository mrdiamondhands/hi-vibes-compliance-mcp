# Changelog

## Unreleased

Repository page, community files, Ruff lint, and vendored receipt schemas. Package version stays 0.6.1.

- README rebuilt on the Hi Vibes locked page standard.
- Added SECURITY.md, CONTRIBUTING.md, CODE_OF_CONDUCT.md, and a pull request template with a required Proof section.
- CI runs Ruff next to pytest, checks versions, public wording, vendored schema drift, and SHA256SUMS.
- Vendored receipt v1 schemas from sha256-compliance-receipts and the canonical ML-DSA-65 v1.1 sidecar schema and spec from pqc-receipt-signer.
- Prepared GitHub release notes for v0.6.1 in `docs/RELEASE_NOTES_v0.6.1.md`. The GitHub release is still v0.1.0 until a person approves the tag.
- Added reusable GitHub Actions for the README standard, schema/spec drift, and PR Proof section, plus `scripts/release-checklist`.
- Added CodeQL, weekly Dependabot for pip and GitHub Actions, gitleaks secret scanning, and OpenSSF Scorecard. These checks read the repository; Dependabot pull requests are the only automated writes.
- README and llms.txt now point to the $1,500 Agent Spending Controls Audit, credited in full toward any monthly plan started within 30 days. Stop tests stay $295.

## 0.6.1 - 2026-12-28

Local stdio server and package version 0.6.1. The hosted endpoint version in server.json is unchanged.

- `tools/list` now returns all eight local tools, including `estimate_compliance_exposure`, `get_compliance_docs`, `create_scope_intake`, and `map_receipt_controls`, with detailed input schemas and descriptions.
- Renamed the service category to `dual_perspective_red_team_review` and updated its product names to use "Dual-Perspective Red-Team Review". Prices and checkout links are unchanged.
- Updated the repository copy of `tools-manifest.json` to the public category name and removed its previous detached signature, which no longer matches. The updated manifest is unsigned until a new signature is published.

## 0.6.0 - 2026-12-28

Local stdio server and package version 0.6.0. The hosted endpoint version in server.json is unchanged.

- Hybrid Ed25519 + ML-DSA-65 verifier parity with pqc-receipt-signer v0.6.0 (`receipt_verify.py`): v1.1 ML-DSA-65 sidecars, 1.2 hybrid sidecars, two-tier hot-path 32-byte SHA-256 digest chains, sealed two-tier chains, and the anti-rubber-stamp human review proof (`payload_hash`, `reviewer_dwell_ms`, `override_authority`). SCITT export checks and cold-path SLH-DSA archive envelope structure and binding checks are included; the SLH-DSA signature itself is verified by pqc-receipt-signer or verifier.html.
- Machine-buyer tools: `estimate_compliance_exposure`, `get_compliance_docs`, and `create_scope_intake`. They run locally, send nothing, and store nothing.
- `map_receipt_controls`: maps receipt evidence to the 7 agentic AI attack classes in NIST SP 2400-102 and the 6 domains and 50 active technical requirements of AIUC-1.
- The four v0.6.0 tools are dispatched by `tools/call`. The `tools/list` response still lists the original four tools, matching the published stdio contract.
- dilithium-py (MIT) is vendored under `src/hi_vibes_compliance_mcp/_vendor/` for ML-DSA-65 verification.

## 0.5.0 - 2026-12-26

Hosted server https://mcp.hivibesllc.com/mcp version 0.5.0. Twelve read-only tools.

- Added Tool #11, build_decision_chain_receipt. Builds one six-field decision-chain receipt and links it to prev_receipt_sha256. Optional OpenTelemetry span input maps gen_ai.* and mcp.* attributes into a hashed otel_context block. Raw prompt text, tool parameters, and raw OpenTelemetry tool arguments or results are hashed and discarded.
- Added Tool #12, verify_decision_chain_receipt. Recomputes one receipt or an ordered chain, checks schema rules and chain links, and detects a tampered field, a removed receipt, or a reordered chain. Optionally verifies a detached 1.1-sidecar ML-DSA-65 signature and a 1.2-hybrid-sidecar with Ed25519 plus NIST FIPS 204 ML-DSA-65.
- The 10 existing hosted tools are unchanged.
- Re-signed the 12-tool manifest with the existing ML-DSA-65 key id 1e0d032afe6c3e68d6b40d00be59193f. Only the public key and detached signature are published.

SHA-256 hash-chained tamper-evident receipts; not a SEC Rule 17a-4 compliant recordkeeping archive. Not legal advice.

## 0.4.0

Hosted server added audit_mcp_manifest and verify_manifest_signature.
