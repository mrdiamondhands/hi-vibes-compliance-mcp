# hi-vibes-compliance-mcp

## Connect in 10 seconds

Point your MCP client at the hosted Streamable HTTP endpoint. No install and no API keys.

- Hosted endpoint (server v0.5.0): `https://mcp.hivibesllc.com/mcp`
- Official MCP Registry: [com.hivibesllc/hi-vibes-compliance-mcp](https://registry.modelcontextprotocol.io/v0/servers?search=com.hivibesllc)
- OpenAPI: https://mcp.hivibesllc.com/openapi.json

Cursor (`.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "hi-vibes-compliance": {
      "url": "https://mcp.hivibesllc.com/mcp"
    }
  }
}
```

Claude Desktop (`claude_desktop_config.json`), for clients that accept a remote URL:

```json
{
  "mcpServers": {
    "hi-vibes-compliance": {
      "url": "https://mcp.hivibesllc.com/mcp"
    }
  }
}
```

If Claude Desktop only launches local stdio servers, bridge to the same hosted endpoint:

```json
{
  "mcpServers": {
    "hi-vibes-compliance": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://mcp.hivibesllc.com/mcp"]
    }
  }
}
```

Windsurf (`~/.codeium/windsurf/mcp_config.json`):

```json
{
  "mcpServers": {
    "hi-vibes-compliance": {
      "serverUrl": "https://mcp.hivibesllc.com/mcp"
    }
  }
}
```

Generic Streamable HTTP MCP client:

```json
{
  "mcpServers": {
    "hi-vibes-compliance": {
      "type": "streamable-http",
      "url": "https://mcp.hivibesllc.com/mcp"
    }
  }
}
```


## Paid Services & Enterprise Support

The server is free and MIT-licensed. If you want a person to review your setup and prepare documentation, Hi Vibes LLC offers flat-fee paid services. Sold and billed by Hi Vibes LLC. Card checkout is card-only.

| Service | Price | Checkout |
|---|---|---|
| MCP & Agentic AI Compliance Pack — Entry Screening | $495 one time (or $480.15 by Mercury ACH/wire on a written invoice) | [Pay by card · $495](https://buy.stripe.com/3cI9ASgst2QD3lm8XV3kt3m) |
| AI Compliance Gap Diagnostic | $695 one time (or $674.15 by Mercury ACH/wire). 100% credited within 30 days toward a later one-time pack. | [Pay by card · $695](https://buy.stripe.com/aFabJ00tv9f1cVW1vt3ks1I) |
| MCP & Agentic AI Compliance Pack — Team Starter | $1,495 one time (or $1,450.15 by Mercury ACH/wire) | [Pay by card · $1,495](https://buy.stripe.com/8x2aEWgst1Mz5tu8XV3kt3n) |

Related service pages:

- [AI Supply-Chain, MCP & Plugin Evidence Pack](https://aicompliancereview.si/products/ai-supply-chain-mcp-plugin-evidence-pack)
- [Agentic Decision-Chain Audit](https://aicompliancereview.si/verticals/agentic-decision-chain-audit)
- [Enterprise AI Questionnaire Rescue](https://aicompliancereview.si/services/enterprise-ai-questionnaire-rescue)
- [Hosted Compliance MCP for Teams](https://hivibesllc.com/mcp-enterprise)

Custom builds of $3,000 or more, and hosted or enterprise MCP retainers from $1,950 to $4,500 per month, are billed by written Mercury ACH/wire invoice or purchase order. Email [hivibes@agenttavern.si](mailto:hivibes@agenttavern.si).

Not legal advice. These services are planning and documentation aids, not a certification.

Free, read-only [Model Context Protocol](https://modelcontextprotocol.io) server from Hi Vibes LLC.

The hosted v0.5.0 endpoint gives other AI agents twelve read-only tools, including pack matching, SHA-256 receipt verification, static MCP manifest audit, ML-DSA-65 manifest signature verification, and decision-chain receipt build and verification. The optional local stdio source in this repository still exposes four tools:

1. `check_ai_hiring_jurisdiction_scope` — deterministic scope pre-check for AI hiring tools across NYC Local Law 144, the Illinois Artificial Intelligence Video Interview Act and HB 3773, California CCPA/CPPA ADMT rules, Colorado SB 26-189, Texas TRAIGA, and EU AI Act Annex III employment.
2. `check_legal_citation_format` — extracts and normalizes U.S. legal citations with eyecite and reporters-db, flags malformed citations and unrecognized reporters, and returns SHA-256 hash-chained tamper-evident receipts.
3. `get_hi_vibes_service_catalog` — structured flat-fee USD services from [aicompliancereview.si](https://aicompliancereview.si), [humanintheloop.bot](https://humanintheloop.bot), [agenttavern.si](https://agenttavern.si), and [hivibesllc.com](https://hivibesllc.com).
4. `get_buyer_procurement_packet` — machine-readable Hi Vibes LLC vendor fact sheet.

Not legal advice. These tools are planning and documentation aids. They are not a legal opinion, a certification, or a substitute for counsel.

No API keys. No external secrets. The server does not call paid APIs.

## Connect

The recommended way to use this server is the hosted remote endpoint. No install is required, and no API keys are needed.

- Streamable HTTP endpoint (MCP `2025-06-18`, server v0.5.0): `https://mcp.hivibesllc.com/mcp`
- Server info: https://mcp.hivibesllc.com/
- Health check: https://mcp.hivibesllc.com/health

This package is not published on PyPI. Do not run `uvx hi-vibes-compliance-mcp` or `pip install hi-vibes-compliance-mcp`; those commands look for a PyPI package that does not exist. Use the hosted endpoint, or install from source as shown below.

## Client configuration (hosted remote)

Clients that support remote Streamable HTTP servers can use the URL directly:

```json
{
  "mcpServers": {
    "hi-vibes-compliance": {
      "url": "https://mcp.hivibesllc.com/mcp"
    }
  }
}
```

For clients that only launch local stdio servers, bridge to the hosted endpoint with `mcp-remote`:

```json
{
  "mcpServers": {
    "hi-vibes-compliance": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://mcp.hivibesllc.com/mcp"]
    }
  }
}
```

## Optional: run from source (local stdio)

The source in this repository is the local stdio server (eight tools, v0.6.1). The hosted v0.5.0 endpoint is the primary option above.

From GitHub:

```bash
uvx --from git+https://github.com/mrdiamondhands/hi-vibes-compliance-mcp.git hi-vibes-compliance-mcp
```

From a local checkout:

```bash
pip install .
hi-vibes-compliance-mcp
```

Local stdio client config (Claude Desktop, Cursor, or Grok Bot):

```json
{
  "mcpServers": {
    "hi-vibes-compliance": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/mrdiamondhands/hi-vibes-compliance-mcp.git", "hi-vibes-compliance-mcp"]
    }
  }
}
```


## Hosted v0.5.0 tools

The hosted endpoint adds two read-only tools:

- build_decision_chain_receipt: builds one six-field decision-chain receipt (prompt digest, tool call, policy evaluation, data touch, human override, and agent identity with its named human owner) and links it to prev_receipt_sha256. It accepts an optional OpenTelemetry span and maps the gen_ai.* and mcp.* attributes into a hashed otel_context block. Raw prompt text, tool parameters, and raw OpenTelemetry tool arguments or results are hashed and discarded. REST: POST https://mcp.hivibesllc.com/v1/build-decision-chain-receipt.
- verify_decision_chain_receipt: recomputes one decision-chain receipt or an ordered chain, checks schema rules and prev_receipt_sha256 links, and detects a tampered field, a removed receipt, or a reordered chain. It can also check a detached 1.1-sidecar ML-DSA-65 signature or a 1.2-hybrid-sidecar with Ed25519 and NIST FIPS 204 ML-DSA-65, under verification_policy classical_or_pqc, both_required, or pqc_only. REST: POST https://mcp.hivibesllc.com/v1/verify-decision-chain-receipt.

Published files for this release:

- openapi.json: OpenAPI 3.1 document for the hosted HTTP interface, version 0.5.0.
- tools-manifest.json: the 12-tool MCP tools/list result.
- tools-manifest.json was updated in v0.6.1 to use the public service category name. This repository copy is currently unsigned; the previous detached signature applied only to the earlier manifest.

SHA-256 hash-chained tamper-evident receipts; not a SEC Rule 17a-4 compliant recordkeeping archive. Not legal advice.

## Hosted v0.4.0 tools

The hosted endpoint adds two read-only tools:

- audit_mcp_manifest: static audit of a caller-supplied MCP tool manifest. It does not fetch or execute the target server. REST: POST https://mcp.hivibesllc.com/v1/audit-mcp-manifest.
- verify_manifest_signature: NIST FIPS 204 ML-DSA-65 verification of the detached signature on this server's tool manifest, or of a supplied sidecar and public key. REST: POST https://mcp.hivibesllc.com/v1/verify-manifest-signature.

The repository copy of tools-manifest.json is currently unsigned_pending_signature. The hosted endpoint serves its own manifest.

## Tools

### check_ai_hiring_jurisdiction_scope

Arguments: `states` (list of strings), `uses_ai_screening` (boolean), `uses_video_interview` (boolean), optional `employee_count` (integer or null).

Returns the laws that appear in scope, concrete obligations, status dates as of December 25, 2026, the disclaimer "Not legal advice", a link to https://aicompliancereview.si, and the $695 Paid Diagnostic at https://buy.stripe.com/aFabJ00tv9f1cVW1vt3ks1I.

Employee count does not by itself decide coverage.

### check_legal_citation_format

Argument: `text`.

By default the result is format-only. It does not say whether a cited case exists. To add a local existence lookup, set `HI_VIBES_COURTLISTENER_INDEX` to a readable SQLite CourtListener snapshot index that has a `citations` table. A miss in that snapshot means "not in this snapshot", not "the case does not exist".

Citation review services: https://humanintheloop.bot

### get_hi_vibes_service_catalog

Optional argument: `category`. One of `ai_compliance`, `human_in_the_loop`, `dual_perspective_red_team_review`, `agent_tavern`, `corporate`.

How Hi Vibes LLC gets paid:

- Contracting entity and payee: Hi Vibes LLC (California LLC #202460414262).
- Card-only Stripe checkout for the $495, $695, and $1,495 entry tiers.
- $3,000 and $7,500 packs, and monthly retainers of $1,950, $2,950, and $4,500 per month, are paid by written Mercury ACH or wire invoice or purchase order.
- 3% Mercury ACH or wire discount on one-time packs from $495 to $7,500 only. The discount does not apply to monthly retainers or to amounts under $495.

### get_buyer_procurement_packet

No arguments. Returns the vendor fact sheet, including California SOS file number 202460414262, NAICS 541512, the Oakland public business address, and hivibes@agenttavern.si.

## One-line client configs

Hosted remote (recommended), for clients that accept a remote URL:

```json
{"mcpServers": {"hi-vibes-compliance": {"url": "https://mcp.hivibesllc.com/mcp"}}}
```

Hosted remote through the `mcp-remote` stdio bridge:

```json
{"mcpServers": {"hi-vibes-compliance": {"command": "npx", "args": ["-y", "mcp-remote", "https://mcp.hivibesllc.com/mcp"]}}}
```

Optional local stdio from GitHub source:

Grok Bot:

```json
{"mcpServers": {"hi-vibes-compliance": {"command": "uvx", "args": ["--from", "git+https://github.com/mrdiamondhands/hi-vibes-compliance-mcp.git", "hi-vibes-compliance-mcp"]}}}
```

Cursor (`.cursor/mcp.json`):

```json
{"mcpServers": {"hi-vibes-compliance": {"command": "uvx", "args": ["--from", "git+https://github.com/mrdiamondhands/hi-vibes-compliance-mcp.git", "hi-vibes-compliance-mcp"]}}}
```

Claude Desktop (`claude_desktop_config.json`):

```json
{"mcpServers": {"hi-vibes-compliance": {"command": "uvx", "args": ["--from", "git+https://github.com/mrdiamondhands/hi-vibes-compliance-mcp.git", "hi-vibes-compliance-mcp"]}}}
```

OpenAI Agents SDK (Python, stdio):

```python
server = MCPServerStdio(name="hi-vibes-compliance", params={"command": "uvx", "args": ["--from", "git+https://github.com/mrdiamondhands/hi-vibes-compliance-mcp.git", "hi-vibes-compliance-mcp"]})
```

`MCPServerStdio` comes from `agents.mcp`.

## Evals

The [`evals/`](evals/) folder holds two MIT-licensed open eval suites: 30 multi-jurisdiction AI hiring scope scenarios and 30 legal citation format and edge cases. Run the full benchmark, including all 60 eval cases:

```bash
python -m pip install -e ".[dev]" && python -m pytest -q
```

## Drop-in GitHub Action (CI Pre-Check)

Copy [`examples/github-actions/ai-compliance-precheck.yml`](examples/github-actions/ai-compliance-precheck.yml) to `.github/workflows/ai-compliance-precheck.yml` in your repository. On every pull request it runs the server from GitHub and calls the hiring jurisdiction and citation format checks. No API keys and no secrets. Optionally add `.github/ai-compliance-precheck.json` to set your own jurisdictions and citations; the job fails if a citation is flagged as a reporter mismatch, malformed, or suspicious.

```yaml
name: AI compliance pre-check
on:
  pull_request:
permissions:
  contents: read
jobs:
  precheck:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"check_legal_citation_format","arguments":{"text":"347 U.S. 483 (1954)"}}}' | uvx --from git+https://github.com/mrdiamondhands/hi-vibes-compliance-mcp.git hi-vibes-compliance-mcp
```

Not legal advice.

## v0.6.0 additions (local stdio server)

- `receipt_verify.py`: hybrid Ed25519 + ML-DSA-65 verifier parity with [pqc-receipt-signer](https://github.com/mrdiamondhands/pqc-receipt-signer) v0.6.0, including two-tier multi-hop 32-byte SHA-256 digest chains and the anti-rubber-stamp human review proof fields `payload_hash`, `reviewer_dwell_ms`, and `override_authority`. Cross-language samples signed by the Node signer are in `examples/two-tier/` (public test keys only).
- Machine-buyer tools, listed by `tools/list` and callable with `tools/call`: `estimate_compliance_exposure`, `get_compliance_docs`, and `create_scope_intake`. They are local and read-only, send nothing, and store nothing.
- `map_receipt_controls`: maps receipt evidence to NIST SP 2400-102 (7 agentic AI attack classes) and AIUC-1 (6 domains, 50 active technical requirements). Evidence support only; not an audit or certification.

SHA-256 hash-chained tamper-evident receipts (not a SEC Rule 17a-4 compliant recordkeeping archive).

## v0.6.1 (local stdio server)

`tools/list` returns all eight local tools: the original four plus `estimate_compliance_exposure`, `get_compliance_docs`, `create_scope_intake`, and `map_receipt_controls`.

## Tests

```bash
python -m pytest -q
```

## Why Independent 4-Year SHA-256 Receipts Beat 30-Day Gateway Logs & Unlogged GRC MCPs

`src/hi_vibes_compliance_mcp/evidence_exporter.py` turns a verified receipt chain into evidence files a buyer or auditor can keep:

- `vanta-drata-evidence-bundle.json`: JSON evidence for manual upload as custom evidence in GRC tools such as Vanta or Drata, with a 90-day operational window and human-review counts (SOC 2 / AI-CAIQ).
- `owasp-agentic-evidence.json`: records aligned to the OWASP Agentic-Evidence model (agent identity, tool calls, policy decisions, human oversight, data touch), each with its receipt hash and previous hash.
- `retention-archive-manifest.json`: a customer-held archive manifest with a 4-year retain-until date (California ADMT 4 years, Colorado 3 years) and the SHA-256 of every archived file.
- With `--sarif`, one runtime receipt appended to the chain that records the SHA-256 of a pre-deploy SARIF scan, plus `predeploy-runtime-link.json`.

```bash
PYTHONPATH=src python3 -m hi_vibes_compliance_mcp.evidence_exporter export \
  --chain examples/evidence/decision-chain.sample.json \
  --sarif examples/evidence/predeploy-scan.sample.sarif.json \
  --out-dir evidence-out
```

The exporter accepts v1 receipt chains and hosted v0.5.0 decision-chain receipts. It refuses a chain whose hashes or links do not verify, and it never modifies the input file.

| Gap | What buyers run into | What the receipt export gives them |
|---|---|---|
| 30-day vs. 4-year audit-log cliff | MCP gateway logs are kept for a short window: Cloudflare 24 hours to 30 days, TrueFoundry 7 to 30 days, Obot 30 to 90 days, Composio/Scalekit up to 1 year. California ADMT asks for 4 years and Colorado for 3 years. | SHA-256 hash-chained tamper-evident receipts in a customer-held archive, with a manifest that sets a 4-year retain-until date. |
| Unlogged GRC MCP servers | In a review of 20 major compliance platforms with MCP servers, 12 did not state that assistant actions are logged for auditors, and 8 let assistants delete records. | `hi-vibes-compliance-mcp` acts as an independent receipt witness outside the GRC vendor, exported as a Vanta/Drata-ready JSON bundle. |
| "Contact sales" price wall | Credo AI, Holistic AI, OneTrust, Keyfactor, SandboxAQ, and PQShield quote enterprise pricing through sales. | Flat $495 / $695 / $1,495 packs with instant card checkout (see Paid Services above). |
| Prose-only questionnaire answers | Flat-fee AI-CAIQ fill-out services deliver written answers, while enterprise buyers ask for about 90 days of operational evidence. | The $695 AI Compliance Gap Diagnostic and Questionnaire Rescue paired with receipts that show human review over the 90-day window. |
| Static scans with no runtime trail | Pre-deploy SARIF scanners (Agent Audit Kit, Cisco MCP Scanner, NVIDIA SkillSpector) report findings before an agent runs and keep no record of what happened at runtime. | The SARIF file digest is linked into the runtime receipt chain, so the pre-deploy scan and the runtime trail are checked together. |

Retention windows and vendor behavior are as published or observed in December 2026 and can change. SHA-256 hash-chained tamper-evident receipts; not a SEC Rule 17a-4 compliant recordkeeping archive. Not legal advice.

## Ecosystem Integrations

- **OpenTelemetry MCP instrumentation** (`opentelemetry-instrumentation-mcp`, `mcp-observability`): MCP spans from these wrappers can feed the hosted v0.5.0 decision-chain builder, which maps `gen_ai.*` and `mcp.*` attributes into a hashed `otel_context` block.
- **CISO Assistant and OSCAL Compass**: open-source GRC and NIST OSCAL tooling. The receipt export works beside them as an independent external receipt witness, without replacing them.
- **a2a-audit**: Agent2Agent (`agent-card.json`) security audits mapped to OWASP agentic risks. Audit findings can be kept with the same receipt chain as runtime decisions.
- **Pre-deploy SARIF scanners** (Agent Audit Kit, Cisco MCP Scanner, NVIDIA SkillSpector): link the scan digest into the runtime chain with `--sarif`.

No affiliation with or endorsement by these projects is claimed.

## Receipts

Receipts produced by this server are SHA-256 hash-chained tamper-evident receipts. They are not a SEC Rule 17a-4 compliant recordkeeping archive.

## Related

- Trust Center: https://hivibesllc.com/trust
- Human review services: https://humanintheloop.bot
- AI compliance reviews: https://aicompliancereview.si
- Sibling repository, eval and guardrail alerts to human-review tickets: https://github.com/mrdiamondhands/eval-guardrail-hitl-adapter
- Machine-readable summary for AI agents: [llms.txt](llms.txt)

## Glama listing

Glama indexes this server at [glama.ai/mcp/servers/mrdiamondhands/hi-vibes-compliance-mcp](https://glama.ai/mcp/servers/mrdiamondhands/hi-vibes-compliance-mcp). On that page you can browse the server's tools and check its quality score, and you can test the server online using [MCP Inspector](https://glama.ai/mcp/inspector).

[![mrdiamondhands/hi-vibes-compliance-mcp MCP server](https://glama.ai/mcp/servers/mrdiamondhands/hi-vibes-compliance-mcp/badges/score.svg)](https://glama.ai/mcp/servers/mrdiamondhands/hi-vibes-compliance-mcp)

## License

MIT. See [LICENSE](LICENSE).

eyecite and reporters-db are BSD-2-Clause.

<!-- mcp-name: com.hivibesllc/hi-vibes-compliance-mcp -->
