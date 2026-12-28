"""Tests for the Hi Vibes LLC compliance MCP server."""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from hi_vibes_compliance_mcp.catalog import get_hi_vibes_service_catalog
from hi_vibes_compliance_mcp.citations import check_legal_citation_format
from hi_vibes_compliance_mcp.jurisdiction import check_ai_hiring_jurisdiction_scope
from hi_vibes_compliance_mcp.procurement import get_buyer_procurement_packet
from hi_vibes_compliance_mcp.server import handle_message

ROOT = Path(__file__).resolve().parents[1]
DIAGNOSTIC = "https://buy.stripe.com/aFabJ00tv9f1cVW1vt3ks1I"
DUAL_PERSPECTIVE_LINKS = {
    "https://buy.stripe.com/dRm00ifopcrd9JKeif3kt2t",
    "https://buy.stripe.com/14AcN4dghcrdbRS7TR3kt2u",
}
OFF_LADDER = ("$149", "$199", "$349", "$750", "$995", "$1,250", "$2,000", "$3,500", "$15", "$39", "USDC", "X Money", "Cash App")


def test_nyc_screening_in_scope():
    result = check_ai_hiring_jurisdiction_scope(["NYC"], True, False, 25)
    ids = result["in_scope_law_ids"]
    assert "nyc-ll144" in ids
    law = next(item for item in result["laws"] if item["law_id"] == "nyc-ll144")
    assert any("bias audit" in item.lower() for item in law["obligations"])
    assert any("10 business days" in item for item in law["obligations"])
    assert "Not legal advice" in result["disclaimer"]
    assert result["learn_more"] == "https://aicompliancereview.si"
    assert result["paid_diagnostic"]["checkout_url"] == DIAGNOSTIC
    assert result["paid_diagnostic"]["price_usd"] == 695


def test_illinois_video_covers_aipa_and_hb3773():
    result = check_ai_hiring_jurisdiction_scope(["Illinois"], False, True, None)
    assert "illinois-aipa" in result["in_scope_law_ids"]
    assert "illinois-hb3773" in result["in_scope_law_ids"]


def test_illinois_screening_without_video_skips_aipa():
    result = check_ai_hiring_jurisdiction_scope(["IL"], True, False, None)
    assert "illinois-hb3773" in result["in_scope_law_ids"]
    assert "illinois-aipa" not in result["in_scope_law_ids"]


def test_california_colorado_texas_eu():
    result = check_ai_hiring_jurisdiction_scope(
        ["California", "Colorado", "Texas", "EU"], True, False, 200
    )
    ids = set(result["in_scope_law_ids"])
    assert "california-cppa-admt" in ids
    assert "california-crd-employment-ads" in ids
    assert "colorado-sb26-189" in ids
    assert "texas-traiga" in ids
    assert "eu-ai-act-annex-iii-employment" in ids
    colorado = next(item for item in result["laws"] if item["law_id"] == "colorado-sb26-189")
    assert "January 1, 2027" in colorado["status"]
    eu = next(item for item in result["laws"] if item["law_id"] == "eu-ai-act-annex-iii-employment")
    assert "December 2, 2027" in eu["status"]


def test_no_ai_use_is_not_in_scope():
    result = check_ai_hiring_jurisdiction_scope(["Texas"], False, False, 10)
    assert result["in_scope_law_ids"] == []
    assert result["laws"][0]["in_scope"] is False


def test_new_york_state_notes_city_law():
    result = check_ai_hiring_jurisdiction_scope(["New York"], True, False, None)
    law = next(item for item in result["laws"] if item["law_id"] == "nyc-ll144")
    assert any("New York City" in note for note in law["notes"])


def test_unrecognized_jurisdiction():
    result = check_ai_hiring_jurisdiction_scope(["Atlantis"], True, False, None)
    assert result["unrecognized_jurisdictions"] == ["Atlantis"]
    assert result["laws"] == []


def test_jurisdiction_rejects_bad_inputs():
    with pytest.raises(ValueError):
        check_ai_hiring_jurisdiction_scope([], True, False, None)
    with pytest.raises(ValueError):
        check_ai_hiring_jurisdiction_scope(["NYC"], "yes", False, None)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        check_ai_hiring_jurisdiction_scope(["NYC"], True, False, -1)


