"""Structured flat-fee service catalog for Hi Vibes LLC storefronts.

Matches the hosted v0.3.0 catalog at https://mcp.hivibesllc.com/mcp.
Locked flat USD ladder only.
"""

from __future__ import annotations

from typing import Any

DISCLAIMER = "Not legal advice. Prices are flat fees in USD as listed on the public storefronts. Scope, price, and turnaround are confirmed in writing before work starts."

SITES = {
    "aicompliancereview.si": "https://aicompliancereview.si",
    "humanintheloop.bot": "https://humanintheloop.bot",
    "agenttavern.si": "https://agenttavern.si",
    "hivibesllc.com": "https://hivibesllc.com",
}

PAYMENT_OPTIONS = {
    "stripe_card": "Card-only Stripe checkout for the $495, $695, and $1,495 entry tiers.",
    "mercury_wire_ach": "$3,000 and $7,500 packs, and monthly retainers of $1,950, $2,950, and $4,500 per month, are paid by written Mercury ACH or wire invoice or purchase order. 3% Mercury ACH or wire discount on one-time packs from $495 to $7,500 only. The discount does not apply to monthly retainers or to amounts under $495.",
    "currency": "USD",
}

PRICING_LADDER = {
    "currency": "USD",
    "card_checkout_entry_tiers_usd": [
        495,
        695,
        1495,
    ],
    "card_checkout": "Card-only Stripe checkout for the $495, $695, and $1,495 entry tiers.",
    "written_invoice_only": "$3,000 and $7,500 packs, and monthly retainers of $1,950, $2,950, and $4,500 per month, are paid by written Mercury ACH or wire invoice or purchase order.",
    "mercury_discount": "3% Mercury ACH or wire discount on one-time packs from $495 to $7,500 only. The discount does not apply to monthly retainers or to amounts under $495.",
    "billing_entity": "Hi Vibes LLC",
}

BILLING_ENTITY = {
    "legal_name": "Hi Vibes LLC",
    "california_llc_number": "202460414262",
    "public_business_address": "1999 Harrison St, Suite 1800, PMB 9007, Oakland, CA 94612",
    "email": "hivibes@agenttavern.si",
}

NOTICES = {
    "receipt": "SHA-256 hash-chained tamper-evident receipt — not a SEC Rule 17a-4 compliant recordkeeping archive",
    "disclaimer": "Not legal advice",
    "billing_entity": {
        "legal_name": "Hi Vibes LLC",
        "california_llc_number": "202460414262",
        "public_business_address": "1999 Harrison St, Suite 1800, PMB 9007, Oakland, CA 94612",
        "email": "hivibes@agenttavern.si",
    },
}

RECEIPT_NOTICE = "SHA-256 hash-chained tamper-evident receipt — not a SEC Rule 17a-4 compliant recordkeeping archive"

CATEGORIES = ("ai_compliance", "human_in_the_loop", "dual_perspective_red_team_review", "agent_tavern", "corporate",)

