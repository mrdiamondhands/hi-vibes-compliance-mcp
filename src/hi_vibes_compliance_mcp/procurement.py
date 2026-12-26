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
            "stripe_card": "Card through Stripe, at list price.",
            "stripe_usdc": "USDC through Stripe, at list price.",
            "mercury_wire_ach": (
                "Mercury ACH or wire on a written invoice. Eligible one-time packs from $495 to $7,500 receive 3% off. "
                "Deals above $7,500 are paid by Mercury ACH or wire on a written invoice and statement of work."
            ),
            "x_money": "X Money (@AgentTavernSI), at list price, on request.",
            "currency": "USD",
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
            "page": "https://aicompliancereview.si/diagnostic/ai-compliance-gap",
        },
        "procurement_page": "https://aicompliancereview.si/procurement",
        "data_handling": "Client files are not used to train models.",
        "disclaimer": (
            "Not legal advice. Hi Vibes LLC provides documentation, human review, and operational pre-checks. "
            "It is not a law firm, not a CPA firm, and does not file papers with a regulator."
        ),
    }