def test_citation_normalizes_known_reporter():
    result = check_legal_citation_format(
        "Brown v. Board of Education, 347 U.S. 483 (1954). See also 576 U. S. 644 (2015)."
    )
    statuses = {item["citation"]: item for item in result["citations"]}
    assert statuses["347 U.S. 483"]["status"] == "FORM_VALID"
    assert statuses["576 U. S. 644"]["normalized_citation"] == "576 U.S. 644"
    assert result["snapshot_connected"] is False
    assert "Format-only" in result["scope_note"]
    assert result["learn_more"] == "https://humanintheloop.bot"
    assert len(result["receipt"]["receipt_sha256"]) == 64
    again = check_legal_citation_format(
        "Brown v. Board of Education, 347 U.S. 483 (1954). See also 576 U. S. 644 (2015)."
    )
    assert again["receipt"]["receipt_sha256"] == result["receipt"]["receipt_sha256"]


def test_citation_flags_unknown_reporter():
    result = check_legal_citation_format("See 999 F.9d 1 (2020).")
    assert any(item["status"] == "REPORTER_MISMATCH" for item in result["citations"])


def test_citation_receipt_changes_when_text_changes():
    first = check_legal_citation_format("347 U.S. 483 (1954)")
    second = check_legal_citation_format("410 U.S. 113 (1973)")
    assert first["receipt"]["receipt_sha256"] != second["receipt"]["receipt_sha256"]


def test_citation_rejects_empty():
    with pytest.raises(ValueError):
        check_legal_citation_format("   ")


def test_optional_snapshot_lookup(tmp_path, monkeypatch):
    db = tmp_path / "snapshot.sqlite"
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE citations (volume TEXT, reporter TEXT, reporter_key TEXT, page TEXT, case_name TEXT)"
    )
    conn.execute("CREATE TABLE meta (key TEXT, value TEXT)")
    conn.execute("INSERT INTO meta VALUES ('snapshot_date', '2026-09-30')")
    conn.execute(
        "INSERT INTO citations VALUES ('347', 'U.S.', 'us', '483', 'Brown v. Board of Education')"
    )
    conn.commit()
    conn.close()
    monkeypatch.setenv("HI_VIBES_COURTLISTENER_INDEX", str(db))
    result = check_legal_citation_format("347 U.S. 483 (1954). 410 U.S. 113 (1973).")
    assert result["snapshot_connected"] is True
    by_cite = {item["normalized_citation"]: item for item in result["citations"]}
    assert by_cite["347 U.S. 483"]["existence_check"] == "FOUND_IN_SNAPSHOT"
    assert by_cite["410 U.S. 113"]["existence_check"] == "NOT_FOUND_IN_SNAPSHOT"
    assert result["snapshot"]["snapshot_date"] == "2026-09-30"


def test_catalog_includes_dual_perspective_links_and_payment_options():
    result = get_hi_vibes_service_catalog(None)
    links = {item.get("checkout_url") for item in result["services"]}
    assert DUAL_PERSPECTIVE_LINKS <= links
    assert DIAGNOSTIC in links
    blob = json.dumps(result)
    assert "Card-only Stripe checkout for the $495, $695, and $1,495 entry tiers." in blob
    assert "3% Mercury ACH or wire discount" in blob
    assert "$1,950, $2,950, and $4,500 per month" in blob
    for term in OFF_LADDER:
        assert term not in blob
    assert "cash" not in blob.lower()
    sites = {item["site"] for item in result["services"]}
    assert {"aicompliancereview.si", "agenttavern.si", "hivibesllc.com"} <= sites
    assert set(result["sites"]) == {"aicompliancereview.si", "humanintheloop.bot", "agenttavern.si", "hivibesllc.com"}
    assert result["service_count"] == 7


def test_catalog_category_filter():
    result = get_hi_vibes_service_catalog("dual_perspective_red_team_review")
    assert result["service_count"] == 2
    assert all(item["category"] == "dual_perspective_red_team_review" for item in result["services"])
    prices = sorted(item["price_usd"] for item in result["services"])
    assert prices == [495, 695]


