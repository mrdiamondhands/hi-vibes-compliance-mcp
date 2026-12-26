"""Deterministic AI-hiring jurisdiction scope check.

This is an operational pre-check grounded in public statutes and rules as
understood on December 25, 2026. It is not legal advice.
"""

from __future__ import annotations

import re
from typing import Any

DISCLAIMER = (
    "Not legal advice. This is a deterministic scope pre-check for planning and "
    "documentation. It is not a legal opinion, not a certification, and not a "
    "substitute for review by qualified counsel. Hi Vibes LLC is not a law firm."
)

SITE = "https://aicompliancereview.si"
DIAGNOSTIC_URL = "https://buy.stripe.com/aFabJ00tv9f1cVW1vt3ks1I"
DIAGNOSTIC = {
    "name": "AI Compliance Gap Diagnostic",
    "price_usd": 695,
    "price_label": "$695 flat",
    "mercury_invoice_price_usd": 674.15,
    "mercury_note": "3% off by Mercury ACH or wire on a written invoice. The full $695 stays credited toward a full compliance pack bought within 30 days.",
    "turnaround": "48 business hours after payment clears and intake is complete",
    "checkout_url": DIAGNOSTIC_URL,
    "page": "https://aicompliancereview.si/diagnostic/ai-compliance-gap",
    "recommended_first_step": True,
}

AS_OF = "2026-12-25"

# Canonical jurisdiction keys.
NYC = "nyc"
ILLINOIS = "illinois"
CALIFORNIA = "california"
COLORADO = "colorado"
TEXAS = "texas"
EU = "eu"
NEW_YORK_STATE = "new_york_state"

_ALIASES: dict[str, str] = {}


def _alias(key: str, *names: str) -> None:
    for name in names:
        _ALIASES[_norm(name)] = key


def _norm(value: str) -> str:
    text = value.strip().lower()
    text = text.replace(".", " ")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


_alias(NYC, "nyc", "new york city", "new york, ny", "ny nyc", "city of new york", "nyc local law 144")
_alias(NEW_YORK_STATE, "ny", "n y", "new york", "new york state", "nys")
_alias(ILLINOIS, "il", "illinois", "ill")
_alias(CALIFORNIA, "ca", "california", "calif", "cal")
_alias(COLORADO, "co", "colorado", "colo")
_alias(TEXAS, "tx", "texas", "tex")
_alias(
    EU,
    "eu",
    "e u",
    "european union",
    "europe",
    "eea",
    "eu ai act",
    "austria",
    "belgium",
    "bulgaria",
    "croatia",
    "cyprus",
    "czechia",
    "czech republic",
    "denmark",
    "estonia",
    "finland",
    "france",
    "germany",
    "greece",
    "hungary",
    "ireland",
    "italy",
    "latvia",
    "lithuania",
    "luxembourg",
    "malta",
    "netherlands",
    "poland",
    "portugal",
    "romania",
    "slovakia",
    "slovenia",
    "spain",
    "sweden",
)


def normalize_jurisdiction(value: str) -> str | None:
    if not isinstance(value, str):
        return None
    return _ALIASES.get(_norm(value))


def _law(
    *,
    law_id: str,
    name: str,
    jurisdiction: str,
    status: str,
    applies_when: str,
    in_scope: bool,
    scope_reason: str,
    obligations: list[str],
    notes: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "law_id": law_id,
        "name": name,
        "jurisdiction": jurisdiction,
        "status_as_of": AS_OF,
        "status": status,
        "applies_when": applies_when,
        "in_scope": in_scope,
        "scope_reason": scope_reason,
        "obligations": obligations,
        "notes": notes or [],
    }


def _nyc(screening: bool, video: bool) -> dict[str, Any]:
    triggered = screening or video
    reason = (
        "New York City was named and an AI screening or AI video-interview tool is in use. "
        "Local Law 144 can apply when an automated employment decision tool is used for a job or promotion in New York City, including some remote roles tied to the city."
        if triggered
        else "New York City was named, but neither AI screening nor AI video interviews were indicated, so an automated employment decision tool is not shown."
    )
    notes = [
        "Local Law 144 is a New York City law. It is not a statewide New York rule.",
        "Candidate location and whether the role is in New York City can matter. Counsel should confirm coverage.",
    ]
    if video and not screening:
        notes.append(
            "A video interview is in scope only if the tool scores, ranks, or otherwise substantially assists the employment decision. A recording with no AI evaluation may fall outside the definition."
        )
    return _law(
        law_id="nyc-ll144",
        name="NYC Local Law 144 (Automated Employment Decision Tools)",
        jurisdiction="New York City",
        status="In force. Enforcement of the bias-audit and notice rules began July 5, 2023.",
        applies_when="An employer or employment agency uses an automated employment decision tool to screen a candidate or employee for a job or promotion in New York City.",
        in_scope=triggered,
        scope_reason=reason,
        obligations=[
            "Have an independent bias audit of the tool completed no more than one year before using it.",
            "Publish a summary of the most recent bias-audit results, including the distribution date, on the employer or agency website before use.",
            "Notify candidates and employees who reside in New York City at least 10 business days before the tool is used, and say that an automated employment decision tool will be used, which job qualifications or characteristics it assesses, and how to request an alternative selection process or a reasonable accommodation if one is available.",
            "Keep the audit and notice records so the published summary and the notice timing can be shown.",
        ],
        notes=notes,
    )


