"""v0.6.0 machine-buyer tools and auditor control mapping for Hi Vibes LLC.

All functions are local, deterministic, and read-only. They make no network calls,
send nothing, and store nothing. Scope intake keeps no PHI or PII.

Not legal advice. Prices are flat fees in USD billed by Hi Vibes LLC.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from .receipt_verify import canonical_bytes

DISCLAIMER = "Not legal advice. This is a scope pre-check based on the inputs given. Applicability depends on facts that counsel should confirm."
RECEIPT_NOTICE = "SHA-256 hash-chained tamper-evident receipts (not a SEC Rule 17a-4 compliant recordkeeping archive)"
CONTACT = "hivibes@agenttavern.si"

CARD_LINKS = {
    195: "https://buy.stripe.com/8x28wOccdbn9cVWca73kt3l",
    495: {
        "mcp": "https://buy.stripe.com/3cI9ASgst2QD3lm8XV3kt3m",
        "pqc": "https://buy.stripe.com/00w5kCa4576Tf440rp3kt3o",
    },
    695: "https://buy.stripe.com/aFabJ00tv9f1cVW1vt3ks1I",
    1495: {
        "mcp": "https://buy.stripe.com/8x2aEWgst1Mz5tu8XV3kt3n",
        "pqc": "https://buy.stripe.com/dRm6oG1xz8aXcVW7TR3kt3p",
    },
}
MERCURY_INVOICE = {
    "route": "written_mercury_invoice_or_po",
    "tiers_usd": {"one_time_packs": [3000, 7500], "monthly_retainers": [1950, 2950, 4500]},
    "how": "Ask for a written Mercury ACH or wire invoice or purchase order at " + CONTACT + ". Card checkout is limited to the $495, $695, and $1,495 entry tiers.",
}

LAWS: dict[str, dict[str, Any]] = {
    "co_sb_26_189": {
        "law": "Colorado SB 26-189",
        "jurisdiction": "Colorado",
        "topic": "Automated decision-making technology and consequential decisions, with duties for developers and deployers.",
        "applies_from": "2027-01-01",
        "use_cases": ["hiring", "employment", "lending", "credit", "insurance", "housing", "education", "healthcare", "legal", "essential_services", "automated_decisions"],
    },
    "ca_ccpa_admt": {
        "law": "California CCPA regulations on automated decision-making technology (ADMT)",
        "jurisdiction": "California",
        "topic": "Notice, opt-out or appeal, and risk assessment duties when ADMT makes significant decisions about consumers.",
        "applies_from": "2027-01-01",
        "use_cases": ["hiring", "employment", "lending", "credit", "insurance", "housing", "education", "healthcare", "automated_decisions", "consumer_profiling"],
    },
    "ca_sb_1119": {
        "law": "California SB 1119 (companion chatbots: children's safety)",
        "jurisdiction": "California",
        "topic": "Child-safety risk assessments and independent child-safety audits for companion chatbot operators.",
        "applies_from": "2027-07-01",
        "date_note": "SB 1119 duties for new or substantially modified companion chatbots begin July 1, 2027, not January 1, 2027.",
        "use_cases": ["companion_chatbot", "chatbot", "conversational_ai", "character_bot"],
    },
    "co_hb_26_1263": {
        "law": "Colorado HB 26-1263 (conversational artificial intelligence service operators)",
        "jurisdiction": "Colorado",
        "topic": "Disclosure and minor-safety duties for operators of conversational AI services.",
        "applies_from": "2027-01-01",
        "use_cases": ["companion_chatbot", "chatbot", "conversational_ai", "character_bot"],
    },
}

JURISDICTION_ALIASES = {
    "co": "Colorado", "colorado": "Colorado", "ca": "California", "california": "California",
    "us": "United States", "usa": "United States", "united states": "United States",
}

USE_CASE_ALIASES = {
    "hr": "hiring", "recruiting": "hiring", "recruitment": "hiring", "hiring": "hiring", "employment": "employment",
    "screening": "hiring", "lending": "lending", "credit": "credit", "insurance": "insurance", "housing": "housing",
    "education": "education", "healthcare": "healthcare", "legal": "legal", "essential services": "essential_services",
    "automated decisions": "automated_decisions", "admt": "automated_decisions", "automated decision making": "automated_decisions",
    "profiling": "consumer_profiling", "consumer profiling": "consumer_profiling",
    "chatbot": "chatbot", "companion chatbot": "companion_chatbot", "companion": "companion_chatbot",
    "conversational ai": "conversational_ai", "character bot": "character_bot",
    "mcp": "mcp_agents", "agents": "mcp_agents", "agentic ai": "mcp_agents", "ai agents": "mcp_agents", "mcp agents": "mcp_agents",
    "pqc": "pqc", "post quantum": "pqc", "post-quantum": "pqc", "cryptography": "pqc",
    "customer support": "customer_support", "support bot": "customer_support",
}


def _norm(s: str) -> str:
    return re.sub(r"[\s_\-]+", " ", s.strip().lower())


def _jurisdictions(values: Any) -> list[str]:
    if not isinstance(values, list) or not values:
        raise ValueError("jurisdictions must be a non-empty array of strings")
    out: list[str] = []
    for v in values:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("each jurisdiction must be a non-empty string")
        name = JURISDICTION_ALIASES.get(_norm(v), v.strip())
        if name not in out:
            out.append(name)
    return out


def _use_cases(values: Any) -> list[str]:
    if not isinstance(values, list) or not values:
        raise ValueError("ai_use_cases must be a non-empty array of strings")
    out: list[str] = []
    for v in values:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("each AI use case must be a non-empty string")
        name = USE_CASE_ALIASES.get(_norm(v), _norm(v).replace(" ", "_"))
        if name not in out:
            out.append(name)
    return out


def _company_size(value: Any) -> dict[str, Any]:
    if value is None:
        return {"label": "unknown", "employees": None}
    if isinstance(value, bool):
        raise ValueError("company_size must be an employee count or a size label")
    if isinstance(value, int):
        if value < 0:
            raise ValueError("company_size employee count cannot be negative")
        label = "small" if value < 50 else "mid" if value < 500 else "large"
        return {"label": label, "employees": value}
    if isinstance(value, str) and _norm(value) in ("small", "mid", "medium", "large", "enterprise"):
        label = {"medium": "mid", "enterprise": "large"}.get(_norm(value), _norm(value))
        return {"label": label, "employees": None}
    raise ValueError("company_size must be an employee count or one of: small, mid, large")


def _recommend(laws: list[dict[str, Any]], use_cases: list[str], size: dict[str, Any], jurisdictions: list[str]) -> dict[str, Any]:
    pqc = "pqc" in use_cases
    lane = "pqc" if pqc else "mcp"
    if size["label"] == "large" or len(laws) >= 3 or len(jurisdictions) >= 4:
        return {
            "tier": "mercury_invoice",
            "price_usd": 3000,
            "pack": "Full compliance pack or multi-workflow program",
            "payment_route": MERCURY_INVOICE["route"],
            "checkout_url": None,
            "next_step": MERCURY_INVOICE["how"],
            "why": "Large company, three or more applicable laws, or four or more jurisdictions usually needs a multi-workflow pack.",
        }
    if size["label"] == "mid" or len(laws) == 2 or len(use_cases) >= 3:
        return {
            "tier": "card_1495",
            "price_usd": 1495,
            "pack": "$1,495 PQC Readiness & Crypto-Agility Pack, Team Starter" if pqc else "$1,495 MCP & Agentic AI Compliance Pack, Team Starter",
            "payment_route": "card_only_stripe",
            "checkout_url": CARD_LINKS[1495][lane],
            "next_step": "Card-only Stripe checkout: " + CARD_LINKS[1495][lane],
            "why": "Mid-size company, two applicable laws, or several AI use cases.",
        }
    if laws:
        return {
            "tier": "card_695",
            "price_usd": 695,
            "pack": "AI Compliance Gap Diagnostic",
            "payment_route": "card_only_stripe",
            "checkout_url": CARD_LINKS[695],
            "next_step": "Card-only Stripe checkout: " + CARD_LINKS[695],
            "why": "One applicable law. The $695 diagnostic is credited toward a full pack bought within 30 days.",
        }
    return {
        "tier": "card_495",
        "price_usd": 495,
        "pack": "$495 PQC Readiness & Crypto-Agility Pack, Entry Screening" if pqc else "$495 MCP & Agentic AI Compliance Pack, Entry Screening",
        "payment_route": "card_only_stripe",
        "checkout_url": CARD_LINKS[495][lane],
        "next_step": "Card-only Stripe checkout: " + CARD_LINKS[495][lane],
        "why": "No listed January 2027 state law matched these inputs; an entry screening checks the setup.",
    }


def estimate_compliance_exposure(jurisdictions: Any, ai_use_cases: Any, company_size: Any = None) -> dict[str, Any]:
    js = _jurisdictions(jurisdictions)
    ucs = _use_cases(ai_use_cases)
    size = _company_size(company_size)
    matched = []
    for key, law in LAWS.items():
        if law["jurisdiction"] in js and any(u in law["use_cases"] for u in ucs):
            item = {k: v for k, v in law.items() if k != "use_cases"}
            item["id"] = key
            item["matched_use_cases"] = [u for u in ucs if u in law["use_cases"]]
            matched.append(item)
    notes = []
    if "United States" in js:
        notes.append("'United States' was given without states. Colorado and California laws are matched only when those states are named.")
    if any(m["id"] == "ca_sb_1119" for m in matched):
        notes.append(LAWS["ca_sb_1119"]["date_note"])
    return {
        "tool": "estimate_compliance_exposure",
        "inputs": {"jurisdictions": js, "ai_use_cases": ucs, "company_size": size},
        "applicable_laws": matched,
        "applicable_law_count": len(matched),
        "notes": notes,
        "recommended_pack": _recommend(matched, ucs, size, js),
        "billing_entity": "Hi Vibes LLC",
        "disclaimer": DISCLAIMER,
        "receipt_notice": RECEIPT_NOTICE,
    }


def get_compliance_docs(topic: str | None = None) -> dict[str, Any]:
    docs: dict[str, Any] = {
        "receipts": {
            "summary": "SHA-256 hash-chained receipts with optional detached ML-DSA-65 (FIPS 204) or hybrid Ed25519 + ML-DSA-65 signature sidecars.",
            "signer_repo": "https://github.com/mrdiamondhands/pqc-receipt-signer",
            "offline_browser_verifier": "https://github.com/mrdiamondhands/pqc-receipt-signer/blob/main/verifier.html",
            "two_tier": "v0.6.0 adds hot-path 32-byte SHA-256 digest chaining for sub-agent hops, a hybrid seal of the chain head, a cold-path SLH-DSA (FIPS 205) archive envelope, and a deterministic JSON SCITT export.",
            "alignment": ["draft-durga-pquip-pqc-agentic-delegation-01", "draft-romo-scitt-agentic-commerce-receipts-01"],
            "receipt_notice": RECEIPT_NOTICE,
        },
        "mcp_server": {
            "summary": "Read-only MCP server for AI-hiring scope checks, citation format checks, the service catalog, and buyer tools.",
            "repo": "https://github.com/mrdiamondhands/hi-vibes-compliance-mcp",
            "hosted_endpoint": "https://mcp.hivibesllc.com/mcp",
            "local_v060_tools": ["estimate_compliance_exposure", "get_compliance_docs", "create_scope_intake", "map_receipt_controls"],
        },
        "laws": [{**{k: v for k, v in law.items() if k != "use_cases"}, "id": key} for key, law in LAWS.items()],
        "controls": {
            "nist_sp_2400_102": "7 agentic AI attack classes, NISTAML.061 to NISTAML.067 (initial public draft, November 2026).",
            "aiuc_1": "6 domains and 50 active technical requirements (A to F).",
            "tool": "map_receipt_controls",
        },
        "checkout_and_invoice_routing": {
            "card_only_stripe": {
                "$195 Founder Personal Setup + Starter Pack": CARD_LINKS[195],
                "$495 MCP & Agentic AI Compliance Pack, Entry Screening": CARD_LINKS[495]["mcp"],
                "$495 PQC Readiness & Crypto-Agility Pack, Entry Screening": CARD_LINKS[495]["pqc"],
                "$695 AI Compliance Gap Diagnostic": CARD_LINKS[695],
                "$1,495 MCP & Agentic AI Compliance Pack, Team Starter": CARD_LINKS[1495]["mcp"],
                "$1,495 PQC Readiness & Crypto-Agility Pack, Team Starter": CARD_LINKS[1495]["pqc"],
            },
            "written_invoice": MERCURY_INVOICE,
            "currency": "USD",
            "billing_entity": "Hi Vibes LLC",
        },
        "sites": ["https://aicompliancereview.si", "https://humanintheloop.bot", "https://hivibesllc.com", "https://agenttavern.si"],
    }
    if topic is not None:
        if not isinstance(topic, str):
            raise ValueError("topic must be a string or null")
        key = _norm(topic).replace(" ", "_").replace("-", "_")
        if key:
            if key not in docs:
                raise ValueError("unknown topic. Use one of: " + ", ".join(docs))
            docs = {key: docs[key]}
    return {"tool": "get_compliance_docs", "docs": docs, "contact": CONTACT, "disclaimer": DISCLAIMER}


PII_PATTERNS = [
    ("email address", re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")),
    ("phone number", re.compile(r"(?:\+?1[\s.\-]?)?\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4}")),
    ("Social Security number", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("payment card number", re.compile(r"\b(?:\d[ \-]?){13,19}\b")),
]
INTAKE_FIELDS = {"company_name", "website_or_scope", "jurisdictions", "ai_use_cases", "company_size", "requested_tier"}
TIERS = {"195", "495", "695", "1495", "mercury_invoice", "recommend"}


def create_scope_intake(scope: Any) -> dict[str, Any]:
    """Validate a buyer scope locally and return an intake receipt plus the next step."""
    errors: list[str] = []
    if not isinstance(scope, dict):
        raise ValueError("scope must be an object")
    for k in scope:
        if k not in INTAKE_FIELDS:
            errors.append("unknown field " + str(k))
    company = scope.get("company_name")
    if not isinstance(company, str) or not company.strip() or len(company) > 200:
        errors.append("company_name is required (1 to 200 characters)")
    target = scope.get("website_or_scope")
    if not isinstance(target, str) or not target.strip() or len(target) > 500:
        errors.append("website_or_scope is required (1 to 500 characters)")
    for label, value in (("company_name", company), ("website_or_scope", target)):
        if isinstance(value, str):
            for kind, pat in PII_PATTERNS:
                if pat.search(value):
                    errors.append(f"{label} looks like it contains a {kind}; remove personal or payment details")
    tier = scope.get("requested_tier", "recommend")
    tier = str(tier).replace("$", "").replace(",", "").strip().lower() if tier is not None else "recommend"
    if tier not in TIERS:
        errors.append("requested_tier must be one of: 195, 495, 695, 1495, mercury_invoice, recommend")
    estimate = None
    if "jurisdictions" in scope or "ai_use_cases" in scope:
        try:
            estimate = estimate_compliance_exposure(scope.get("jurisdictions"), scope.get("ai_use_cases"), scope.get("company_size"))
        except ValueError as exc:
            errors.append(str(exc))
    elif tier == "recommend":
        errors.append("jurisdictions and ai_use_cases are required when requested_tier is recommend")

    if errors:
        return {"tool": "create_scope_intake", "accepted": False, "errors": errors, "stored": False, "sent": False,
                "privacy": "Nothing was stored or sent. Do not include personal, health, or payment details."}

    lane = "pqc" if estimate and "pqc" in estimate["inputs"]["ai_use_cases"] else "mcp"
    if tier == "recommend":
        rec = estimate["recommended_pack"]
        next_step = {k: rec[k] for k in ("tier", "price_usd", "pack", "payment_route", "checkout_url", "next_step")}
    elif tier == "mercury_invoice":
        next_step = {"tier": "mercury_invoice", "price_usd": None, "pack": "Full pack or retainer", "payment_route": MERCURY_INVOICE["route"],
                     "checkout_url": None, "next_step": MERCURY_INVOICE["how"]}
    elif tier == "195":
        next_step = {"tier": "card_195", "price_usd": 195, "pack": "$195 Founder Personal Setup + Starter Pack", "payment_route": "card_only_stripe",
                     "checkout_url": CARD_LINKS[195], "next_step": "Card-only Stripe checkout: " + CARD_LINKS[195]}
    elif tier == "695":
        next_step = {"tier": "card_695", "price_usd": 695, "pack": "AI Compliance Gap Diagnostic", "payment_route": "card_only_stripe",
                     "checkout_url": CARD_LINKS[695], "next_step": "Card-only Stripe checkout: " + CARD_LINKS[695]}
    else:
        price = int(tier)
        url = CARD_LINKS[price][lane]
        label = "$" + format(price, ",") + " " + ("PQC Readiness" if lane == "pqc" else "MCP & Agentic AI Compliance") + " Pack"
        next_step = {"tier": "card_" + tier, "price_usd": price, "pack": label,
                     "payment_route": "card_only_stripe", "checkout_url": url, "next_step": "Card-only Stripe checkout: " + url}

    normalized = {
        "company_name": company.strip(),
        "website_or_scope": target.strip(),
        "jurisdictions": estimate["inputs"]["jurisdictions"] if estimate else [],
        "ai_use_cases": estimate["inputs"]["ai_use_cases"] if estimate else [],
        "company_size": estimate["inputs"]["company_size"] if estimate else _company_size(scope.get("company_size")),
        "requested_tier": tier,
    }
    receipt = {
        "schema_version": "scope-intake-1",
        "intake_sha256": hashlib.sha256(canonical_bytes(normalized)).hexdigest(),
        "scope": normalized,
        "receipt_notice": RECEIPT_NOTICE,
    }
    return {
        "tool": "create_scope_intake",
        "accepted": True,
        "intake_receipt": receipt,
        "exposure": None if estimate is None else {"applicable_laws": estimate["applicable_laws"], "notes": estimate["notes"]},
        "next_step": next_step,
        "checkout_intake_fields": {"Company name": normalized["company_name"], "Website / domain or target scope": normalized["website_or_scope"]},
        "stored": False,
        "sent": False,
        "privacy": "Validated locally. Nothing was stored or sent.",
        "billing_entity": "Hi Vibes LLC",
        "disclaimer": DISCLAIMER,
    }


NIST_AGENTIC_ATTACK_CLASSES = [
    {"id": "NISTAML.061", "name": "Agent hijacking"},
    {"id": "NISTAML.062", "name": "Memory poisoning"},
    {"id": "NISTAML.063", "name": "Malicious tools"},
    {"id": "NISTAML.064", "name": "Malicious skills"},
    {"id": "NISTAML.065", "name": "Malicious agents"},
    {"id": "NISTAML.066", "name": "Resource exhaustion"},
    {"id": "NISTAML.067", "name": "Decomposition attacks"},
]

AIUC1_DOMAINS = {
    "A": "Data & Privacy", "B": "Security", "C": "Safety", "D": "Reliability", "E": "Accountability", "F": "Society",
}
AIUC1_ACTIVE = (
    [f"A{i:03d}" for i in range(1, 10)]
    + [f"B{i:03d}" for i in range(1, 11)]
    + [f"C{i:03d}" for i in range(1, 11)]
    + ["D001", "D003", "D004"]
    + [f"E{i:03d}" for i in range(1, 19) if i not in (7, 14)]
    + ["F001", "F002"]
)
AIUC1_OPTIONAL = ["B002", "B003", "B005", "C007", "C008", "C009", "E013", "E017"]

EVIDENCE_MAP: dict[str, dict[str, Any]] = {
    "hash_chain": {"detect": lambda r: True, "nist": [], "aiuc1": ["E015"], "why": "Hash-chained activity records support AI system activity logging."},
    "signature_sidecar": {"detect": lambda r: bool(r.get("signatures") or r.get("signature_b64")), "nist": [], "aiuc1": ["E015", "B008"], "why": "Signed records support log integrity and deployment protection evidence."},
    "human_review": {"detect": lambda r: r.get("hitl_proof") is not None or "human_resolution" in r or "human_review" in r, "nist": ["NISTAML.061"], "aiuc1": ["C007", "D003", "E004"], "why": "A recorded human review supports human review of high-risk outputs, approval of sensitive tool calls, and accountability."},
    "anti_rubber_stamp": {"detect": lambda r: isinstance(r.get("hitl_proof"), dict) and all(k in r["hitl_proof"] for k in ("payload_hash", "reviewer_dwell_ms", "override_authority")), "nist": ["NISTAML.061"], "aiuc1": ["C007", "D003", "E004"], "why": "payload_hash, reviewer dwell time, and named override authority show the review was substantive."},
    "tool_manifest": {"detect": lambda r: isinstance(r.get("tools"), list) or r.get("target_kind") == "tool-manifest", "nist": ["NISTAML.063", "NISTAML.064"], "aiuc1": ["B006", "D003"], "why": "A pinned tool manifest helps detect changed or malicious tools and skills and supports tool authorization."},
    "delegation_chain": {"detect": lambda r: r.get("schema_version") == "two-tier-sealed-1" or isinstance(r.get("hops"), list) or isinstance(r.get("hot_chain"), dict), "nist": ["NISTAML.065", "NISTAML.067"], "aiuc1": ["B006", "E015"], "why": "A digest-chained multi-hop record ties each sub-agent hop to the one before it."},
    "override_log": {"detect": lambda r: isinstance(r.get("records"), list), "nist": [], "aiuc1": ["E004", "E015"], "why": "An override log records who changed or reversed an automated decision."},
    "archive_envelope": {"detect": lambda r: r.get("schema_version") == "two-tier-cold-archive-1", "nist": [], "aiuc1": ["E015"], "why": "A long-horizon SLH-DSA archive envelope supports durable activity records."},
    "memory_source": {"detect": lambda r: "memory" in str(r.get("event_type", "")).lower(), "nist": ["NISTAML.062"], "aiuc1": ["A003"], "why": "Records of memory reads or writes help trace memory poisoning."},
    "resource_limits": {"detect": lambda r: any(k in r for k in ("rate_limit", "quota", "resource_limits")), "nist": ["NISTAML.066"], "aiuc1": ["B004", "D003"], "why": "Recorded limits support resource-exhaustion defenses."},
}


def map_receipt_controls(receipt: Any) -> dict[str, Any]:
    if not isinstance(receipt, dict):
        raise ValueError("receipt must be a JSON object")
    evidence = []
    nist: dict[str, set[str]] = {}
    aiuc: dict[str, set[str]] = {}
    for name, rule in EVIDENCE_MAP.items():
        try:
            present = bool(rule["detect"](receipt))
        except Exception:
            present = False
        if not present:
            continue
        evidence.append({"evidence": name, "why": rule["why"], "nist_sp_2400_102": rule["nist"], "aiuc_1": rule["aiuc1"]})
        for n in rule["nist"]:
            nist.setdefault(n, set()).add(name)
        for a in rule["aiuc1"]:
            aiuc.setdefault(a, set()).add(name)
    nist_rows = [dict(c, evidenced_by=sorted(nist.get(c["id"], set())), status="evidence-present" if c["id"] in nist else "no-receipt-evidence") for c in NIST_AGENTIC_ATTACK_CLASSES]
    domains = []
    for letter, dname in AIUC1_DOMAINS.items():
        ids = [i for i in AIUC1_ACTIVE if i.startswith(letter)]
        domains.append({
            "domain": letter,
            "name": dname,
            "active_requirements": len(ids),
            "requirements": [{"id": i, "optional": i in AIUC1_OPTIONAL, "evidenced_by": sorted(aiuc.get(i, set()))} for i in ids],
        })
    return {
        "tool": "map_receipt_controls",
        "receipt_sha256": hashlib.sha256(canonical_bytes(receipt)).hexdigest(),
        "evidence_detected": evidence,
        "nist_sp_2400_102": {
            "document": "NIST SP 2400-102e2026 ipd, Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations (initial public draft, November 2026)",
            "attack_class_count": len(NIST_AGENTIC_ATTACK_CLASSES),
            "attack_classes": nist_rows,
        },
        "aiuc_1": {
            "domain_count": len(AIUC1_DOMAINS),
            "active_requirement_count": len(AIUC1_ACTIVE),
            "requirements_with_evidence": sorted(aiuc),
            "domains": domains,
        },
        "scope": "Maps receipt evidence to controls an auditor or cyber insurer may ask about. Evidence support only; not an audit, certification, or legal advice.",
        "receipt_notice": RECEIPT_NOTICE,
    }
