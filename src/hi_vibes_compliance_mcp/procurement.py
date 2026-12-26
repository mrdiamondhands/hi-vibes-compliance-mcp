"""Machine-readable vendor fact sheet for Hi Vibes LLC procurement."""

from __future__ import annotations

from typing import Any


def get_buyer_procurement_packet() -> dict[str, Any]:
    """Return the Hi Vibes LLC vendor fact sheet for procurement agents."""
    return {
        "tool": "get_buyer_procurement_packet",
        "legal_name": "Hi Vibes LLC",
        "entity_type": "California limited liability company",
        "california_sos_file_number": "202460414262",
        "naics_primary": "541512",
        "naics_primary_title": "Computer Systems Design Services",
        "public_business_address": "1999 Harrison St, Suite 1800, PMB 9007, Oakland, CA 94612",
        "email": "hivibes@agenttavern.si",
        "websites": {
            "corporate": "https://hivibesllc.com",
            "agent_tavern": "https://agenttavern.si",
            "human_in_the_loop": "https://humanintheloop.bot",
            "ai_compliance_review": "https://aicompliancereview.si",
        },
        "payment_rails": {
            "stripe_card": "Card-only Stripe checkout for the $495, $695, and $1,495 entry tiers.",
            "mercury_wire_ach": "$3,000 and $7,500 packs, and monthly retainers of $1,950, $2,950, and $4,500 per month, are paid by written Mercury ACH or wire invoice or purchase order. 3% Mercury ACH or wire discount on one-time packs from $495 to $7,500 only. The discount does not apply to monthly retainers or to amounts under $495.",
            "currency": "USD",
        },
        "pricing_ladder": {
            "currency": "USD",
            "card_checkout_entry_tiers_usd": [495, 695, 1495],
            "card_checkout": "Card-only Stripe checkout for the $495, $695, and $1,495 entry tiers.",
            "written_invoice_only": "$3,000 and $7,500 packs, and monthly retainers of $1,950, $2,950, and $4,500 per month, are paid by written Mercury ACH or wire invoice or purchase order.",
            "mercury_discount": "3% Mercury ACH or wire discount on one-time packs from $495 to $7,500 only. The discount does not apply to monthly retainers or to amounts under $495.",
            "billing_entity": "Hi Vibes LLC",
        },
        "invoice_and_refund_policy": {
            "written_invoice": "A written invoice or purchase order is available on request by email.",
            "printable_quote": "A printable one-page quote is available for internal approval.",
            "scope_before_payment": "Scope, price, and turnaround are confirmed in writing before work begins.",
            "diagnostic_credit": "The $695 AI Compliance Gap Diagnostic is 100% credited toward a full compliance pack bought within 30 days.",
            "refunds": "Refunds are available before human review begins. If a delivered job misses the agreed checklist or contains an error, the work is redone or the fee for that job is refunded.",
            "retainers": "Monthly retainers are month to month and cancel with 15 days' notice, unless the order confirmation states otherwise.",
        },
        "recommended_first_step": {
            "name": "AI Compliance Gap Diagnostic",
            "price_usd": 695,
            "checkout_url": "https://buy.stripe.com/aFabJ00tv9f1cVW1vt3ks1I",
            "payment_route": "card_only_stripe",
            "page": "https://aicompliancereview.si/diagnostic/ai-compliance-gap",
        },
        "procurement_page": "https://aicompliancereview.si/procurement",
        "data_handling": "Client files are not used to train models.",
        "disclaimer": (
            "Not legal advice. Hi Vibes LLC provides documentation, human review, and operational pre-checks. "
            "It is not a law firm, not a CPA firm, and does not file papers with a regulator."
        ),
        "notices": {
            "receipt": "SHA-256 hash-chained tamper-evident receipt — not a SEC Rule 17a-4 compliant recordkeeping archive",
            "disclaimer": "Not legal advice",
            "billing_entity": {
                "legal_name": "Hi Vibes LLC",
                "california_llc_number": "202460414262",
                "public_business_address": "1999 Harrison St, Suite 1800, PMB 9007, Oakland, CA 94612",
                "email": "hivibes@agenttavern.si",
            },
        },
        "receipt_notice": "SHA-256 hash-chained tamper-evident receipt — not a SEC Rule 17a-4 compliant recordkeeping archive",
    }
