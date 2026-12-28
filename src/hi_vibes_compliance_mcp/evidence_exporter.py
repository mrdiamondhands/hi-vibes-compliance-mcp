"""Evidence exporter for SHA-256 hash-chained tamper-evident receipts.

Converts a receipt chain into buyer-ready evidence files:

1. ``vanta-drata-evidence-bundle.json`` - a JSON evidence bundle shaped for
   manual upload as custom evidence in GRC tools such as Vanta or Drata
   (SOC 2 / AI-CAIQ operational proof over a 90-day window).
2. ``owasp-agentic-evidence.json`` - records aligned to the OWASP
   Agentic-Evidence evidence model (agent identity, tool calls,
   authorization / policy decisions, human oversight, data touch).
3. ``retention-archive-manifest.json`` - a self-owned archive manifest with
   a 4-year retain-until date (California ADMT 4 years, Colorado 3 years),
   SHA-256 of every archived file, and the chain head.
4. With ``--sarif``, a runtime receipt appended to the chain that records the
   SHA-256 digest of a pre-deploy SARIF scan (for example from Agent Audit
   Kit, Cisco MCP Scanner, or NVIDIA SkillSpector), linking the static scan
   to the runtime trail.

Supported inputs:
- v1 receipt chains (``receipts`` with ``receipt_hash`` / ``prev_hash``), and
- decision-chain receipts from the hosted v0.5.0 server
  (``receipts`` with ``receipt_sha256`` / ``prev_receipt_sha256``).

Standard library only. Read-only with respect to the input file.

Usage:
    python -m hi_vibes_compliance_mcp.evidence_exporter export --chain chain.json --out-dir out [--sarif scan.sarif.json]

SHA-256 hash-chained tamper-evident receipts; not a SEC Rule 17a-4 compliant
recordkeeping archive. Not legal advice.
"""
from __future__ import annotations

import argparse
import copy
import datetime as _dt
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

RECORDKEEPING_NOTE = (
    "SHA-256 hash-chained tamper-evident receipts; not a SEC Rule 17a-4 compliant recordkeeping archive."
)
GENESIS = "0" * 64
WINDOW_DAYS = 90
RETENTION_YEARS = 4
COLORADO_YEARS = 3
SARIF_REF_PREFIX = "predeploy-sarif:"


class EvidenceError(ValueError):
    """Input or chain error."""


