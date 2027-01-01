# hi-vibes-compliance-mcp

<p align="center">
  <a href="https://github.com/mrdiamondhands/hi-vibes-compliance-mcp/actions/workflows/ci.yml"><img alt="Tests" src="https://github.com/mrdiamondhands/hi-vibes-compliance-mcp/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/mrdiamondhands/hi-vibes-compliance-mcp/actions/workflows/codeql.yml"><img alt="CodeQL" src="https://github.com/mrdiamondhands/hi-vibes-compliance-mcp/actions/workflows/codeql.yml/badge.svg"></a>
  <a href="https://pypi.org/project/hi-vibes-compliance-mcp/"><img alt="PyPI version" src="https://img.shields.io/pypi/v/hi-vibes-compliance-mcp"></a>
  <a href="https://pypi.org/project/hi-vibes-compliance-mcp/"><img alt="Downloads per month" src="https://img.shields.io/pypi/dm/hi-vibes-compliance-mcp"></a>
  <a href="https://github.com/mrdiamondhands/hi-vibes-compliance-mcp/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/mrdiamondhands/hi-vibes-compliance-mcp"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/github/license/mrdiamondhands/hi-vibes-compliance-mcp"></a>
  <a href="https://glama.ai/mcp/servers/mrdiamondhands/hi-vibes-compliance-mcp"><img alt="Glama score" src="https://glama.ai/mcp/servers/mrdiamondhands/hi-vibes-compliance-mcp/badges/score.svg"></a>
  <a href="llms.txt"><img alt="Docs" src="https://img.shields.io/badge/docs-llms.txt-blue"></a>
  <a href="https://x.com/HiVibesLLC"><img alt="X" src="https://img.shields.io/badge/X-HiVibesLLC-black"></a>
</p>

<p align="center">
  <a href="#quickstart"><b>Get started</b></a> ·
  <a href="llms.txt">Docs</a> ·
  <a href="https://hivibesllc.com/tools">All Hi Vibes tools</a> ·
  <a href="https://hivibesllc.com/verify">Verify a receipt</a> ·
  <a href="https://x.com/HiVibesLLC">X</a>
</p>

hi-vibes-compliance-mcp is a free, read-only Model Context Protocol server from Hi Vibes LLC. It is for developers wiring AI agents and for buyers who need a first-pass check of AI hiring scope, U.S. legal citation format, SHA-256 receipts, and MCP tool manifests. Citation checks return a SHA-256 receipt hash that anyone can recompute. The local server runs on your machine, needs no API keys, and is open source under MIT. Not legal advice.

## Quickstart

Python 3.10 or later. The hosted endpoint needs no install.

Hosted health check:

```bash
curl -sS https://mcp.hivibesllc.com/health
```

Expected output from a real run on 1 January 2027:

```text
{"status":"ok","server":"hi-vibes-compliance-mcp","version":"0.5.0","transport":"streamable-http","endpoint":"https://mcp.hivibesllc.com/mcp","billing_entity":{"legal_name":"Hi Vibes LLC","california_llc_number":"202460414262","public_business_address":"1999 Harrison St, Suite 1800, PMB 9007, Oakland, CA 94612","email":"hivibes@agenttavern.si"},"receipt_notice":"SHA-256 hash-chained tamper-evident receipt — not a SEC Rule 17a-4 compliant recordkeeping archive","disclaimer":"Not legal advice"}
```

Local stdio server from this repository:

```bash
python3 -m pip install .
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"check_legal_citation_format","arguments":{"text":"347 U.S. 483 (1954)"}}}' | hi-vibes-compliance-mcp
```

Expected output from a real run of this repository's 0.6.1 source (receipt hash and status):

```text
347 U.S. 483 FORM_VALID
receipt_sha256: 9d6e6e31f929febf03a92f24128b1802de952f09efd6f547285988406158d53b
```

The full JSON-RPC response includes the same `FORM_VALID` status and the same `receipt_sha256`. Format-only: this result does not say whether the cited case exists.