def _illinois_aipa(video: bool) -> dict[str, Any]:
    return _law(
        law_id="illinois-aipa",
        name="Illinois Artificial Intelligence Video Interview Act (820 ILCS 42)",
        jurisdiction="Illinois",
        status="In force.",
        applies_when="An employer uses artificial intelligence to analyze a video interview of an applicant for a position based in Illinois.",
        in_scope=video,
        scope_reason=(
            "Illinois was named and AI video interviews are in use."
            if video
            else "Illinois was named, but AI video interviews were not indicated. The Video Interview Act is aimed at AI analysis of video interviews."
        ),
        obligations=[
            "Notify the applicant before the interview that artificial intelligence may be used to analyze the video interview and may be considered in the hiring decision.",
            "Explain to the applicant how the artificial intelligence works and what general types of characteristics it uses to evaluate the applicant.",
            "Obtain the applicant's consent before the interview.",
            "Share the video only with persons whose expertise or technology is needed to evaluate the applicant.",
            "Delete copies of the video within 30 days after the applicant requests deletion, and instruct anyone who received a copy to delete it.",
        ],
    )


def _illinois_hb3773(screening: bool, video: bool) -> dict[str, Any]:
    triggered = screening or video
    return _law(
        law_id="illinois-hb3773",
        name="Illinois HB 3773 (artificial intelligence in employment, Illinois Human Rights Act)",
        jurisdiction="Illinois",
        status="In force since January 1, 2026. Illinois Department of Human Rights notice rules were re-proposed, with comments around February 1, 2027.",
        applies_when="An employer uses artificial intelligence in recruitment, hiring, promotion, discipline, discharge, or other terms and conditions of employment.",
        in_scope=triggered,
        scope_reason=(
            "Illinois was named and an AI screening or AI video-interview tool is in use."
            if triggered
            else "Illinois was named, but no AI screening or AI video interview was indicated."
        ),
        obligations=[
            "Do not use artificial intelligence in a way that subjects employees to discrimination on a protected basis under the Illinois Human Rights Act, including through zip code as a proxy.",
            "Give notice to employees and applicants when artificial intelligence is used for covered employment decisions.",
            "Keep records of the notice and of how the tool is used, so the notice practice can be shown.",
            "Watch the pending Illinois Department of Human Rights notice rules. The statute is already in force even while those rules are still being finalized.",
        ],
    )


def _california(screening: bool, video: bool, employee_count: int | None) -> list[dict[str, Any]]:
    triggered = screening or video
    count_note = (
        "Employee count was not provided. CCPA coverage is based on business thresholds, not headcount alone."
        if employee_count is None
        else f"Employee count provided: {employee_count}. Headcount alone does not decide CCPA coverage. Coverage depends on the CCPA business thresholds, such as revenue and the volume of personal information handled."
    )
    admt = _law(
        law_id="california-cppa-admt",
        name="California CCPA regulations on automated decisionmaking technology (CPPA)",
        jurisdiction="California",
        status="Adopted. The ADMT duties apply beginning January 1, 2027.",
        applies_when="A business covered by the CCPA uses automated decisionmaking technology to make a significant decision, which can include employment and hiring decisions.",
        in_scope=triggered,
        scope_reason=(
            "California was named and an AI screening or AI video-interview tool is in use. Whether the CCPA covers the business still has to be checked separately."
            if triggered
            else "California was named, but no AI screening or AI video interview was indicated."
        ),
        obligations=[
            "Before using ADMT for a significant decision, give a pre-use notice that describes the use and the consumer's rights.",
            "Offer an opt-out of ADMT, or another path the regulations allow, unless an exception applies.",
            "Provide access to information about how the ADMT was used in the decision, including the logic in plain language as the regulations describe.",
            "Where the rules require it, complete a risk assessment for ADMT used in significant decisions, and keep the assessment.",
            "If a human reviews the output, the review has to be meaningful: the reviewer understands the output, considers other relevant information, and has authority to change the decision. A rubber stamp does not take the tool outside ADMT.",
        ],
        notes=[
            count_note,
            "As of December 25, 2026, these ADMT duties are adopted and start on January 1, 2027. Plan the notices and review records before that date.",
        ],
    )
    crd = _law(
        law_id="california-crd-employment-ads",
        name="California Civil Rights Council employment regulations on automated-decision systems",
        jurisdiction="California",
        status="In force. Employment regulations addressing automated-decision systems took effect October 1, 2025.",
        applies_when="An employer or covered entity uses an automated-decision system or AI in employment decisions affecting applicants or employees in California.",
        in_scope=triggered,
        scope_reason=(
            "California was named and an AI screening or AI video-interview tool is in use."
            if triggered
            else "California was named, but no AI screening or AI video interview was indicated."
        ),
        obligations=[
            "Do not use an automated-decision system in a way that discriminates against applicants or employees on a basis protected by the Fair Employment and Housing Act.",
            "Keep relevant employment records, including automated-decision data, for the retention period in the regulations (four years).",
            "Be ready to explain the system's role if a discrimination claim is raised. Anti-bias testing can be relevant evidence, but it is not a safe harbor by itself.",
        ],
    )
    return [admt, crd]