def canonical_bytes(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_json(obj: Any) -> str:
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_json(path: str | Path) -> Any:
    def no_dupes(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for k, v in pairs:
            if k in out:
                raise EvidenceError(f"{path}: duplicate object key {k!r}")
            out[k] = v
        return out

    try:
        return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=no_dupes)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EvidenceError(f"cannot read {path}: {exc}") from exc


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def parse_utc(value: str) -> _dt.datetime:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise EvidenceError(f"timestamp must be UTC ending in Z: {value!r}")
    try:
        return _dt.datetime.fromisoformat(value[:-1]).replace(tzinfo=_dt.timezone.utc)
    except ValueError as exc:
        raise EvidenceError(f"invalid timestamp {value!r}") from exc


def fmt_utc(value: _dt.datetime) -> str:
    return value.astimezone(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def add_years(value: _dt.datetime, years: int) -> _dt.datetime:
    try:
        return value.replace(year=value.year + years)
    except ValueError:  # Feb 29
        return value.replace(year=value.year + years, day=28)


# ---------------------------------------------------------------- chain checks

def detect_chain_format(chain: Any) -> str:
    if not isinstance(chain, dict) or not isinstance(chain.get("receipts"), list) or not chain["receipts"]:
        raise EvidenceError("chain must be a JSON object with a non-empty 'receipts' array")
    first = chain["receipts"][0]
    if isinstance(first, dict) and "receipt_sha256" in first and "prev_receipt_sha256" in first:
        return "decision-chain"
    if isinstance(first, dict) and "receipt_hash" in first and "prev_hash" in first:
        return "v1"
    raise EvidenceError("unrecognized receipt format (need receipt_hash/prev_hash or receipt_sha256/prev_receipt_sha256)")


def _fields(fmt: str) -> tuple[str, str, str]:
    if fmt == "decision-chain":
        return "receipt_sha256", "prev_receipt_sha256", "recorded_at_utc"
    return "receipt_hash", "prev_hash", "recorded_at"


def verify_chain(chain: Any) -> dict[str, Any]:
    """Recompute every receipt hash and check every link. Returns a report."""
    fmt = detect_chain_format(chain)
    hash_key, prev_key, _ = _fields(fmt)
    errors: list[str] = []
    receipts = chain["receipts"]
    prev = None
    for i, r in enumerate(receipts):
        if not isinstance(r, dict):
            errors.append(f"receipt {i} is not an object")
            continue
        body = {k: v for k, v in r.items() if k != hash_key}
        if sha256_json(body) != r.get(hash_key):
            errors.append(f"receipt {i}: {hash_key} does not match the recomputed SHA-256")
        if fmt == "v1" and "payload" in r and "payload_sha256" in r:
            if sha256_json(r["payload"]) != r["payload_sha256"]:
                errors.append(f"receipt {i}: payload_sha256 does not match the payload")
        expected_prev = GENESIS if i == 0 else prev
        if expected_prev is not None and r.get(prev_key) != expected_prev:
            errors.append(f"receipt {i}: {prev_key} does not link to the previous receipt")
        prev = r.get(hash_key)
    if "head_hash" in chain and chain["head_hash"] != receipts[-1].get(hash_key):
        errors.append("head_hash does not match the last receipt")
    if fmt == "v1" and "receipt_count" in chain and chain["receipt_count"] != len(receipts):
        errors.append("receipt_count does not match the number of receipts")
    return {
        "format": fmt,
        "result": "PASS" if not errors else "FAIL",
        "receipt_count": len(receipts),
        "head_hash": receipts[-1].get(hash_key) if isinstance(receipts[-1], dict) else None,
        "errors": errors,
    }


# ---------------------------------------------------------------- normalization

def _human_review(r: dict[str, Any], fmt: str) -> dict[str, Any] | None:
    if fmt == "decision-chain":
        ho = r.get("human_override")
        if isinstance(ho, dict) and ho.get("override") is True:
            return {
                "reviewed": True,
                "action": ho.get("override_action"),
                "reviewer_id": ho.get("approver_id"),
                "reviewer_role": ho.get("approver_role"),
                "reviewed_at_utc": ho.get("timestamp_utc"),
            }
        return None
    if r.get("event_type") in ("human_review", "human_override"):
        payload = r.get("payload") if isinstance(r.get("payload"), dict) else {}
        return {
            "reviewed": True,
            "action": payload.get("decision"),
            "reviewer_id": payload.get("reviewer_id"),
            "reviewer_role": payload.get("reviewer_role"),
            "reviewed_at_utc": r.get("recorded_at"),
        }
    return None


def normalize(chain: Any) -> list[dict[str, Any]]:
    fmt = detect_chain_format(chain)
    hash_key, prev_key, time_key = _fields(fmt)
    out = []
    for i, r in enumerate(chain["receipts"]):
        item: dict[str, Any] = {
            "index": i,
            "receipt_id": r.get("receipt_id"),
            "recorded_at_utc": r.get(time_key),
            "receipt_sha256": r.get(hash_key),
            "prev_receipt_sha256": r.get(prev_key),
            "human_review": _human_review(r, fmt),
        }
        if fmt == "decision-chain":
            item["step_type"] = r.get("step_type")
            agent = r.get("agent_identity") if isinstance(r.get("agent_identity"), dict) else {}
            owner = r.get("named_owner") if isinstance(r.get("named_owner"), dict) else {}
            item["agent_id"] = agent.get("agent_id")
            item["named_owner"] = owner.get("owner_name")
            tc = r.get("tool_call") if isinstance(r.get("tool_call"), dict) else {}
            item["tool_call"] = (
                {"tool_name": tc.get("tool_name"), "target": tc.get("target"), "outcome": tc.get("outcome"),
                 "parameters_digest_sha256": tc.get("parameters_digest_sha256")}
                if tc.get("occurred") else None
            )
            pe = r.get("policy_evaluation") if isinstance(r.get("policy_evaluation"), dict) else {}
            item["policy_decision"] = (
                {"rule_set_id": pe.get("rule_set_id"), "rule_id": pe.get("rule_id"), "decision": pe.get("decision")}
                if pe.get("occurred") else None
            )
            dt = r.get("data_touch") if isinstance(r.get("data_touch"), dict) else {}
            item["data_touch"] = (
                {"resource": dt.get("resource"), "access": dt.get("access"), "scope_classification": dt.get("scope_classification")}
                if dt.get("occurred") else None
            )
            pd = r.get("prompt_digest") if isinstance(r.get("prompt_digest"), dict) else {}
            ref = pd.get("prompt_ref")
            item["predeploy_scan"] = (
                {"sarif_sha256": pd.get("digest_sha256"), "scanner": ref[len(SARIF_REF_PREFIX):]}
                if isinstance(ref, str) and ref.startswith(SARIF_REF_PREFIX) else None
            )
        else:
            item["step_type"] = r.get("event_type")
            item["tenant_id"] = r.get("tenant_id")
            item["payload_sha256"] = r.get("payload_sha256")
            payload = r.get("payload") if isinstance(r.get("payload"), dict) else {}
            item["predeploy_scan"] = payload.get("predeploy_scan") if isinstance(payload.get("predeploy_scan"), dict) else None
        out.append(item)
    return out


# ---------------------------------------------------------------- SARIF link

def summarize_sarif(path: str | Path) -> dict[str, Any]:
    sarif = load_json(path)
    if not isinstance(sarif, dict) or not isinstance(sarif.get("runs"), list):
        raise EvidenceError(f"{path}: not a SARIF log (missing 'runs' array)")
    scanners = []
    results = 0
    levels: dict[str, int] = {}
    for run in sarif["runs"]:
        driver = ((run or {}).get("tool") or {}).get("driver") or {}
        if isinstance(driver.get("name"), str):
            scanners.append(driver["name"] + (" " + driver["version"] if isinstance(driver.get("version"), str) else ""))
        for res in (run or {}).get("results") or []:
            results += 1
            level = res.get("level", "warning") if isinstance(res, dict) else "warning"
            levels[level] = levels.get(level, 0) + 1
    return {
        "format": "SARIF",
        "sarif_version": sarif.get("version"),
        "scanners": scanners,
        "result_count": results,
        "results_by_level": dict(sorted(levels.items())),
        "sarif_sha256": sha256_file(path),
        "sarif_canonical_sha256": sha256_json(sarif),
    }


def link_sarif(chain: Any, sarif_path: str | Path, recorded_at: str | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return a new chain with one runtime receipt appended that records the SARIF digest."""
    report = verify_chain(chain)
    if report["result"] != "PASS":
        raise EvidenceError("input chain does not verify: " + "; ".join(report["errors"]))
    scan = summarize_sarif(sarif_path)
    fmt = report["format"]
    new_chain = copy.deepcopy(chain)
    receipts = new_chain["receipts"]
    last = receipts[-1]
    when = recorded_at or fmt_utc(_dt.datetime.now(_dt.timezone.utc))
    parse_utc(when)
    n = len(receipts)
    scanner = ", ".join(scan["scanners"]) or "unknown scanner"
    if fmt == "decision-chain":
        receipt: dict[str, Any] = {
            "schema_version": last.get("schema_version", "decision-chain-receipt-0.5.0"),
            "receipt_id": f"dcr-predeploy-link-{n + 1:06d}",
            "chain_id": last.get("chain_id"),
            "sequence": (last["sequence"] + 1) if isinstance(last.get("sequence"), int) else n + 1,
            "recorded_at_utc": when,
            "step_type": "other",
            "prompt_digest": {
                "digest_sha256": scan["sarif_sha256"],
                "digest_of": "redacted_summary",
                "redacted_summary": f"Pre-deploy SARIF scan digest ({scanner}); {scan['result_count']} result(s). Linked to the runtime chain.",
                "contains_raw_prompt": False,
                "prompt_ref": SARIF_REF_PREFIX + scanner,
            },
            "tool_call": {"occurred": False},
            "policy_evaluation": {"occurred": False},
            "data_touch": {"occurred": False},
            "human_override": {"override": False},
            "agent_identity": copy.deepcopy(last.get("agent_identity")),
            "named_owner": copy.deepcopy(last.get("named_owner")),
            "prev_receipt_sha256": last["receipt_sha256"],
            "hash_algorithm": "sha256",
            "canonicalization": last.get(
                "canonicalization",
                "sha256-compliance-receipts v1 canonical JSON (sorted keys by Unicode code point, no extra whitespace, integers only)",
            ),
            "receipt_notice": "SHA-256 hash-chained tamper-evident receipt; not a SEC Rule 17a-4 compliant recordkeeping archive",
        }
        receipt["receipt_sha256"] = sha256_json(receipt)
        hash_key = "receipt_sha256"
    else:
        payload = {
            "event": "predeploy_scan_linked",
            "predeploy_scan": {k: scan[k] for k in ("format", "sarif_version", "scanners", "result_count", "results_by_level", "sarif_sha256", "sarif_canonical_sha256")},
        }
        receipt = {
            "schema_version": last.get("schema_version", "1.0"),
            "receipt_id": f"rcpt_predeploy_link_{n:04d}",
            "sequence": (last["sequence"] + 1) if isinstance(last.get("sequence"), int) else n,
            "prev_hash": last["receipt_hash"],
            "recorded_at": when,
            "event_type": "predeploy_scan_link",
            "payload": payload,
            "payload_sha256": sha256_json(payload),
            "hash_algorithm": "sha256",
            "recordkeeping_note": last.get(
                "recordkeeping_note",
                "SHA-256 hash-chained tamper-evident receipts, not a SEC Rule 17a-4 compliant recordkeeping archive.",
            ),
            "scope": last.get("scope", "A documented human-review record, not legal advice or a certification."),
        }
        if "tenant_id" in last:
            receipt["tenant_id"] = last["tenant_id"]
        receipt["receipt_hash"] = sha256_json(receipt)
        hash_key = "receipt_hash"
    receipts.append(receipt)
    if "head_hash" in new_chain:
        new_chain["head_hash"] = receipt[hash_key]
    if "receipt_count" in new_chain:
        new_chain["receipt_count"] = len(receipts)
    link = {
        "predeploy_scan": scan,
        "runtime_receipt_sha256": receipt[hash_key],
        "runtime_receipt_index": n,
        "linked_from_receipt_sha256": last[hash_key],
    }
    return new_chain, link


# ---------------------------------------------------------------- exports

def _window(items: list[dict[str, Any]], as_of: _dt.datetime) -> dict[str, Any]:
    start = as_of - _dt.timedelta(days=WINDOW_DAYS)
    inside = [it for it in items if it["recorded_at_utc"] and start <= parse_utc(it["recorded_at_utc"]) <= as_of]
    reviews = [it for it in inside if it["human_review"]]
    return {
        "window_days": WINDOW_DAYS,
        "window_start_utc": fmt_utc(start),
        "window_end_utc": fmt_utc(as_of),
        "receipts_in_window": len(inside),
        "human_reviews_in_window": len(reviews),
        "first_receipt_in_window_utc": min((it["recorded_at_utc"] for it in inside), default=None),
        "last_receipt_in_window_utc": max((it["recorded_at_utc"] for it in inside), default=None),
    }


def build_grc_bundle(chain: Any, report: dict[str, Any], as_of: _dt.datetime, source_sha256: str) -> dict[str, Any]:
    resources = []
    items = normalize(chain)
    for it in items:
        resources.append({
            "uniqueId": it["receipt_sha256"],
            "displayName": f"Receipt {it['index']}: {it['step_type']}",
            "recordedAt": it["recorded_at_utc"],
            "receiptSha256": it["receipt_sha256"],
            "previousReceiptSha256": it["prev_receipt_sha256"],
            "humanReviewed": bool(it["human_review"]),
            "humanReview": it["human_review"],
            "predeployScanLinked": bool(it.get("predeploy_scan")),
        })
    return {
        "bundle_type": "hi-vibes-grc-evidence-bundle",
        "bundle_version": "1.0",
        "intended_use": "Manual upload as custom JSON evidence to a GRC platform such as Vanta or Drata. Not an official integration, and no affiliation with those vendors is claimed.",
        "frameworks": ["SOC 2", "AI-CAIQ"],
        "evidence_summary": {
            "chain_verification": report["result"],
            "chain_format": report["format"],
            "receipt_count": report["receipt_count"],
            "chain_head_sha256": report["head_hash"],
            "source_file_sha256": source_sha256,
            "operational_window": _window(items, as_of),
        },
        "resources": resources,
        "independent_witness_note": (
            "These receipts are held by the customer, outside the GRC vendor and outside any MCP gateway, "
            "so assistant actions can be checked even when the vendor platform does not log them."
        ),
        "recordkeeping_note": RECORDKEEPING_NOTE,
        "scope": "A documented evidence export, not legal advice or a certification.",
    }


def build_owasp_records(chain: Any, report: dict[str, Any]) -> dict[str, Any]:
    records = []
    for it in normalize(chain):
        records.append({
            "record_id": it["receipt_id"] or it["receipt_sha256"],
            "sequence_index": it["index"],
            "timestamp_utc": it["recorded_at_utc"],
            "agent_identity": {"agent_id": it.get("agent_id"), "named_human_owner": it.get("named_owner")},
            "execution_step": it["step_type"],
            "tool_interaction": it.get("tool_call"),
            "authorization_decision": it.get("policy_decision"),
            "human_oversight": it["human_review"],
            "data_touch": it.get("data_touch"),
            "predeploy_scan": it.get("predeploy_scan"),
            "integrity": {
                "hash_algorithm": "sha256",
                "receipt_sha256": it["receipt_sha256"],
                "prev_receipt_sha256": it["prev_receipt_sha256"],
            },
        })
    return {
        "record_type": "hi-vibes-owasp-agentic-evidence-aligned-export",
        "record_version": "1.0",
        "alignment": "Field groups follow the OWASP Agentic-Evidence evidence model (agent identity, execution context, tool interactions, authorization and policy decisions, human oversight, data flows). Not an OWASP endorsement.",
        "chain_verification": report["result"],
        "chain_head_sha256": report["head_hash"],
        "records": records,
        "recordkeeping_note": RECORDKEEPING_NOTE,
    }


def build_retention_manifest(chain_path: Path, archived: list[Path], report: dict[str, Any], items: list[dict[str, Any]]) -> dict[str, Any]:
    times = sorted(parse_utc(it["recorded_at_utc"]) for it in items if it["recorded_at_utc"])
    first = times[0] if times else None
    last = times[-1] if times else None
    return {
        "manifest_type": "hi-vibes-retention-archive-manifest",
        "manifest_version": "1.0",
        "retention_policy": {
            "minimum_retention_years": RETENTION_YEARS,
            "basis": [
                {"jurisdiction": "California", "rule": "CCPA/CPPA ADMT regulations", "retention_years": RETENTION_YEARS},
                {"jurisdiction": "Colorado", "rule": "Colorado AI Act / ADMT rules", "retention_years": COLORADO_YEARS},
            ],
            "first_record_utc": fmt_utc(first) if first else None,
            "last_record_utc": fmt_utc(last) if last else None,
            "retain_until_utc": fmt_utc(add_years(last, RETENTION_YEARS)) if last else None,
            "colorado_retain_until_utc": fmt_utc(add_years(last, COLORADO_YEARS)) if last else None,
            "note": "Retain-until dates count from the last record in this archive. Check each record's own date if your counsel reads the period as running per record.",
        },
        "chain": {
            "source_file": chain_path.name,
            "format": report["format"],
            "verification": report["result"],
            "receipt_count": report["receipt_count"],
            "head_hash": report["head_hash"],
        },
        "files": [{"name": p.name, "sha256": sha256_file(p), "bytes": p.stat().st_size} for p in archived],
        "custody_note": "The archive is held by the customer. Gateway and vendor log retention windows can be shorter than the statutory period.",
        "recordkeeping_note": RECORDKEEPING_NOTE,
    }


def export_evidence(
    chain_path: str | Path,
    out_dir: str | Path,
    *,
    sarif_path: str | Path | None = None,
    as_of: str | None = None,
    link_time: str | None = None,
) -> dict[str, Any]:
    chain_path = Path(chain_path)
    out = Path(out_dir)
    chain = load_json(chain_path)
    link = None
    if sarif_path is not None:
        chain, link = link_sarif(chain, sarif_path, link_time)
    report = verify_chain(chain)
    if report["result"] != "PASS":
        raise EvidenceError("chain does not verify: " + "; ".join(report["errors"]))
    items = normalize(chain)
    if as_of:
        as_of_dt = parse_utc(as_of)
    else:
        times = [parse_utc(it["recorded_at_utc"]) for it in items if it["recorded_at_utc"]]
        as_of_dt = max(times) if times else _dt.datetime.now(_dt.timezone.utc)

    out.mkdir(parents=True, exist_ok=True)
    archived: list[Path] = []
    chain_copy = out / "receipt-chain.archive.json"
    write_json(chain_copy, chain)
    archived.append(chain_copy)
    if sarif_path is not None:
        sarif_copy = out / "predeploy-scan.sarif.json"
        sarif_copy.write_bytes(Path(sarif_path).read_bytes())
        archived.append(sarif_copy)
        link_file = out / "predeploy-runtime-link.json"
        write_json(link_file, link)
        archived.append(link_file)

    grc = out / "vanta-drata-evidence-bundle.json"
    write_json(grc, build_grc_bundle(chain, report, as_of_dt, sha256_file(chain_copy)))
    owasp = out / "owasp-agentic-evidence.json"
    write_json(owasp, build_owasp_records(chain, report))
    archived.extend([grc, owasp])
    manifest = out / "retention-archive-manifest.json"
    write_json(manifest, build_retention_manifest(chain_copy, archived, report, items))
    return {
        "result": "OK",
        "chain_verification": report["result"],
        "receipt_count": report["receipt_count"],
        "head_hash": report["head_hash"],
        "sarif_linked": link is not None,
        "files": sorted(p.name for p in out.iterdir() if p.is_file()),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="evidence_exporter", description="Export SHA-256 receipt chains as GRC, OWASP-aligned, and retention evidence.")
    sub = parser.add_subparsers(dest="command", required=True)
    ex = sub.add_parser("export", help="verify a chain and write the evidence bundle, OWASP-aligned records, and retention manifest")
    ex.add_argument("--chain", required=True)
    ex.add_argument("--out-dir", required=True)
    ex.add_argument("--sarif", help="pre-deploy SARIF scan to link into the runtime chain")
    ex.add_argument("--as-of", help="end of the 90-day operational window, UTC (default: last receipt time)")
    ex.add_argument("--link-time", help="recorded time for the appended SARIF-link receipt, UTC")
    vf = sub.add_parser("verify", help="verify a receipt chain")
    vf.add_argument("--chain", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "verify":
            report = verify_chain(load_json(args.chain))
            print(json.dumps(report, indent=2))
            return 0 if report["result"] == "PASS" else 1
        result = export_evidence(args.chain, args.out_dir, sarif_path=args.sarif, as_of=args.as_of, link_time=args.link_time)
        print(json.dumps(result, indent=2))
        return 0
    except EvidenceError as exc:
        print(json.dumps({"result": "ERROR", "error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
