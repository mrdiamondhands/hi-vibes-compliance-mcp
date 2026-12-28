"""Hybrid Ed25519 + ML-DSA-65 verifier with parity to pqc-receipt-signer v0.6.0.

Verifies, offline and read-only:
- v1.1 detached ML-DSA-65 sidecars (receipts, receipt chains, override logs, tool manifests)
- 1.2 hybrid Ed25519 + ML-DSA-65 sidecars (CBOM attestations, human-approval decisions)
- two-tier hot-path chains: 32-byte SHA-256 digest chaining across sub-agent hops
- sealed two-tier chains: hybrid Ed25519 + ML-DSA-65 seal over the chain head, with the
  optional anti-rubber-stamp human review proof (payload_hash, reviewer_dwell_ms,
  override_authority)
- SCITT Agentic Commerce Receipt exports (deterministic JSON)
- cold-path SLH-DSA archive envelopes: structure and sealed-receipt binding. The SLH-DSA
  signature itself is checked by pqc-receipt-signer or verifier.html; this module reports
  it as not checked rather than guessing.

ML-DSA-65 verification uses dilithium-py (MIT), vendored under _vendor/.
Ed25519 verification uses the 'cryptography' package when installed, otherwise a small
pure-Python RFC 8032 verifier.

SHA-256 hash-chained tamper-evident receipts (not a SEC Rule 17a-4 compliant
recordkeeping archive). Not legal advice, not a certification.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

_VENDOR = Path(__file__).resolve().parent / "_vendor"
if str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))
try:
    from dilithium_py.ml_dsa import ML_DSA_65
except Exception:  # pragma: no cover
    ML_DSA_65 = None

VERIFIER_VERSION = "0.6.0"
SCOPE_NOTICE_TT = "SHA-256 hash-chained tamper-evident receipts (not a SEC Rule 17a-4 compliant recordkeeping archive)"
SCOPE_NOTICE_V11 = (
    "SHA-256 hash-chained tamper-evident receipts with optional detached "
    "post-quantum signature sidecar; not a SEC Rule 17a-4 compliant "
    "recordkeeping archive, not a certification."
)
GENESIS = "0" * 64
ML_DSA_PK_LEN = 1952
ML_DSA_SIG_LEN = 3309
SPKI_PREFIX = bytes.fromhex("308207b2300b0609608648016503040312038207a100")
SLH_SIG_BYTES = {
    "SLH-DSA-SHAKE-128f": 17088, "SLH-DSA-SHAKE-128s": 7856,
    "SLH-DSA-SHAKE-192f": 35664, "SLH-DSA-SHAKE-192s": 16224,
    "SLH-DSA-SHAKE-256f": 49856, "SLH-DSA-SHAKE-256s": 29792,
    "SLH-DSA-SHA2-128f": 17088, "SLH-DSA-SHA2-128s": 7856,
    "SLH-DSA-SHA2-192f": 35664, "SLH-DSA-SHA2-192s": 16224,
    "SLH-DSA-SHA2-256f": 49856, "SLH-DSA-SHA2-256s": 29792,
}
SLH_PK_BYTES = {k: (32 if "128" in k else 48 if "192" in k else 64) for k in SLH_SIG_BYTES}

RE_SHA256 = re.compile(r"^[0-9a-f]{64}$")
RE_TIME = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")
RE_B64 = re.compile(r"^[A-Za-z0-9+/]*={0,2}$")


class VerifyError(ValueError):
    pass


def _is_obj(v: Any) -> bool:
    return isinstance(v, dict)


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _check_value(v: Any, p: str) -> None:
    if v is None or isinstance(v, (str, bool)):
        return
    if isinstance(v, int):
        if abs(v) > 2**53 - 1:
            raise VerifyError(p + ": integer is outside the safe range for cross-language hashing")
        return
    if isinstance(v, float):
        raise VerifyError(p + ": non-integer numbers are not allowed in canonical JSON")
    if isinstance(v, list):
        for i, item in enumerate(v):
            _check_value(item, f"{p}[{i}]")
        return
    if isinstance(v, dict):
        for k, item in v.items():
            if not isinstance(k, str):
                raise VerifyError(p + ": object keys must be strings")
            _check_value(item, f"{p}.{k}")
        return
    raise VerifyError(p + ": unsupported JSON value type")


def canonical_json(value: Any) -> str:
    """Canonical JSON matching pqc-receipt-signer: sorted keys, compact, UTF-8."""
    _check_value(value, "$")
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def canonical_bytes(value: Any) -> bytes:
    return canonical_json(value).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_json(value: Any) -> str:
    return sha256_hex(canonical_bytes(value))


def _no_dupes(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise VerifyError(f"duplicate object key {json.dumps(k)}")
        out[k] = v
    return out


def parse_json_strict(text: str) -> Any:
    return json.loads(text, object_pairs_hook=_no_dupes)


def load_json(path: str | Path) -> Any:
    return parse_json_strict(Path(path).read_text(encoding="utf-8"))


def valid_time(value: Any) -> bool:
    if not isinstance(value, str) or not RE_TIME.match(value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return False
    return True


def _b64(text: Any) -> bytes | None:
    if not isinstance(text, str):
        return None
    clean = "".join(text.split())
    if not RE_B64.match(clean) or len(clean) % 4 != 0:
        return None
    try:
        return base64.b64decode(clean, validate=True)
    except Exception:
        return None


def _pem_or_b64(text: str) -> bytes:
    t = text.strip()
    if t.startswith("-----BEGIN"):
        m = re.match(r"^-----BEGIN ([A-Z0-9 \-]+)-----([A-Za-z0-9+/=\s]+)-----END \1-----$", t)
        if not m:
            raise VerifyError("malformed PEM block")
        data = _b64(m.group(2))
    else:
        data = _b64(t)
    if data is None:
        raise VerifyError("key is not valid base64 or PEM")
    return data


def decode_ml_dsa_public(value: str | bytes) -> bytes:
    if isinstance(value, bytes):
        data = value
    else:
        data = _pem_or_b64(value)
    if len(data) == ML_DSA_PK_LEN:
        return data
    if len(data) == len(SPKI_PREFIX) + ML_DSA_PK_LEN and data.startswith(SPKI_PREFIX):
        return data[len(SPKI_PREFIX):]
    raise VerifyError("public key must be a 1952-byte ML-DSA-65 key or its SPKI encoding")


def decode_ed25519_public(value: str | bytes) -> bytes:
    if isinstance(value, bytes) and len(value) == 32:
        return value
    if isinstance(value, bytes):
        data = value
    else:
        data = _pem_or_b64(value)
    if len(data) == 32:
        return data
    if len(data) == 44 and data[:12] == bytes.fromhex("302a300506032b6570032100"):
        return data[12:]
    raise VerifyError("Ed25519 public key must be 32 raw bytes or SPKI PEM")


def key_id(raw: bytes) -> str:
    return sha256_hex(raw)[:32]


def ml_dsa_verify(sig: bytes, msg: bytes, pk: bytes) -> bool:
    if ML_DSA_65 is None:
        raise VerifyError("dilithium-py is not available; restore _vendor/dilithium_py")
    try:
        return bool(ML_DSA_65.verify(pk, msg, sig))
    except Exception:
        return False


# ------------------------------------------------------------------ Ed25519

def _ed25519_verify_pure(sig: bytes, msg: bytes, pk: bytes) -> bool:
    if len(sig) != 64 or len(pk) != 32:
        return False
    q = 2**255 - 19
    L = 2**252 + 27742317777372353535851937790883648493
    d = (-121665 * pow(121666, q - 2, q)) % q

    def recover_x(y: int, sign: int) -> int | None:
        if y >= q:
            return None
        xx = (y * y - 1) * pow(d * y * y + 1, q - 2, q) % q
        if xx == 0:
            return None if sign else 0
        x = pow(xx, (q + 3) // 8, q)
        if (x * x - xx) % q != 0:
            x = x * pow(2, (q - 1) // 4, q) % q
        if (x * x - xx) % q != 0:
            return None
        if (x & 1) != sign:
            x = q - x
        return x

    def decode(b: bytes):
        y = int.from_bytes(b, "little")
        sign = y >> 255
        y &= (1 << 255) - 1
        x = recover_x(y, sign)
        if x is None:
            return None
        return (x, y)

    def add(p, r):
        x1, y1 = p
        x2, y2 = r
        k = d * x1 * x2 * y1 * y2
        x3 = (x1 * y2 + x2 * y1) * pow(1 + k, q - 2, q) % q
        y3 = (y1 * y2 + x1 * x2) * pow(1 - k, q - 2, q) % q
        return (x3, y3)

    def mul(p, e: int):
        r = (0, 1)
        while e > 0:
            if e & 1:
                r = add(r, p)
            p = add(p, p)
            e >>= 1
        return r

    def encode(p) -> bytes:
        x, y = p
        return (y | ((x & 1) << 255)).to_bytes(32, "little")

    by = 4 * pow(5, q - 2, q) % q
    bx = recover_x(by, 0)
    base = (bx, by)
    A = decode(pk)
    if A is None:
        return False
    R_bytes = sig[:32]
    R = decode(R_bytes)
    if R is None:
        return False
    s = int.from_bytes(sig[32:], "little")
    if s >= L:
        return False
    h = int.from_bytes(hashlib.sha512(R_bytes + pk + msg).digest(), "little") % L
    lhs = mul(base, s)
    rhs = add(R, mul(A, h))
    # Cofactorless check, matching common strict verifiers on the equation [s]B = R + [h]A.
    return encode(lhs) == encode(rhs) or mul(lhs, 8) == mul(rhs, 8) and encode(lhs) == encode(rhs)


def ed25519_verify(sig: bytes, msg: bytes, pk: bytes) -> bool:
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.exceptions import InvalidSignature
    except Exception:
        return _ed25519_verify_pure(sig, msg, pk)
    try:
        Ed25519PublicKey.from_public_bytes(pk).verify(sig, msg)
        return True
    except (InvalidSignature, ValueError):
        return False


# ------------------------------------------------------------------ v1.1 ML-DSA sidecar

def detect_target_kind(target: Any) -> str | None:
    if not _is_obj(target):
        return None
    if isinstance(target.get("receipts"), list):
        return "receipt-chain"
    if isinstance(target.get("records"), list):
        return "override-log"
    if "receipt_hash" in target:
        return "receipt"
    if isinstance(target.get("tools"), list):
        return "tool-manifest"
    return None


def verify_v11_sidecar(target: Any, sidecar: Any, trusted_ml_dsa_public: str | bytes | None = None) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    report: dict[str, Any] = {"result": "FAIL", "kind": "ml-dsa-65-sidecar-v1.1", "cryptographic_verification": False,
                              "key_trust": "not-checked", "errors": errors, "warnings": warnings}
    if not _is_obj(sidecar):
        errors.append("sidecar must be a JSON object")
        return report
    for k in ("schema_version", "target_kind", "target_receipt_sha256", "signature_algorithm", "public_key_id",
              "public_key_pem_or_b64", "signed_at_utc", "signature_b64"):
        if k not in sidecar:
            errors.append("sidecar missing " + k)
    if errors:
        return report
    if sidecar["schema_version"] != "1.1-sidecar":
        errors.append("schema_version must be 1.1-sidecar")
    if not valid_time(sidecar["signed_at_utc"]):
        errors.append("signed_at_utc is invalid")
    detected = detect_target_kind(target)
    if detected is None:
        errors.append("cannot detect the target kind")
    elif detected != sidecar["target_kind"]:
        errors.append(f"target_kind is {sidecar['target_kind']}, but the target looks like {detected}")
    data = canonical_bytes(target)
    if sha256_hex(data) != sidecar["target_receipt_sha256"]:
        errors.append("target_receipt_sha256 does not match the canonical JSON of the target")
    if "target_receipt_sha384" in sidecar and hashlib.sha384(data).hexdigest() != sidecar["target_receipt_sha384"]:
        errors.append("target_receipt_sha384 does not match the canonical JSON of the target")
    if "target_head_hash" in sidecar and target.get("head_hash") != sidecar["target_head_hash"]:
        errors.append("target_head_hash does not match the target head_hash")
    if "target_record_count" in sidecar:
        count = None
        if detected == "receipt-chain" and _is_int(target.get("receipt_count")):
            count = target["receipt_count"]
        elif detected == "override-log" and _is_int(target.get("record_count")):
            count = target["record_count"]
        elif detected == "receipt":
            count = 1
        if count != sidecar["target_record_count"]:
            errors.append("target_record_count does not match the target")
    if "tenant_id" in sidecar and isinstance(target.get("tenant_id"), str) and target["tenant_id"] != sidecar["tenant_id"]:
        errors.append("tenant_id does not match the target tenant")
    if sidecar["signature_algorithm"] != "ML-DSA-65":
        errors.append("this verifier checks ML-DSA-65 sidecars only")
        return report
    try:
        embedded = decode_ml_dsa_public(sidecar["public_key_pem_or_b64"])
    except VerifyError as exc:
        errors.append("public_key_pem_or_b64: " + str(exc))
        return report
    key = embedded
    if trusted_ml_dsa_public is not None:
        trusted = decode_ml_dsa_public(trusted_ml_dsa_public)
        same = trusted == embedded
        id_ok = sidecar["public_key_id"] == key_id(trusted)
        if not same:
            errors.append("the public key in the sidecar differs from the trusted public key")
        if not id_ok:
            errors.append("public_key_id does not match the trusted public key")
        key = trusted
        report["key_trust"] = "trusted-key-matched" if same and id_ok else "trusted-key-mismatch"
    else:
        report["key_trust"] = "embedded-key-only"
        warnings.append("no trusted public key supplied: the key inside the sidecar is a hint only")
    sig = _b64(sidecar["signature_b64"])
    ok = sig is not None and len(sig) == ML_DSA_SIG_LEN and ml_dsa_verify(sig, _v11_statement(sidecar), key)
    report["cryptographic_verification"] = ok
    if not ok:
        errors.append("ML-DSA-65 signature verification failed")
    report["result"] = "PASS" if not errors else "FAIL"
    return report


def _v11_statement(sc: dict[str, Any]) -> bytes:
    stmt = {k: sc[k] for k in ("schema_version", "target_kind", "target_receipt_sha256", "signature_algorithm",
                               "public_key_id", "signed_at_utc")}
    if "target_receipt_sha384" in sc:
        stmt["target_receipt_sha384"] = sc["target_receipt_sha384"]
    return canonical_bytes(stmt)


# ------------------------------------------------------------------ hybrid 1.2 sidecar

def _hybrid_statement(sc: dict[str, Any], entry: dict[str, Any]) -> bytes:
    return canonical_bytes({
        "schema_version": sc.get("schema_version"),
        "target_kind": sc.get("target_kind"),
        "target_schema_version": sc.get("target_schema_version"),
        "target_receipt_sha256": sc.get("target_receipt_sha256"),
        "signature_algorithm": entry.get("signature_algorithm"),
        "public_key_id": entry.get("public_key_id"),
        "signed_at_utc": sc.get("signed_at_utc"),
    })


def _collect_hybrid(signatures: Any, errors: list[str]) -> dict[str, dict[str, Any]]:
    by_alg: dict[str, dict[str, Any]] = {}
    if not isinstance(signatures, list):
        errors.append("signatures must be an array")
        return by_alg
    for entry in signatures:
        if not _is_obj(entry):
            errors.append("signature entry must be an object")
            continue
        for k in entry:
            if k not in ("signature_algorithm", "public_key_id", "signature_b64"):
                errors.append("signature entry has unknown field " + k)
        alg = entry.get("signature_algorithm")
        if alg not in ("Ed25519", "ML-DSA-65"):
            errors.append("signature algorithm is not allowed")
            continue
        if alg in by_alg:
            errors.append("duplicate " + alg + " signature")
            continue
        by_alg[alg] = entry
    for alg in ("Ed25519", "ML-DSA-65"):
        if alg not in by_alg:
            errors.append("missing the " + alg + " signature")
    return by_alg


def _check_hybrid_pair(statement_for, by_alg, trusted_ed, trusted_ml, errors, algorithms) -> None:
    if trusted_ed is None:
        errors.append("a trusted Ed25519 public key is required")
    if trusted_ml is None:
        errors.append("a trusted ML-DSA-65 public key is required")
    if "Ed25519" in by_alg and trusted_ed is not None:
        e = by_alg["Ed25519"]
        ed_pk = decode_ed25519_public(trusted_ed)
        if e.get("public_key_id") != key_id(ed_pk):
            errors.append("Ed25519 public_key_id does not match the trusted Ed25519 public key")
        sig = _b64(e.get("signature_b64"))
        ok = sig is not None and len(sig) == 64 and ed25519_verify(sig, statement_for(e), ed_pk)
        algorithms["Ed25519"] = ok
        if not ok:
            errors.append("Ed25519 signature did not verify")
    if "ML-DSA-65" in by_alg and trusted_ml is not None:
        e = by_alg["ML-DSA-65"]
        ml_pk = decode_ml_dsa_public(trusted_ml)
        if e.get("public_key_id") != key_id(ml_pk):
            errors.append("ML-DSA-65 public_key_id does not match the trusted ML-DSA-65 public key")
        sig = _b64(e.get("signature_b64"))
        ok = sig is not None and len(sig) == ML_DSA_SIG_LEN and ml_dsa_verify(sig, statement_for(e), ml_pk)
        algorithms["ML-DSA-65"] = ok
        if not ok:
            errors.append("ML-DSA-65 signature did not verify")


def verify_hybrid_sidecar(target: Any, sidecar: Any, trusted_ed25519_public: Any, trusted_ml_dsa_public: Any) -> dict[str, Any]:
    errors: list[str] = []
    algorithms = {"Ed25519": False, "ML-DSA-65": False}
    report = {"result": "FAIL", "kind": "hybrid-sidecar-1.2", "verification_policy": "both_required",
              "algorithms": algorithms, "errors": errors}
    if not _is_obj(sidecar):
        errors.append("sidecar must be a JSON object")
        return report
    allowed = ["schema_version", "target_kind", "target_schema_version", "target_receipt_sha256", "signed_at_utc",
               "verification_policy", "signatures", "scope_notice"]
    for k in sidecar:
        if k not in allowed:
            errors.append("hybrid sidecar has unknown field " + k)
    for k in ("schema_version", "target_kind", "target_schema_version", "target_receipt_sha256", "signed_at_utc", "signatures"):
        if k not in sidecar:
            errors.append("hybrid sidecar missing " + k)
    if errors:
        return report
    if sidecar["schema_version"] != "1.2-hybrid-sidecar":
        errors.append("schema_version must be 1.2-hybrid-sidecar")
    if sidecar["target_kind"] not in ("cbom-attestation", "human-approval"):
        errors.append("target_kind must be cbom-attestation or human-approval")
    if not isinstance(sidecar["target_receipt_sha256"], str) or not RE_SHA256.match(sidecar["target_receipt_sha256"]):
        errors.append("target_receipt_sha256 is invalid")
    if not valid_time(sidecar["signed_at_utc"]):
        errors.append("signed_at_utc is invalid")
    if "verification_policy" in sidecar and sidecar["verification_policy"] != "both_required":
        errors.append("this verifier requires verification_policy both_required")
    if "scope_notice" in sidecar and sidecar["scope_notice"] != SCOPE_NOTICE_V11:
        errors.append("scope_notice does not match the required text")
    if sha256_json(target) != sidecar["target_receipt_sha256"]:
        errors.append("target_receipt_sha256 does not match the canonical JSON of the target")
    by_alg = _collect_hybrid(sidecar["signatures"], errors)
    _check_hybrid_pair(lambda e: _hybrid_statement(sidecar, e), by_alg, trusted_ed25519_public, trusted_ml_dsa_public, errors, algorithms)
    report["result"] = "PASS" if not errors and all(algorithms.values()) else "FAIL"
    return report


# ------------------------------------------------------------------ two-tier hot path

def _hop_body(h: dict[str, Any]) -> dict[str, Any]:
    body = {k: h.get(k) for k in ("hop_index", "agent_id", "parent_digest", "payload_sha256")}
    if "parent_agent_id" in h:
        body["parent_agent_id"] = h["parent_agent_id"]
    return body


def verify_hot_path_chain(chain: Any) -> dict[str, Any]:
    errors: list[str] = []
    report: dict[str, Any] = {"result": "FAIL", "kind": "two-tier-hot-chain", "hop_count": 0, "head_digest": None, "errors": errors}
    if not _is_obj(chain):
        errors.append("chain must be a JSON object")
        return report
    allowed = ["schema_version", "profile", "alignment_note", "digest_algorithm", "digest_bytes", "hop_count", "hops",
               "head_digest", "scope_notice", "chain_id"]
    for k in chain:
        if k not in allowed:
            errors.append("chain has unknown field " + k)
    if chain.get("schema_version") != "two-tier-hot-chain-1":
        errors.append("schema_version must be two-tier-hot-chain-1")
    if chain.get("digest_algorithm") != "SHA-256":
        errors.append("digest_algorithm must be SHA-256")
    if chain.get("digest_bytes") != 32:
        errors.append("digest_bytes must be 32")
    if "scope_notice" in chain and chain["scope_notice"] != SCOPE_NOTICE_TT:
        errors.append("scope_notice does not match the required text")
    hops = chain.get("hops")
    if not isinstance(hops, list) or not hops:
        errors.append("hops must be a non-empty array")
        return report
    report["hop_count"] = len(hops)
    if chain.get("hop_count") != len(hops):
        errors.append("hop_count does not match the number of hops")
    parent: str | None = GENESIS
    for i, hop in enumerate(hops):
        if not _is_obj(hop):
            errors.append(f"hop {i} is not an object")
            parent = None
            continue
        for k in hop:
            if k not in ("hop_index", "agent_id", "parent_agent_id", "parent_digest", "payload_sha256", "hop_digest"):
                errors.append(f"hop {i} has unknown field " + k)
        for k in ("signature", "signature_b64", "signatures", "public_key"):
            if k in hop:
                errors.append(f"hop {i} carries {k}; hot-path hops carry digests only")
        if hop.get("hop_index") != i or isinstance(hop.get("hop_index"), bool):
            errors.append(f"hop {i} hop_index is out of order")
        if not isinstance(hop.get("agent_id"), str) or not hop.get("agent_id"):
            errors.append(f"hop {i} agent_id is missing")
        if not isinstance(hop.get("payload_sha256"), str) or not RE_SHA256.match(hop["payload_sha256"]):
            errors.append(f"hop {i} payload_sha256 is invalid")
        if parent is not None and hop.get("parent_digest") != parent:
            errors.append(f"hop {i} parent_digest does not link to the previous hop")
        if i > 0 and not isinstance(hop.get("parent_agent_id"), str):
            errors.append(f"hop {i} parent_agent_id is required after hop 0")
        if hop.get("hop_digest") != sha256_json(_hop_body(hop)):
            errors.append(f"hop {i} hop_digest does not match the recomputed SHA-256")
        parent = hop.get("hop_digest") if isinstance(hop.get("hop_digest"), str) else None
    last = hops[-1]
    report["head_digest"] = last.get("hop_digest") if _is_obj(last) else None
    if chain.get("head_digest") != report["head_digest"]:
        errors.append("head_digest does not match the last hop_digest")
    report["result"] = "PASS" if not errors else "FAIL"
    return report


HITL_FIELDS = ("payload_hash", "reviewer_dwell_ms", "override_authority")


def check_hitl_proof(hitl: Any, chain: Any) -> list[str]:
    errors: list[str] = []
    if not _is_obj(hitl):
        return ["hitl_proof must be an object"]
    for k in hitl:
        if k not in (*HITL_FIELDS, "reviewer_id", "decision", "reviewed_hop_index"):
            errors.append("hitl_proof has unknown field " + k)
    for k in HITL_FIELDS:
        if k not in hitl:
            errors.append(f"hitl_proof.{k} is required")
    ph = hitl.get("payload_hash")
    if not isinstance(ph, str) or not RE_SHA256.match(ph):
        errors.append("hitl_proof.payload_hash must be a 64-character lowercase SHA-256 hex digest")
    elif _is_obj(chain) and isinstance(chain.get("hops"), list) and chain["hops"]:
        hops = chain["hops"]
        idx = hitl.get("reviewed_hop_index", len(hops) - 1)
        if not _is_int(idx) or idx < 0 or idx >= len(hops):
            errors.append("hitl_proof.reviewed_hop_index is out of range")
        elif _is_obj(hops[idx]) and hops[idx].get("payload_sha256") != ph:
            errors.append("hitl_proof.payload_hash does not match the reviewed hop payload_sha256 (the reviewer did not see this payload)")
    dwell = hitl.get("reviewer_dwell_ms")
    if not _is_int(dwell) or dwell < 0:
        errors.append("hitl_proof.reviewer_dwell_ms must be a non-negative integer")
    oa = hitl.get("override_authority")
    if not isinstance(oa, str) or not oa.strip():
        errors.append("hitl_proof.override_authority must name who held override authority")
    if "decision" in hitl and hitl["decision"] not in ("approved", "rejected", "overridden", "escalated"):
        errors.append("hitl_proof.decision must be approved, rejected, overridden, or escalated")
    return errors


def _seal_statement(s: dict[str, Any], e: dict[str, Any]) -> bytes:
    return canonical_bytes({
        "schema_version": s.get("schema_version"),
        "hot_chain_sha256": s.get("hot_chain_sha256"),
        "head_digest": s.get("head_digest"),
        "hop_count": s.get("hop_count"),
        "hitl_proof_sha256": s.get("hitl_proof_sha256"),
        "signature_algorithm": e.get("signature_algorithm"),
        "public_key_id": e.get("public_key_id"),
        "signed_at_utc": s.get("signed_at_utc"),
    })


def verify_sealed_chain(sealed: Any, trusted_ed25519_public: Any, trusted_ml_dsa_public: Any) -> dict[str, Any]:
    errors: list[str] = []
    algorithms = {"Ed25519": False, "ML-DSA-65": False}
    report: dict[str, Any] = {"result": "FAIL", "kind": "two-tier-sealed", "verification_policy": "both_required",
                              "hot_chain": "not-checked", "hitl_proof": "absent", "algorithms": algorithms, "errors": errors}
    if not _is_obj(sealed):
        errors.append("sealed receipt must be a JSON object")
        return report
    allowed = ["schema_version", "profile", "hot_chain", "hot_chain_sha256", "head_digest", "hop_count", "hitl_proof",
               "hitl_proof_sha256", "signed_at_utc", "verification_policy", "signatures", "scope_notice"]
    for k in sealed:
        if k not in allowed:
            errors.append("sealed receipt has unknown field " + k)
    for k in allowed:
        if k not in ("profile", "scope_notice") and k not in sealed:
            errors.append("sealed receipt missing " + k)
    if errors:
        return report
    if sealed["schema_version"] != "two-tier-sealed-1":
        errors.append("schema_version must be two-tier-sealed-1")
    if sealed["verification_policy"] != "both_required":
        errors.append("verification_policy must be both_required")
    if not valid_time(sealed["signed_at_utc"]):
        errors.append("signed_at_utc is invalid")
    if "scope_notice" in sealed and sealed["scope_notice"] != SCOPE_NOTICE_TT:
        errors.append("scope_notice does not match the required text")
    chain = sealed["hot_chain"]
    cr = verify_hot_path_chain(chain)
    report["hot_chain"] = cr["result"]
    errors.extend("hot_chain: " + e for e in cr["errors"])
    if _is_obj(chain):
        if sha256_json(chain) != sealed["hot_chain_sha256"]:
            errors.append("hot_chain_sha256 does not match the canonical JSON of hot_chain")
        if chain.get("head_digest") != sealed["head_digest"]:
            errors.append("head_digest does not match hot_chain.head_digest")
        if chain.get("hop_count") != sealed["hop_count"]:
            errors.append("hop_count does not match hot_chain.hop_count")
    if sealed["hitl_proof"] is None:
        if sealed["hitl_proof_sha256"] is not None:
            errors.append("hitl_proof_sha256 must be null when hitl_proof is null")
    else:
        problems = check_hitl_proof(sealed["hitl_proof"], chain)
        report["hitl_proof"] = "FAIL" if problems else "PASS"
        errors.extend(problems)
        if sha256_json(sealed["hitl_proof"]) != sealed["hitl_proof_sha256"]:
            errors.append("hitl_proof_sha256 does not match hitl_proof")
    by_alg = _collect_hybrid(sealed["signatures"], errors)
    _check_hybrid_pair(lambda e: _seal_statement(sealed, e), by_alg, trusted_ed25519_public, trusted_ml_dsa_public, errors, algorithms)
    report["head_digest"] = sealed["head_digest"]
    report["result"] = "PASS" if not errors and all(algorithms.values()) else "FAIL"
    return report


# ------------------------------------------------------------------ SCITT export and cold archive

def verify_scitt_export(statement: Any, sealed: Any = None) -> dict[str, Any]:
    errors: list[str] = []
    report: dict[str, Any] = {"result": "FAIL", "kind": "scitt-agentic-commerce-receipt",
                              "sealed_binding": "not-supplied" if sealed is None else "not-checked", "errors": errors}
    if not _is_obj(statement):
        errors.append("statement must be a JSON object")
        return report
    allowed = ["schema_version", "profile", "statement_format", "cose_mapping", "issuer", "subject", "sealed_receipt_sha256",
               "hot_path_head_digest", "hop_count", "hitl_proof_sha256", "mandate_ref", "x402_payment_ref", "ledger",
               "proprietary_blockchain", "scope_notice", "payload_sha256"]
    for k in statement:
        if k not in allowed:
            errors.append("statement has unknown field " + k)
    for k in allowed:
        if k not in statement:
            errors.append("statement missing " + k)
    if errors:
        return report
    if statement["schema_version"] != "scitt-agentic-commerce-receipt-1":
        errors.append("schema_version must be scitt-agentic-commerce-receipt-1")
    if statement["ledger"] != "none" or statement["proprietary_blockchain"] is not False:
        errors.append("statement must not depend on a ledger or proprietary blockchain")
    body = {k: v for k, v in statement.items() if k != "payload_sha256"}
    if sha256_json(body) != statement["payload_sha256"]:
        errors.append("payload_sha256 does not match the canonical JSON of the statement")
    if statement["subject"] != "agentic-commerce-receipt:" + str(statement["hot_path_head_digest"]):
        errors.append("subject does not match hot_path_head_digest")
    if sealed is not None:
        bound = _is_obj(sealed) and sha256_json(sealed) == statement["sealed_receipt_sha256"] and sealed.get("head_digest") == statement["hot_path_head_digest"]
        report["sealed_binding"] = "matched" if bound else "mismatch"
        if not bound:
            errors.append("the statement does not bind the supplied sealed receipt")
    report["result"] = "PASS" if not errors else "FAIL"
    return report


def check_cold_archive_envelope(env: Any, sealed: Any = None, trusted_slh_dsa_public_b64: str | None = None) -> dict[str, Any]:
    """Structure, parameter-set, key, and binding checks for a cold-path envelope.

    The SLH-DSA signature is not verified here (no SLH-DSA implementation ships with this
    package). Use pqc-receipt-signer v0.6.0 or verifier.html for the signature check.
    """
    errors: list[str] = []
    report: dict[str, Any] = {"result": "FAIL", "kind": "two-tier-cold-archive", "slh_dsa_signature": "not-checked",
                              "sealed_binding": "not-supplied" if sealed is None else "not-checked", "errors": errors,
                              "note": "SLH-DSA signature not checked by this module; verify it with pqc-receipt-signer v0.6.0 or verifier.html."}
    if not _is_obj(env):
        errors.append("archive envelope must be a JSON object")
        return report
    allowed = ["schema_version", "tier", "profile", "standard", "archival_signature_algorithm", "parameter_set",
               "sealed_receipt_sha256", "hot_path_head_digest", "hop_count", "hot_path_signed_at_utc", "archived_at_utc",
               "retention_horizon", "public_key_id", "public_key_b64", "ledger", "scope_notice", "signature_b64"]
    for k in env:
        if k not in allowed:
            errors.append("archive envelope has unknown field " + k)
    for k in allowed:
        if k not in env:
            errors.append("archive envelope missing " + k)
    if errors:
        return report
    if env["schema_version"] != "two-tier-cold-archive-1":
        errors.append("schema_version must be two-tier-cold-archive-1")
    if env["tier"] != "cold-path-archival":
        errors.append("tier must be cold-path-archival")
    if env["standard"] != "NIST FIPS 205":
        errors.append("standard must be NIST FIPS 205")
    if env["ledger"] != "none":
        errors.append("ledger must be none")
    if env["scope_notice"] != SCOPE_NOTICE_TT:
        errors.append("scope_notice does not match the required text")
    alg = env["archival_signature_algorithm"]
    if alg not in SLH_SIG_BYTES:
        errors.append("archival_signature_algorithm is not a FIPS 205 SLH-DSA parameter set")
        return report
    ps = env["parameter_set"]
    if not _is_obj(ps) or ps.get("name") != alg or ps.get("signature_bytes") != SLH_SIG_BYTES[alg]:
        errors.append("parameter_set does not match " + alg)
    if not valid_time(env["archived_at_utc"]):
        errors.append("archived_at_utc is invalid")
    pk = _b64(env["public_key_b64"])
    if pk is None or len(pk) != SLH_PK_BYTES[alg]:
        errors.append("public_key_b64 is not the right size for " + alg)
    elif env["public_key_id"] != key_id(pk):
        errors.append("public_key_id does not match the SLH-DSA public key")
    if trusted_slh_dsa_public_b64 is not None:
        tpk = _b64(trusted_slh_dsa_public_b64)
        report["key_trust"] = "trusted-key-matched" if tpk is not None and tpk == pk else "trusted-key-mismatch"
        if report["key_trust"] != "trusted-key-matched":
            errors.append("the public key in the envelope differs from the trusted SLH-DSA public key")
    sig = _b64(env["signature_b64"])
    if sig is None or len(sig) != SLH_SIG_BYTES[alg]:
        errors.append("signature_b64 must be the right size for " + alg)
    if sealed is not None:
        bound = _is_obj(sealed) and sha256_json(sealed) == env["sealed_receipt_sha256"] and sealed.get("head_digest") == env["hot_path_head_digest"]
        report["sealed_binding"] = "matched" if bound else "mismatch"
        if not bound:
            errors.append("the envelope does not bind the supplied sealed receipt")
    report["result"] = "PASS" if not errors else "FAIL"
    report["result_scope"] = "structure-and-binding-only"
    return report