SERVICES: list[dict[str, Any]] = [
    {
        "id": "ai-compliance-gap-diagnostic",
        "category": "ai_compliance",
        "site": "aicompliancereview.si",
        "name": "AI Compliance Gap Diagnostic",
        "price_usd": 695,
        "price_label": "$695 flat",
        "billing": "one-time",
        "mercury_invoice_price_usd": 674.15,
        "turnaround": "48 business hours after payment clears and intake is complete",
        "page": "https://aicompliancereview.si/diagnostic/ai-compliance-gap",
        "checkout_url": "https://buy.stripe.com/aFabJ00tv9f1cVW1vt3ks1I",
        "notes": "Recommended first step. 100% credited toward a full compliance pack bought within 30 days. The credit stays the full $695 even if the diagnostic was paid at the $674.15 invoice price.",
        "recommended_first_step": True,
        "payment_route": "card_only_stripe",
        "payment_note": "Card-only Stripe checkout at list price. 3% off by Mercury ACH or wire on a written invoice.",
    },
    {
        "id": "hr-tech-staffing-ai-single-list",
        "category": "ai_compliance",
        "site": "aicompliancereview.si",
        "name": "HR Tech and Staffing Platforms, single workflow, list rate",
        "price_usd": 3000,
        "price_label": "$3,000",
        "billing": "one-time",
        "mercury_invoice_price_usd": 2910,
        "turnaround": "About 5 business days after intake and payment clear for a single-workflow pack",
        "page": "https://aicompliancereview.si/verticals/hr-tech-staffing-ai",
        "checkout_url": None,
        "payment_route": "written_mercury_invoice_or_po",
        "payment_note": "Written Mercury ACH or wire invoice or purchase order. Card checkout is limited to the $495, $695, and $1,495 entry tiers.",
    },
    {
        "id": "us-state-ai-admt-colorado-standard",
        "category": "ai_compliance",
        "site": "aicompliancereview.si",
        "name": "US State AI and Automated Decisions, standard list",
        "price_usd": 3000,
        "price_label": "$3,000",
        "billing": "one-time",
        "mercury_invoice_price_usd": 2910,
        "turnaround": "5 business days after intake and payment clear for a single-workflow pack",
        "page": "https://aicompliancereview.si/verticals/us-state-ai-admt-colorado",
        "checkout_url": None,
        "payment_route": "written_mercury_invoice_or_po",
        "payment_note": "Written Mercury ACH or wire invoice or purchase order. Card checkout is limited to the $495, $695, and $1,495 entry tiers.",
    },
    {
        "id": "california-employer-ai-single-list",
        "category": "ai_compliance",
        "site": "aicompliancereview.si",
        "name": "California Employer AI, single workflow, list rate",
        "price_usd": 3000,
        "price_label": "$3,000",
        "billing": "one-time",
        "mercury_invoice_price_usd": 2910,
        "turnaround": "About 5 business days after intake and payment clear for a single-workflow pack",
        "page": "https://aicompliancereview.si/verticals/california-employer-ai-ab1883-sb951",
        "checkout_url": None,
        "payment_route": "written_mercury_invoice_or_po",
        "payment_note": "Written Mercury ACH or wire invoice or purchase order. Card checkout is limited to the $495, $695, and $1,495 entry tiers.",
    },
    {
        "id": "cb-war-room-stress-test",
        "category": "dual_perspective_red_team_review",
        "site": "agenttavern.si",
        "name": "Dual-Perspective Red-Team Review: War-Room Stress-Test",
        "price_usd": 495,
        "price_label": "$495 one-time",
        "billing": "one-time",
        "mercury_invoice_price_usd": 480.15,
        "turnaround": "Confirmed in writing at intake",
        "page": "https://agenttavern.si",
        "checkout_url": "https://buy.stripe.com/dRm00ifopcrd9JKeif3kt2t",
        "sku": "cb-war-room-stress-test",
        "notes": "Recommended first step in the Dual-Perspective Red-Team Review line.",
        "recommended_first_step": True,
        "payment_route": "card_only_stripe",
        "payment_note": "Card-only Stripe checkout at list price. 3% off by Mercury ACH or wire on a written invoice.",
    },
    {
        "id": "cb-saas-spend-teardown",
        "category": "dual_perspective_red_team_review",
        "site": "agenttavern.si",
        "name": "Dual-Perspective Red-Team Review: No-BS AI & SaaS Spend Tear-Down",
        "price_usd": 695,
        "price_label": "$695 one-time",
        "billing": "one-time",
        "mercury_invoice_price_usd": 674.15,
        "turnaround": "Confirmed in writing at intake",
        "page": "https://agenttavern.si",
        "checkout_url": "https://buy.stripe.com/14AcN4dghcrdbRS7TR3kt2u",
        "sku": "cb-saas-spend-teardown",
        "payment_route": "card_only_stripe",
        "payment_note": "Card-only Stripe checkout at list price. 3% off by Mercury ACH or wire on a written invoice.",
    },
    {
        "id": "hivibes-corporate-hub",
        "category": "corporate",
        "site": "hivibesllc.com",
        "name": "Hi Vibes LLC corporate hub",
        "price_usd": None,
        "price_label": "No separate checkout on the corporate hub",
        "billing": None,
        "mercury_invoice_price_usd": None,
        "turnaround": None,
        "page": "https://hivibesllc.com",
        "checkout_url": None,
        "notes": "hivibesllc.com is the company hub. Fixed-price AI services are purchased on agenttavern.si, human-review services on humanintheloop.bot, and compliance reviews on aicompliancereview.si.",
        "payment_route": "written_mercury_invoice_or_po",
        "payment_note": "Written Mercury ACH or wire invoice or purchase order. Card checkout is limited to the $495, $695, and $1,495 entry tiers.",
    },
]


def get_hi_vibes_service_catalog(category: str | None = None) -> dict[str, Any]:
    """Return structured flat-fee services. Optional category filters the list."""
    if category is not None and not isinstance(category, str):
        raise ValueError("category must be a string or null")
    selected = None
    if category is not None and category.strip():
        selected = category.strip().lower().replace("-", "_").replace(" ", "_")
        aliases = {
            "compliance": "ai_compliance",
            "aicompliancereview": "ai_compliance",
            "aicompliancereview.si": "ai_compliance",
            "hitl": "human_in_the_loop",
            "humanintheloop": "human_in_the_loop",
            "humanintheloop.bot": "human_in_the_loop",
            "dual_perspective": "dual_perspective_red_team_review",
            "agenttavern": "agent_tavern",
            "agenttavern.si": "agent_tavern",
            "hivibesllc": "corporate",
            "hivibesllc.com": "corporate",
        }
        selected = aliases.get(selected, selected)
        if selected not in CATEGORIES:
            raise ValueError("unknown category. Use one of: " + ", ".join(CATEGORIES))
    services = [dict(item) for item in SERVICES if selected is None or item["category"] == selected]
    return {
        "tool": "get_hi_vibes_service_catalog",
        "currency": "USD",
        "category": selected,
        "categories": list(CATEGORIES),
        "service_count": len(services),
        "services": services,
        "payment_options": PAYMENT_OPTIONS,
        "pricing_ladder": PRICING_LADDER,
        "billing_entity": BILLING_ENTITY,
        "contact": "hivibes@agenttavern.si",
        "disclaimer": DISCLAIMER,
        "sites": SITES,
        "notices": NOTICES,
        "receipt_notice": RECEIPT_NOTICE,
    }
