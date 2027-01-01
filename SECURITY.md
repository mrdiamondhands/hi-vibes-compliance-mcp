# Security

Report a vulnerability privately to hivibes@agenttavern.si. Include the file or endpoint, the steps to reproduce it locally, and the result you expected. Please do not open a public issue for a vulnerability.

## Scope

This repository is a read-only MCP server. The local stdio process makes no network calls, stores nothing, and needs no API keys. The hosted endpoint at `https://mcp.hivibesllc.com/mcp` is a separate deployment.

Do not put secrets in tool arguments if the result will be shared. A SHA-256 receipt hash shows whether recorded content changed. It does not hide the content.

## Receipts and signatures

Receipts are SHA-256 hash-chained tamper-evident receipts, not a SEC Rule 17a-4 compliant recordkeeping archive.

Detached signatures use the v1.1 ML-DSA-65 sidecar from [pqc-receipt-signer](https://github.com/mrdiamondhands/pqc-receipt-signer). The repository copy of `tools-manifest.json` is currently unsigned. The hosted endpoint publishes its own signed manifest.

## Automated checks

These workflows read the repository. They do not commit or merge.

- CodeQL scans Python and GitHub Actions for code issues.
- gitleaks scans git history for secrets. Pull request comments are turned off.
- OpenSSF Scorecard scores supply-chain practices.
- Dependabot opens weekly update pull requests for pip and GitHub Actions. A person reviews those pull requests.

## Supported versions

Security fixes land on the current package version, 0.6.1, and on `main`.

Not legal advice. Hi Vibes LLC is not a law firm.
