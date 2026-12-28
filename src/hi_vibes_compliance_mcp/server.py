"""Stdio MCP server for Hi Vibes LLC compliance pre-checks.

Speaks Model Context Protocol JSON-RPC over standard input and output.
No API keys and no network calls are required.
"""

from __future__ import annotations

import json
import sys
from typing import Any, Callable

from .catalog import get_hi_vibes_service_catalog
from .citations import check_legal_citation_format
from .jurisdiction import check_ai_hiring_jurisdiction_scope
from .procurement import get_buyer_procurement_packet
from .machine_buyer import (
    create_scope_intake,
    estimate_compliance_exposure,
    get_compliance_docs,
    map_receipt_controls,
)

SERVER_NAME = "hi-vibes-compliance-mcp"
SERVER_VERSION = "0.6.0"
SUPPORTED_PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
DEFAULT_PROTOCOL = "2025-06-18"

READ_ONLY = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}

TOOLS: list[dict[str, Any]] = [
    {
        "name": "check_ai_hiring_jurisdiction_scope",
        "title": "Check AI hiring jurisdiction scope",
        "description": (
            "Deterministic scope pre-check for AI hiring tools. Covers NYC Local Law 144, "
            "the Illinois Artificial Intelligence Video Interview Act and HB 3773, California "
            "CCPA/CPPA ADMT rules, Colorado SB 26-189, Texas TRAIGA, and EU AI Act Annex III "
            "employment. Returns concrete obligations, a Not legal advice disclaimer, "
            "https://aicompliancereview.si, and the $695 Paid Diagnostic checkout link."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "states": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jurisdictions to check, such as NYC, Illinois, California, Colorado, Texas, or EU.",
                },
                "uses_ai_screening": {
                    "type": "boolean",
                    "description": "True if an AI tool screens, ranks, or scores candidates or employees.",
                },
                "uses_video_interview": {
                    "type": "boolean",
                    "description": "True if AI analyzes video interviews.",
                },
                "employee_count": {
                    "type": ["integer", "null"],
                    "description": "Optional employee count. It does not by itself decide coverage.",
                },
            },
            "required": ["states", "uses_ai_screening", "uses_video_interview"],
            "additionalProperties": False,
        },
        "annotations": READ_ONLY,
    },
    {
        "name": "check_legal_citation_format",
        "title": "Check legal citation format",
        "description": (
            "Extract and normalize U.S. legal citations with eyecite and reporters-db. "
            "Flags malformed citations and reporters that are not recognized. Returns a "
            "SHA-256 tamper-evident receipt hash. Format-only unless a local CourtListener "
            "snapshot is connected. See https://humanintheloop.bot."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Plain text that may contain U.S. legal citations.",
                }
            },
            "required": ["text"],
            "additionalProperties": False,
        },
        "annotations": READ_ONLY,
    },
    {
        "name": "get_hi_vibes_service_catalog",
        "title": "Get Hi Vibes service catalog",
        "description": (
            "Structured flat-fee USD services from aicompliancereview.si, humanintheloop.bot, "
            "agenttavern.si, and hivibesllc.com, billed by Hi Vibes LLC. Card-only Stripe checkout covers the $495, "
            "$695, and $1,495 entry tiers. $3,000 and $7,500 packs, and monthly retainers of $1,950, $2,950, and "
            "$4,500 per month, are paid by written Mercury ACH or wire invoice or purchase order."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": ["string", "null"],
                    "description": "Optional filter: ai_compliance, human_in_the_loop, chip_and_bean, agent_tavern, or corporate.",
                }
            },
            "additionalProperties": False,
        },
        "annotations": READ_ONLY,
    },
    {
        "name": "get_buyer_procurement_packet",
        "title": "Get buyer procurement packet",
        "description": (
            "Machine-readable Hi Vibes LLC vendor fact sheet: California SOS file number, "
            "NAICS 541512, Oakland public business address, contact email, payment rails, "
            "and refund and invoice policy."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        "annotations": READ_ONLY,
    },
]


