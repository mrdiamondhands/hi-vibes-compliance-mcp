"""Tests for v0.6.0: verifier parity with pqc-receipt-signer, machine-buyer tools, and control mapping."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from hi_vibes_compliance_mcp import __version__
from hi_vibes_compliance_mcp import receipt_verify as rv
from hi_vibes_compliance_mcp.machine_buyer import (
    AIUC1_ACTIVE,
    create_scope_intake,
    estimate_compliance_exposure,
    get_compliance_docs,
    map_receipt_controls,
)
from hi_vibes_compliance_mcp.server import SERVER_VERSION, V060_TOOLS, handle_message

ROOT = Path(__file__).resolve().parents[1]
V = ROOT / "examples" / "two-tier"


def load(name: str):
    return rv.load_json(V / name)


@pytest.fixture(scope="module")
def keys():
    return {
        "ed": (V / "test-ed25519-public.pem").read_text(),
        "ml": (V / "test-ml-dsa-65-public.pem").read_text(),
        "slh": (V / "test-slh-dsa-shake-128f-public.b64").read_text(),
        "v1": (V / "v1-test-public-key-a.pem").read_text(),
    }


def call(name, args):
    res = handle_message({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})
    return res["result"]["structuredContent"], res["result"]["isError"]


# ---------------------------------------------------------------- version

def test_version_is_061():
    import re
    assert __version__ == "0.6.1"
    assert SERVER_VERSION == "0.6.1"
    m = re.search(r'^version\s*=\s*"([^"]+)"', (ROOT / "pyproject.toml").read_text(), re.M)
    assert m and m.group(1) == "0.6.1"


# ---------------------------------------------------------------- verifier parity

def test_hot_path_chain_from_node_verifies():
    r = rv.verify_hot_path_chain(load("hot-chain.sample.json"))
    assert r["result"] == "PASS", r["errors"]
    assert r["hop_count"] == 3


def test_hot_path_chain_detects_tampering():
    chain = load("hot-chain.sample.json")
    a = copy.deepcopy(chain)
    a["hops"][1]["payload_sha256"] = "f" * 64
    assert rv.verify_hot_path_chain(a)["result"] == "FAIL"
    b = copy.deepcopy(chain)
    b["hops"][2]["parent_digest"] = "0" * 64
    assert rv.verify_hot_path_chain(b)["result"] == "FAIL"
    c = copy.deepcopy(chain)
    c["hops"][0]["signature_b64"] = "AAAA"
    assert rv.verify_hot_path_chain(c)["result"] == "FAIL"


def test_sealed_chain_hybrid_parity(keys):
    r = rv.verify_sealed_chain(load("sealed.sample.json"), keys["ed"], keys["ml"])
    assert r["result"] == "PASS", r["errors"]
    assert r["algorithms"] == {"Ed25519": True, "ML-DSA-65": True}
    assert r["hitl_proof"] == "absent"


def test_sealed_chain_with_anti_rubber_stamp_hitl_proof(keys):
    sealed = load("sealed-with-hitl.sample.json")
    r = rv.verify_sealed_chain(sealed, keys["ed"], keys["ml"])
    assert r["result"] == "PASS", r["errors"]
    assert r["hitl_proof"] == "PASS"
    for field, value in (("payload_hash", sealed["hot_chain"]["hops"][0]["payload_sha256"]), ("reviewer_dwell_ms", 1), ("override_authority", "Someone else")):
        bad = copy.deepcopy(sealed)
        bad["hitl_proof"][field] = value
        assert rv.verify_sealed_chain(bad, keys["ed"], keys["ml"])["result"] == "FAIL", field
    missing = copy.deepcopy(sealed)
    del missing["hitl_proof"]["override_authority"]
    assert rv.verify_sealed_chain(missing, keys["ed"], keys["ml"])["result"] == "FAIL"


def test_sealed_chain_fails_with_wrong_key_or_changed_time(keys):
    sealed = load("sealed.sample.json")
    assert rv.verify_sealed_chain(sealed, keys["ed"], keys["v1"])["result"] == "FAIL"
    bad = copy.deepcopy(sealed)
    bad["signed_at_utc"] = "2026-12-28T20:00:01Z"
    assert rv.verify_sealed_chain(bad, keys["ed"], keys["ml"])["result"] == "FAIL"
    dropped = copy.deepcopy(sealed)
    dropped["signatures"] = [s for s in dropped["signatures"] if s["signature_algorithm"] != "Ed25519"]
    assert rv.verify_sealed_chain(dropped, keys["ed"], keys["ml"])["result"] == "FAIL"


def test_hybrid_sidecars_from_node_verify(keys):
    for target, sidecar in (("cbom-attestation.sample.json", "cbom-attestation.hybrid.sig.json"), ("human-approval.sample.json", "human-approval.hybrid.sig.json")):
        r = rv.verify_hybrid_sidecar(load(target), load(sidecar), keys["ed"], keys["ml"])
        assert r["result"] == "PASS", r["errors"]
        changed = load(target)
        changed["_tamper"] = True
        assert rv.verify_hybrid_sidecar(changed, load(sidecar), keys["ed"], keys["ml"])["result"] == "FAIL"


def test_v11_ml_dsa_sidecar_parity(keys):
    r = rv.verify_v11_sidecar(load("v1-receipt.json"), load("v1-receipt-node.sig.json"), keys["v1"])
    assert r["result"] == "PASS", r["errors"]
    assert r["key_trust"] == "trusted-key-matched"


def test_pure_python_ed25519_matches(keys):
    import base64
    sealed = load("sealed.sample.json")
    entry = next(s for s in sealed["signatures"] if s["signature_algorithm"] == "Ed25519")
    msg = rv._seal_statement(sealed, entry)
    pk = rv.decode_ed25519_public(keys["ed"])
    sig = base64.b64decode(entry["signature_b64"])
    assert rv._ed25519_verify_pure(sig, msg, pk) is True
    assert rv._ed25519_verify_pure(sig, msg + b"x", pk) is False


def test_scitt_export_and_cold_archive_binding(keys):
    sealed = load("sealed-with-hitl.sample.json")
    s = rv.verify_scitt_export(load("scitt-export.sample.json"), sealed)
    assert s["result"] == "PASS", s["errors"]
    assert s["sealed_binding"] == "matched"
    changed = load("scitt-export.sample.json")
    changed["x402_payment_ref"] = "x402:other"
    assert rv.verify_scitt_export(changed)["result"] == "FAIL"
    a = rv.check_cold_archive_envelope(load("cold-archive.sample.json"), sealed, keys["slh"])
    assert a["result"] == "PASS", a["errors"]
    assert a["sealed_binding"] == "matched"
    assert a["slh_dsa_signature"] == "not-checked"
    assert rv.check_cold_archive_envelope(load("cold-archive.sample.json"), load("sealed.sample.json"))["sealed_binding"] == "mismatch"


def test_duplicate_keys_rejected():
    with pytest.raises(rv.VerifyError):
        rv.parse_json_strict('{"a": 1, "a": 2}')


# ---------------------------------------------------------------- machine-buyer tools

def test_estimate_matches_2027_laws_and_recommends_invoice_for_broad_scope():
    r = estimate_compliance_exposure(["California", "CO"], ["hiring", "chatbot"], 20)
    ids = {law["id"] for law in r["applicable_laws"]}
    assert ids == {"co_sb_26_189", "ca_ccpa_admt", "ca_sb_1119", "co_hb_26_1263"}
    sb1119 = next(law for law in r["applicable_laws"] if law["id"] == "ca_sb_1119")
    assert sb1119["applies_from"] == "2027-07-01"
    assert r["recommended_pack"]["tier"] == "mercury_invoice"
    assert r["recommended_pack"]["checkout_url"] is None


def test_estimate_recommends_entry_tiers():
    one = estimate_compliance_exposure(["Colorado"], ["hiring"], 10)
    assert [law["id"] for law in one["applicable_laws"]] == ["co_sb_26_189"]
    assert one["recommended_pack"]["price_usd"] == 695
    none = estimate_compliance_exposure(["Texas"], ["mcp agents"], 10)
    assert none["applicable_law_count"] == 0
    assert none["recommended_pack"]["price_usd"] == 495
    mid = estimate_compliance_exposure(["California"], ["hiring"], "mid")
    assert mid["recommended_pack"]["price_usd"] == 1495
    assert mid["recommended_pack"]["checkout_url"].startswith("https://buy.stripe.com/")
    pqc = estimate_compliance_exposure(["Texas"], ["pqc"], 5)
    assert "PQC" in pqc["recommended_pack"]["pack"]


def test_estimate_rejects_bad_inputs():
    with pytest.raises(ValueError):
        estimate_compliance_exposure([], ["hiring"])
    with pytest.raises(ValueError):
        estimate_compliance_exposure(["CO"], [])
    with pytest.raises(ValueError):
        estimate_compliance_exposure(["CO"], ["hiring"], -1)


def test_get_compliance_docs_routes_payments():
    d = get_compliance_docs()
    routing = d["docs"]["checkout_and_invoice_routing"]
    assert len(routing["card_only_stripe"]) == 6
    assert routing["written_invoice"]["route"] == "written_mercury_invoice_or_po"
    blob = json.dumps(d).lower()
    assert "cash app" not in blob
    assert get_compliance_docs("receipts")["docs"].keys() == {"receipts"}
    with pytest.raises(ValueError):
        get_compliance_docs("nope")


def test_scope_intake_returns_receipt_and_next_step():
    scope = {"company_name": "Acme", "website_or_scope": "acme.example", "jurisdictions": ["CO"], "ai_use_cases": ["hiring"]}
    r = create_scope_intake(scope)
    assert r["accepted"] is True
    assert r["stored"] is False and r["sent"] is False
    assert len(r["intake_receipt"]["intake_sha256"]) == 64
    assert r["intake_receipt"]["intake_sha256"] == create_scope_intake(dict(scope))["intake_receipt"]["intake_sha256"]
    assert r["next_step"]["checkout_url"] == "https://buy.stripe.com/aFabJ00tv9f1cVW1vt3ks1I"
    inv = create_scope_intake({**scope, "requested_tier": "mercury_invoice"})
    assert inv["next_step"]["payment_route"] == "written_mercury_invoice_or_po"
    pqc = create_scope_intake({**scope, "ai_use_cases": ["pqc"], "requested_tier": "$1,495"})
    assert pqc["next_step"]["checkout_url"] == "https://buy.stripe.com/dRm6oG1xz8aXcVW7TR3kt3p"


def test_scope_intake_rejects_pii_and_unknown_fields():
    r = create_scope_intake({"company_name": "Acme jane@example.com", "website_or_scope": "acme.example", "requested_tier": "695"})
    assert r["accepted"] is False
    assert any("email" in e for e in r["errors"])
    r2 = create_scope_intake({"company_name": "Acme", "website_or_scope": "acme.example", "ssn": "x", "requested_tier": "695"})
    assert r2["accepted"] is False
    r3 = create_scope_intake({"company_name": "Acme", "website_or_scope": "card 4111 1111 1111 1111", "requested_tier": "695"})
    assert r3["accepted"] is False


# ---------------------------------------------------------------- control mapping

def test_control_mapping_covers_7_classes_6_domains_50_requirements():
    m = map_receipt_controls(load("sealed-with-hitl.sample.json"))
    assert m["nist_sp_2400_102"]["attack_class_count"] == 7
    assert m["aiuc_1"]["domain_count"] == 6
    assert m["aiuc_1"]["active_requirement_count"] == 50
    assert len(AIUC1_ACTIVE) == 50 and len(set(AIUC1_ACTIVE)) == 50
    names = {e["evidence"] for e in m["evidence_detected"]}
    assert {"anti_rubber_stamp", "delegation_chain", "signature_sidecar"} <= names
    assert {"C007", "D003", "E004", "E015"} <= set(m["aiuc_1"]["requirements_with_evidence"])
    statuses = {c["id"]: c["status"] for c in m["nist_sp_2400_102"]["attack_classes"]}
    assert statuses["NISTAML.061"] == "evidence-present"
    with pytest.raises(ValueError):
        map_receipt_controls(["not", "an", "object"])


# ---------------------------------------------------------------- MCP dispatch

def test_v060_tools_dispatch_through_tools_call():
    assert [t["name"] for t in V060_TOOLS] == ["estimate_compliance_exposure", "get_compliance_docs", "create_scope_intake", "map_receipt_controls"]
    assert all(t["annotations"]["readOnlyHint"] is True for t in V060_TOOLS)
    payload, err = call("estimate_compliance_exposure", {"jurisdictions": ["Colorado"], "ai_use_cases": ["hiring"]})
    assert err is False and payload["applicable_law_count"] == 1
    payload, err = call("estimate_compliance_exposure", {"jurisdictions": ["Colorado"]})
    assert err is True
    payload, err = call("get_compliance_docs", {})
    assert err is False and "docs" in payload
    payload, err = call("create_scope_intake", {"scope": {"company_name": "Acme", "website_or_scope": "acme.example", "requested_tier": "495"}})
    assert err is False and payload["accepted"] is True
    payload, err = call("map_receipt_controls", {"receipt": load("hot-chain.sample.json")})
    assert err is False and payload["tool"] == "map_receipt_controls"


def test_new_modules_have_clean_wording():
    import re
    import base64
    banned = re.compile(base64.b64decode("XGIoVHJhY2V3ZWxsfE1hZXN0cm98UGl0Y2hTbWl0aHxSZXBvcnRlcnxQcm9iZXxTZWFsd3JpZ2h0fENoaXB8QmVhbnxXT1JNfGltbXV0YWJsZSlcYnxjYXNoXHMqYXBw").decode("utf-8"), re.I)
    for rel in ("src/hi_vibes_compliance_mcp/machine_buyer.py", "src/hi_vibes_compliance_mcp/receipt_verify.py", "src/hi_vibes_compliance_mcp/server.py"):
        text = (ROOT / rel).read_text()
        if rel.endswith("server.py"):
            text = text[text.index("V060_TOOLS"):]
        assert not banned.search(text), rel