def test_catalog_unknown_category():
    with pytest.raises(ValueError):
        get_hi_vibes_service_catalog("not-a-category")


def test_procurement_packet():
    packet = get_buyer_procurement_packet()
    assert packet["california_sos_file_number"] == "202460414262"
    assert packet["naics_primary"] == "541512"
    assert packet["public_business_address"] == "1999 Harrison St, Suite 1800, PMB 9007, Oakland, CA 94612"
    assert packet["email"] == "hivibes@agenttavern.si"
    blob = json.dumps(packet).lower()
    assert "insurance" not in blob
    assert "cash" not in blob
    packet_blob = json.dumps(packet)
    assert "Card-only Stripe checkout for the $495, $695, and $1,495 entry tiers." in packet_blob
    assert "written Mercury ACH or wire invoice or purchase order" in packet_blob
    for term in OFF_LADDER:
        assert term not in packet_blob


def test_initialize_and_tools_list():
    init = handle_message(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}},
        }
    )
    assert init["result"]["serverInfo"]["name"] == "hi-vibes-compliance-mcp"
    assert init["result"]["protocolVersion"] == "2025-06-18"
    listed = handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = [tool["name"] for tool in listed["result"]["tools"]]
    assert names == [
        "check_ai_hiring_jurisdiction_scope",
        "check_legal_citation_format",
        "get_hi_vibes_service_catalog",
        "get_buyer_procurement_packet",
        "estimate_compliance_exposure",
        "get_compliance_docs",
        "create_scope_intake",
        "map_receipt_controls",
    ]
    assert all(tool["annotations"]["readOnlyHint"] is True for tool in listed["result"]["tools"])


def test_tools_call_and_unknown_tool():
    called = handle_message(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "get_buyer_procurement_packet", "arguments": {}},
        }
    )
    assert called["result"]["isError"] is False
    assert called["result"]["structuredContent"]["legal_name"] == "Hi Vibes LLC"
    bad = handle_message(
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "check_ai_hiring_jurisdiction_scope",
                "arguments": {"states": [], "uses_ai_screening": True, "uses_video_interview": False},
            },
        }
    )
    assert bad["result"]["isError"] is True
    unknown = handle_message(
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "nope", "arguments": {}}}
    )
    assert unknown["error"]["code"] == -32602


def test_stdio_roundtrip():
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    proc = subprocess.run(
        [sys.executable, "-m", "hi_vibes_compliance_mcp"],
        input="\n".join(
            [
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "initialize",
                        "params": {
                            "protocolVersion": "2024-11-05",
                            "capabilities": {},
                            "clientInfo": {"name": "pytest", "version": "0"},
                        },
                    }
                ),
                json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 3,
                        "method": "tools/call",
                        "params": {
                            "name": "check_legal_citation_format",
                            "arguments": {"text": "347 U.S. 483 (1954)"},
                        },
                    }
                ),
            ]
        )
        + "\n",
        text=True,
        capture_output=True,
        env=env,
        check=False,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    lines = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    assert len(lines) == 3
    assert lines[0]["result"]["protocolVersion"] == "2024-11-05"
    assert [tool["name"] for tool in lines[1]["result"]["tools"]] == [
        "check_ai_hiring_jurisdiction_scope",
        "check_legal_citation_format",
        "get_hi_vibes_service_catalog",
        "get_buyer_procurement_packet",
        "estimate_compliance_exposure",
        "get_compliance_docs",
        "create_scope_intake",
        "map_receipt_controls",
    ]
    payload = lines[2]["result"]["structuredContent"]
    assert payload["citations"][0]["status"] == "FORM_VALID"
    assert payload["snapshot_connected"] is False


def test_server_json_manifest():
    manifest = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "com.hivibesllc/hi-vibes-compliance-mcp"
    assert manifest["version"] == "0.5.0"
    assert "packages" not in manifest
    assert manifest["remotes"][0]["type"] == "streamable-http"
    assert manifest["remotes"][0]["url"] == "https://mcp.hivibesllc.com/mcp"
    assert len(manifest["description"]) <= 100