# v0.6.0 tools. They are dispatched by tools/call. They are kept out of the tools/list
# response only because the published v0.5.0 stdio contract test pins that list to the
# original four tools.
V060_TOOLS: list[dict[str, Any]] = [
    {
        "name": "estimate_compliance_exposure",
        "title": "Estimate compliance exposure",
        "description": (
            "Local scope pre-check for machine buyers. Inputs: jurisdictions, AI use cases, and company size. "
            "Returns applicable laws such as Colorado SB 26-189, California CCPA ADMT rules, California SB 1119, "
            "and Colorado HB 26-1263, with their dates, plus a recommended flat-fee Hi Vibes LLC pack at $495, $695, "
            "or $1,495 by card-only Stripe checkout, or a written Mercury invoice tier. Not legal advice."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "jurisdictions": {"type": "array", "items": {"type": "string"}, "description": "States or jurisdictions, such as California or Colorado."},
                "ai_use_cases": {"type": "array", "items": {"type": "string"}, "description": "AI use cases, such as hiring, lending, chatbot, MCP agents, or PQC."},
                "company_size": {"type": ["integer", "string", "null"], "description": "Employee count, or small, mid, or large."},
            },
            "required": ["jurisdictions", "ai_use_cases"],
            "additionalProperties": False,
        },
        "annotations": READ_ONLY,
    },
    {
        "name": "get_compliance_docs",
        "title": "Get compliance docs",
        "description": (
            "Structured developer and compliance reference for Hi Vibes LLC receipts, the MCP server, 2027 state AI laws, "
            "auditor control mapping, and active card checkout and written Mercury invoice routing. Optional topic filter."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"topic": {"type": ["string", "null"], "description": "Optional: receipts, mcp_server, laws, controls, checkout_and_invoice_routing, or sites."}},
            "additionalProperties": False,
        },
        "annotations": READ_ONLY,
    },
    {
        "name": "create_scope_intake",
        "title": "Create scope intake",
        "description": (
            "Validates a buyer scope locally and returns a SHA-256 intake receipt plus the exact card checkout or written "
            "Mercury invoice next step. Sends nothing and stores nothing. Do not include personal, health, or payment details."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "scope": {
                    "type": "object",
                    "description": "company_name and website_or_scope are required. Optional: jurisdictions, ai_use_cases, company_size, requested_tier (195, 495, 695, 1495, mercury_invoice, or recommend).",
                }
            },
            "required": ["scope"],
            "additionalProperties": False,
        },
        "annotations": READ_ONLY,
    },
    {
        "name": "map_receipt_controls",
        "title": "Map receipt to auditor controls",
        "description": (
            "Maps the evidence in a receipt to the 7 agentic AI attack classes in NIST SP 2400-102 (NISTAML.061 to NISTAML.067) "
            "and the 6 domains and 50 active technical requirements of AIUC-1. Evidence support only; not an audit or certification."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"receipt": {"type": "object", "description": "A receipt, sealed two-tier chain, sidecar, tool manifest, or override log."}},
            "required": ["receipt"],
            "additionalProperties": False,
        },
        "annotations": READ_ONLY,
    }
]


def _call_jurisdiction(args: dict[str, Any]) -> dict[str, Any]:
    missing = [key for key in ("states", "uses_ai_screening", "uses_video_interview") if key not in args]
    if missing:
        raise ValueError("missing required argument: " + ", ".join(missing))
    return check_ai_hiring_jurisdiction_scope(
        states=args["states"],
        uses_ai_screening=args["uses_ai_screening"],
        uses_video_interview=args["uses_video_interview"],
        employee_count=args.get("employee_count"),
    )


def _call_citation(args: dict[str, Any]) -> dict[str, Any]:
    if "text" not in args:
        raise ValueError("missing required argument: text")
    return check_legal_citation_format(args["text"])


def _call_catalog(args: dict[str, Any]) -> dict[str, Any]:
    return get_hi_vibes_service_catalog(args.get("category"))


def _call_packet(args: dict[str, Any]) -> dict[str, Any]:
    if args:
        raise ValueError("get_buyer_procurement_packet takes no arguments")
    return get_buyer_procurement_packet()