def _colorado(screening: bool, video: bool) -> dict[str, Any]:
    triggered = screening or video
    return _law(
        law_id="colorado-sb26-189",
        name="Colorado SB 26-189 (Automated Decision-Making Technology in Consequential Decisions)",
        jurisdiction="Colorado",
        status="Enacted May 14, 2026. Applies January 1, 2027. Attorney General rules (4 CCR 904-6) take effect January 14, 2027. SB 26-189 repealed and replaced SB 24-205.",
        applies_when="A deployer uses automated decision-making technology in a consequential decision, including employment decisions.",
        in_scope=triggered,
        scope_reason=(
            "Colorado was named and an AI screening or AI video-interview tool is in use."
            if triggered
            else "Colorado was named, but no AI screening or AI video interview was indicated."
        ),
        obligations=[
            "Give notice when covered automated decision-making technology is used in a consequential decision such as employment.",
            "After an adverse outcome, provide an explanation and a way to seek human review and reconsideration.",
            "Make the human review meaningful: a trained person considers the evidence specific to the decision, not only a restatement of the tool's general logic.",
            "Keep records of notices, adverse-outcome explanations, and review requests for the period the statute and rules require.",
            "Prepare against SB 26-189, not the repealed SB 24-205. Do not treat the earlier litigation pause on SB 24-205 as a pause of SB 26-189.",
        ],
        notes=[
            "As of December 25, 2026, SB 26-189 has not yet reached its January 1, 2027 application date.",
        ],
    )


def _texas(screening: bool, video: bool) -> dict[str, Any]:
    triggered = screening or video
    return _law(
        law_id="texas-traiga",
        name="Texas Responsible Artificial Intelligence Governance Act (TRAIGA, HB 149)",
        jurisdiction="Texas",
        status="In force since January 1, 2026.",
        applies_when="A person develops or deploys an AI system in Texas. For private employers, the core rule is a prohibition on intentional unlawful discrimination, not a NYC-style bias-audit mandate.",
        in_scope=triggered,
        scope_reason=(
            "Texas was named and an AI screening or AI video-interview tool is in use."
            if triggered
            else "Texas was named, but no AI screening or AI video interview was indicated."
        ),
        obligations=[
            "Do not develop or deploy an AI system with the intent to unlawfully discriminate against a protected class.",
            "Do not treat TRAIGA's intent standard as the whole picture. Federal employment laws, including Title VII, can still reach disparate-impact outcomes.",
            "TRAIGA does not, by itself, require a private employer to run or publish a Local Law 144-style bias audit.",
            "If the same hiring flow screens candidates in New York City, Illinois, California, Colorado, or the EU, check those laws separately.",
        ],
    )


def _eu(screening: bool, video: bool) -> dict[str, Any]:
    triggered = screening or video
    return _law(
        law_id="eu-ai-act-annex-iii-employment",
        name="EU AI Act Annex III, point 4 (employment, workers management, and access to self-employment)",
        jurisdiction="European Union",
        status="Annex III high-risk obligations were delayed by the Digital Omnibus, Regulation (EU) 2026/1744. The Annex III high-risk date is December 2, 2027. Article 50 transparency has applied since August 2, 2026.",
        applies_when="An AI system is used for recruitment or selection, including placing targeted job ads, screening or filtering applications, and evaluating candidates, or for decisions on promotion, termination, task allocation, or monitoring and evaluating workers, where the EU AI Act applies.",
        in_scope=triggered,
        scope_reason=(
            "The European Union was named and an AI screening or AI video-interview tool is in use."
            if triggered
            else "The European Union was named, but no AI screening or AI video interview was indicated."
        ),
        obligations=[
            "Treat AI used to recruit, screen, or evaluate candidates or workers as a likely high-risk use under Annex III, point 4, unless a specific exception applies.",
            "Providers of high-risk systems have duties on risk management, data governance, technical documentation, logging, transparency to deployers, human oversight, accuracy, robustness, and cybersecurity.",
            "Deployers of high-risk systems have duties on use according to instructions, human oversight, monitoring, log keeping, and informing workers or their representatives where required.",
            "Plan for the delayed Annex III high-risk application date of December 2, 2027. Do not use the original August 2, 2026 date.",
            "Separately check GDPR rules on automated decision-making and transparency, and any Article 50 transparency duty that already applies.",
        ],
    )