PyPI also publishes `hi-vibes-compliance-mcp` 0.6.1. That wheel currently lists two extra tools that are not in this GitHub tree. See [Limits](#limits).

## Hosted or self-hosted

| | Hosted (remote MCP) | Self-hosted |
|---|---|---|
| Runs on | Hi Vibes infrastructure at `https://mcp.hivibesllc.com/mcp` | Your machine or your infrastructure |
| Setup | Add the server URL to your MCP client. No install. | Install from this repository, then point your client at the local command |
| Version | Hosted server 0.5.0 (`server.json` tracks this hosted version) | Package 0.6.1, eight local tools |
| Data | Read-only tools. Calls leave your machine and reach the hosted endpoint. This repository does not publish a hosted request-log retention period. | Stays on your machine. The local stdio process makes no network calls. |
| Updates and maintenance | Managed by Hi Vibes LLC | Managed by you |
| Best for | Trying the 12 hosted tools in a minute | Air-gapped or reviewed environments |

Cursor, Claude Desktop, and other clients that accept a remote URL:

```json
{
  "mcpServers": {
    "hi-vibes-compliance": {
      "url": "https://mcp.hivibesllc.com/mcp"
    }
  }
}
```

Local stdio client config:

```json
{
  "mcpServers": {
    "hi-vibes-compliance": {
      "command": "hi-vibes-compliance-mcp"
    }
  }
}
```

Health: https://mcp.hivibesllc.com/health  
OpenAPI: https://mcp.hivibesllc.com/openapi.json  
MCP Registry: [com.hivibesllc/hi-vibes-compliance-mcp](https://registry.modelcontextprotocol.io/v0/servers?search=com.hivibesllc)

## What it does

Local stdio tools in this repository (0.6.1):

| Command or tool | What it does |
|---|---|
| `check_ai_hiring_jurisdiction_scope` | Deterministic scope pre-check for AI hiring tools across NYC Local Law 144, Illinois video-interview and HB 3773 rules, California ADMT rules, Colorado SB 26-189, Texas TRAIGA, and EU AI Act Annex III employment |
| `check_legal_citation_format` | Extracts and normalizes U.S. legal citations, flags malformed citations and unrecognized reporters, and returns a SHA-256 receipt hash |
| `get_hi_vibes_service_catalog` | Structured flat-fee USD services from Hi Vibes LLC |
| `get_buyer_procurement_packet` | Machine-readable Hi Vibes LLC vendor fact sheet |
| `estimate_compliance_exposure` | Local pre-check of applicable AI laws and a recommended flat-fee pack |
| `get_compliance_docs` | Structured compliance and developer documentation |
| `create_scope_intake` | Validates a business scope locally and returns an intake receipt |
| `map_receipt_controls` | Maps receipt evidence to NIST SP 2400-102 and AIUC-1 controls |

The hosted 0.5.0 endpoint adds read-only tools that this local tree does not expose, including `audit_mcp_manifest`, `verify_manifest_signature`, `build_decision_chain_receipt`, and `verify_decision_chain_receipt`. Version history lives in [CHANGELOG.md](CHANGELOG.md).

## Examples

- [`examples/evidence/decision-chain.sample.json`](examples/evidence/decision-chain.sample.json): hosted v0.5.0 decision-chain receipts
- [`examples/evidence/v1-receipt-chain.sample.json`](examples/evidence/v1-receipt-chain.sample.json): shared receipt format v1 chain
- [`examples/two-tier/`](examples/two-tier/): ML-DSA-65 sidecar and two-tier samples with public test keys only
- [`examples/github-actions/ai-compliance-precheck.yml`](examples/github-actions/ai-compliance-precheck.yml): drop-in pull request pre-check
- [`evals/`](evals/): 30 hiring-scope cases and 30 citation-format cases

Evidence export from a real run:

```bash
PYTHONPATH=src python3 -m hi_vibes_compliance_mcp.evidence_exporter export \
  --chain examples/evidence/decision-chain.sample.json \
  --sarif examples/evidence/predeploy-scan.sample.sarif.json \
  --out-dir evidence-out
```

```text
{
  "result": "OK",
  "chain_verification": "PASS",
  "receipt_count": 4,
  "head_hash": "7a0aa6e6901d6ca635487aa3bcbfc51f35d9235448d4f545a21fd1a9235b1c8a",
  "sarif_linked": true,
  "files": [
    "owasp-agentic-evidence.json",
    "predeploy-runtime-link.json",
    "predeploy-scan.sarif.json",
    "receipt-chain.archive.json",
    "retention-archive-manifest.json",
    "vanta-drata-evidence-bundle.json"
  ]
}
```

## Why customer-held SHA-256 receipts last longer than 30-day gateway logs

Customer-held SHA-256 hash-chained receipts stay with the buyer. Gateway logs are often kept for a short window. California ADMT asks for 4 years and Colorado for 3 years. The evidence exporter writes a customer-held archive manifest with a 4-year retain-until date. Retention windows observed in December 2026 can change. Not legal advice.

## Verify the result yourself

Recompute a citation receipt by running the same `check_legal_citation_format` call and comparing `receipt_sha256`.

Verify a v1 receipt and its detached ML-DSA-65 sidecar with the sample files and the public test key:

```bash
PYTHONPATH=src python3 - <<'PY'
import json
from pathlib import Path
from hi_vibes_compliance_mcp import receipt_verify as rv
root = Path("examples/two-tier")
print(rv.verify_v11_sidecar(
    json.loads((root / "v1-receipt.json").read_text()),
    json.loads((root / "v1-receipt-node.sig.json").read_text()),
    (root / "v1-test-public-key-a.pem").read_text(),
)["result"])
PY
```

Expected output from a real run:

```text
PASS
```

Receipts use the shared Hi Vibes receipt format v1 ([schema](schemas/receipt.schema.json), canonical home [sha256-compliance-receipts](https://github.com/mrdiamondhands/sha256-compliance-receipts)). Signatures use the v1.1 detached ML-DSA-65 sidecar ([spec](docs/pqc-sidecar-v1.1-spec.md), [schema](schemas/receipt-signature-sidecar-v1.1.schema.json), canonical home [pqc-receipt-signer](https://github.com/mrdiamondhands/pqc-receipt-signer)). Vendored copies are recorded in [`schemas/SOURCE.json`](schemas/SOURCE.json). CI fails if a copy drifts.

## Tests

```bash
python -m pip install -e ".[dev]"
python -m ruff check src tests scripts
python -m pytest -q
python scripts/check_readme_standard.py
python scripts/check_schema_drift.py
python scripts/release-checklist
```

## Limits

- These tools are planning and documentation aids. They are not a legal opinion, a compliance approval, or a substitute for counsel.
- Citation checks are format-only unless a local CourtListener snapshot is connected. A miss in that snapshot means "not in this snapshot".
- Receipts are SHA-256 hash-chained tamper-evident receipts. They are not a SEC Rule 17a-4 compliant recordkeeping archive.
- The hosted endpoint is version 0.5.0. This repository and the package version are 0.6.1. `server.json` records the hosted version on purpose.
- The GitHub release is still `v0.1.0`. Release notes for `v0.6.1` are in [`docs/RELEASE_NOTES_v0.6.1.md`](docs/RELEASE_NOTES_v0.6.1.md). The tag has not been created.
- The PyPI 0.6.1 wheel currently includes `pre_action_check` and `verify_pre_action_receipts`, which are not in this GitHub repository. Install from this repository if you need the eight-tool tree documented here.
- The repository copy of `tools-manifest.json` is unsigned. The hosted endpoint publishes its own signed manifest.
- Not legal advice. Hi Vibes LLC is not a law firm.

## Security

See [SECURITY.md](SECURITY.md) to report a vulnerability privately.

## Related Hi Vibes tools

| Tool | What it does |
|---|---|
| [pqc-receipt-signer](https://github.com/mrdiamondhands/pqc-receipt-signer) | Detached ML-DSA-65 post-quantum signatures for receipts |
| [sha256-compliance-receipts](https://github.com/mrdiamondhands/sha256-compliance-receipts) | SHA-256 hash-chained receipts and an offline verifier |
| [human-override-log-spec](https://github.com/mrdiamondhands/human-override-log-spec) | Records who owns each decision and every human override |
| [agent-delegation-manifest](https://github.com/mrdiamondhands/agent-delegation-manifest) | Records who delegated what to an agent and who can stop it |
| [mcp-tool-manifest-auditor](https://github.com/mrdiamondhands/mcp-tool-manifest-auditor) | Read-only audit of MCP tool manifests |
| [eval-guardrail-hitl-adapter](https://github.com/mrdiamondhands/eval-guardrail-hitl-adapter) | Turns eval and guardrail failures into human-review tickets |

## Want a person to review your setup?

The $1,500 Agent Spending Controls Audit reviews one AI agent setup: who owns each agent, what limits its spending, and how it is stopped. You get a written report. The full audit fee is credited toward any monthly plan started within 30 days. Card-only checkout: [Buy the $1,500 Agent Spending Controls Audit](https://buy.stripe.com/9B64gyccdcrd4pqdeb3ku0a). Details: [hivibesllc.com/ad-agent-guard](https://hivibesllc.com/ad-agent-guard). Stop tests stay $295.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).

eyecite and reporters-db are BSD-2-Clause.

Published by Hi Vibes LLC · [hivibesllc.com](https://hivibesllc.com)

<!-- mcp-name: com.hivibesllc/hi-vibes-compliance-mcp -->