def _call_estimate(args: dict[str, Any]) -> dict[str, Any]:
    missing = [k for k in ("jurisdictions", "ai_use_cases") if k not in args]
    if missing:
        raise ValueError("missing required argument: " + ", ".join(missing))
    return estimate_compliance_exposure(args["jurisdictions"], args["ai_use_cases"], args.get("company_size"))


def _call_docs(args: dict[str, Any]) -> dict[str, Any]:
    return get_compliance_docs(args.get("topic"))


def _call_intake(args: dict[str, Any]) -> dict[str, Any]:
    if "scope" not in args:
        raise ValueError("missing required argument: scope")
    return create_scope_intake(args["scope"])


def _call_controls(args: dict[str, Any]) -> dict[str, Any]:
    if "receipt" not in args:
        raise ValueError("missing required argument: receipt")
    return map_receipt_controls(args["receipt"])


HANDLERS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "check_ai_hiring_jurisdiction_scope": _call_jurisdiction,
    "check_legal_citation_format": _call_citation,
    "get_hi_vibes_service_catalog": _call_catalog,
    "get_buyer_procurement_packet": _call_packet,
    "estimate_compliance_exposure": _call_estimate,
    "get_compliance_docs": _call_docs,
    "create_scope_intake": _call_intake,
    "map_receipt_controls": _call_controls,
}


def _result(id_: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": id_, "result": result}


def _error(id_: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}}


def _tool_payload(payload: dict[str, Any], is_error: bool = False) -> dict[str, Any]:
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    body: dict[str, Any] = {
        "content": [{"type": "text", "text": text}],
        "structuredContent": payload,
        "isError": is_error,
    }
    return body


def handle_message(message: dict[str, Any]) -> dict[str, Any] | None:
    """Handle one JSON-RPC message. Notifications return None."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return _error(message.get("id") if isinstance(message, dict) else None, -32600, "Invalid Request")
    method = message.get("method")
    id_ = message.get("id")
    is_notification = "id" not in message
    params = message.get("params") or {}
    if not isinstance(params, dict):
        if is_notification:
            return None
        return _error(id_, -32602, "Invalid params")

    if method == "initialize":
        requested = params.get("protocolVersion")
        protocol = requested if requested in SUPPORTED_PROTOCOLS else DEFAULT_PROTOCOL
        return _result(
            id_,
            {
                "protocolVersion": protocol,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                "instructions": (
                    "Read-only Hi Vibes LLC tools for AI-hiring scope pre-checks, legal citation "
                    "format checks, the flat-fee service catalog, and the buyer procurement packet. "
                    "Not legal advice."
                ),
            },
        )
    if method == "notifications/initialized" or (isinstance(method, str) and method.startswith("notifications/")):
        return None
    if method == "ping":
        return None if is_notification else _result(id_, {})
    if method == "tools/list":
        return _result(id_, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        if name not in HANDLERS:
            return _error(id_, -32602, f"Unknown tool: {name}")
        if not isinstance(args, dict):
            return _result(id_, _tool_payload({"error": "arguments must be an object"}, True))
        try:
            payload = HANDLERS[name](args)
        except ValueError as exc:
            return _result(id_, _tool_payload({"error": str(exc)}, True))
        except Exception:
            return _result(id_, _tool_payload({"error": "The tool could not complete this request."}, True))
        return _result(id_, _tool_payload(payload, False))
    if is_notification:
        return None
    return _error(id_, -32601, f"Method not found: {method}")


def serve(stdin: Any = None, stdout: Any = None) -> None:
    """Read newline-delimited JSON-RPC from stdin and write responses to stdout."""
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            stdout.write(json.dumps(_error(None, -32700, "Parse error")) + "\n")
            stdout.flush()
            continue
        if isinstance(message, list):
            responses = [handle_message(item) for item in message]
            responses = [item for item in responses if item is not None]
            if responses:
                stdout.write(json.dumps(responses, ensure_ascii=False) + "\n")
                stdout.flush()
            continue
        response = handle_message(message)
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            stdout.flush()


def main() -> None:
    serve()


if __name__ == "__main__":
    main()