def check_ai_hiring_jurisdiction_scope(
    states: list[str],
    uses_ai_screening: bool,
    uses_video_interview: bool,
    employee_count: int | None = None,
) -> dict[str, Any]:
    """Return a deterministic AI-hiring scope pre-check. Not legal advice."""
    if not isinstance(states, list) or not states:
        raise ValueError("states must be a non-empty list of jurisdiction names")
    if len(states) > 50:
        raise ValueError("states is limited to 50 entries")
    cleaned: list[str] = []
    for item in states:
        if not isinstance(item, str) or not item.strip():
            raise ValueError("each state must be a non-empty string")
        if len(item) > 80:
            raise ValueError("each state name must be 80 characters or fewer")
        cleaned.append(item.strip())
    if not isinstance(uses_ai_screening, bool):
        raise ValueError("uses_ai_screening must be true or false")
    if not isinstance(uses_video_interview, bool):
        raise ValueError("uses_video_interview must be true or false")
    if employee_count is not None:
        if isinstance(employee_count, bool) or not isinstance(employee_count, int):
            raise ValueError("employee_count must be an integer or null")
        if employee_count < 0 or employee_count > 10_000_000:
            raise ValueError("employee_count must be between 0 and 10000000")

    recognized: list[dict[str, str]] = []
    unrecognized: list[str] = []
    keys: list[str] = []
    for raw in cleaned:
        key = normalize_jurisdiction(raw)
        if key is None:
            unrecognized.append(raw)
            continue
        recognized.append({"input": raw, "matched": key})
        if key == NEW_YORK_STATE:
            # Statewide New York is not the same as New York City. Still surface LL144
            # with a note, because city coverage is a common miss.
            if NYC not in keys:
                keys.append(NYC)
            if NEW_YORK_STATE not in keys:
                keys.append(NEW_YORK_STATE)
        elif key not in keys:
            keys.append(key)

    laws: list[dict[str, Any]] = []
    for key in keys:
        if key == NYC:
            law = _nyc(uses_ai_screening, uses_video_interview)
            if NEW_YORK_STATE in keys and not any(
                normalize_jurisdiction(item) == NYC for item in cleaned
            ):
                law["notes"] = list(law["notes"]) + [
                    "The input named New York without saying New York City. Local Law 144 is checked here because city coverage is easy to miss, but it applies to New York City, not to all of New York State."
                ]
                if not (uses_ai_screening or uses_video_interview):
                    law["in_scope"] = False
            laws.append(law)
        elif key == ILLINOIS:
            laws.append(_illinois_aipa(uses_video_interview))
            laws.append(_illinois_hb3773(uses_ai_screening, uses_video_interview))
        elif key == CALIFORNIA:
            laws.extend(_california(uses_ai_screening, uses_video_interview, employee_count))
        elif key == COLORADO:
            laws.append(_colorado(uses_ai_screening, uses_video_interview))
        elif key == TEXAS:
            laws.append(_texas(uses_ai_screening, uses_video_interview))
        elif key == EU:
            laws.append(_eu(uses_ai_screening, uses_video_interview))

    in_scope_ids = [law["law_id"] for law in laws if law["in_scope"]]
    return {
        "tool": "check_ai_hiring_jurisdiction_scope",
        "as_of": AS_OF,
        "inputs": {
            "states": cleaned,
            "uses_ai_screening": uses_ai_screening,
            "uses_video_interview": uses_video_interview,
            "employee_count": employee_count,
        },
        "recognized_jurisdictions": recognized,
        "unrecognized_jurisdictions": unrecognized,
        "covered_laws": [
            "NYC Local Law 144",
            "Illinois Artificial Intelligence Video Interview Act",
            "Illinois HB 3773",
            "California CCPA/CPPA ADMT regulations",
            "California Civil Rights Council employment automated-decision regulations",
            "Colorado SB 26-189",
            "Texas TRAIGA",
            "EU AI Act Annex III employment",
        ],
        "laws": laws,
        "in_scope_law_ids": in_scope_ids,
        "summary": (
            f"{len(in_scope_ids)} covered law(s) appear in scope for the inputs given."
            if laws
            else "None of the named jurisdictions matched the laws this tool covers."
        ),
        "disclaimer": DISCLAIMER,
        "learn_more": SITE,
        "paid_diagnostic": DIAGNOSTIC,
    }
