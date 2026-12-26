"""Run the open eval suites in evals/ against the MCP tools.

Each case in evals/hiring_compliance_eval.json is checked against
check_ai_hiring_jurisdiction_scope, and each case in
evals/citation_format_eval.json is checked against check_legal_citation_format.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from hi_vibes_compliance_mcp.citations import check_legal_citation_format
from hi_vibes_compliance_mcp.jurisdiction import check_ai_hiring_jurisdiction_scope

EVALS = Path(__file__).resolve().parents[1] / "evals"
HIRING = json.loads((EVALS / "hiring_compliance_eval.json").read_text(encoding="utf-8"))
CITATIONS = json.loads((EVALS / "citation_format_eval.json").read_text(encoding="utf-8"))


def test_eval_files_have_30_cases_each():
    assert HIRING["case_count"] == 30 == len(HIRING["cases"])
    assert CITATIONS["case_count"] == 30 == len(CITATIONS["cases"])
    assert HIRING["license"] == "MIT"
    assert CITATIONS["license"] == "MIT"
    ids = [c["id"] for c in HIRING["cases"]] + [c["id"] for c in CITATIONS["cases"]]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("case", HIRING["cases"], ids=[c["id"] for c in HIRING["cases"]])
def test_hiring_compliance_eval(case):
    args = case["input"]
    result = check_ai_hiring_jurisdiction_scope(
        states=args["states"],
        uses_ai_screening=args["uses_ai_screening"],
        uses_video_interview=args["uses_video_interview"],
        employee_count=args["employee_count"],
    )
    expected = case["expected"]
    assert [x["matched"] for x in result["recognized_jurisdictions"]] == expected["recognized_jurisdictions"]
    assert result["unrecognized_jurisdictions"] == expected["unrecognized_jurisdictions"]
    assert [law["law_id"] for law in result["laws"]] == expected["law_ids_returned"]
    assert result["in_scope_law_ids"] == expected["in_scope_law_ids"]
    assert result["disclaimer"].startswith("Not legal advice")


@pytest.mark.parametrize("case", CITATIONS["cases"], ids=[c["id"] for c in CITATIONS["cases"]])
def test_citation_format_eval(case):
    result = check_legal_citation_format(case["input"]["text"])
    expected = case["expected"]
    assert result["citation_count"] == expected["citation_count"]
    got = [
        {
            "citation": c["citation"],
            "normalized_citation": c["normalized_citation"],
            "status": c["status"],
            "citation_type": c["citation_type"],
        }
        for c in result["citations"]
    ]
    assert got == expected["citations"]
    assert result["snapshot_connected"] is False
    assert len(result["receipt"]["receipt_sha256"]) == 64
