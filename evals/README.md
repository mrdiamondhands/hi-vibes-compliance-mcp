# Evals

Open evaluation suites for [`hi-vibes-compliance-mcp`](https://github.com/mrdiamondhands/hi-vibes-compliance-mcp), published by Hi Vibes LLC under the MIT license.

These files let developers, evaluators, and AI agents check that the deterministic tools return the expected result for realistic inputs. They are regression benchmarks for the tools. They are not legal conclusions.

Not legal advice. Hi Vibes LLC is not a law firm.

## Files

| File | Tool under test | Cases |
| --- | --- | --- |
| [`hiring_compliance_eval.json`](hiring_compliance_eval.json) | `check_ai_hiring_jurisdiction_scope` | 30 multi-jurisdiction AI hiring scenarios (NYC Local Law 144, Illinois Video Interview Act and HB 3773, California CCPA/CPPA ADMT and Civil Rights Council rules, Colorado SB 26-189, Texas TRAIGA, EU AI Act Annex III employment, unrecognized places, and no-AI inputs) |
| [`citation_format_eval.json`](citation_format_eval.json) | `check_legal_citation_format` | 30 citation format and edge cases: valid U.S., F.2d, F.3d, F.4th, F. Supp. 3d, Cal., Cal. App., Cal. Rptr., regional reporters, short forms, normalization, hallucinated reporters, impossible years, implausible pages, and unsupported citation types |

## Case format

Hiring case:

```json
{
  "id": "H01",
  "scenario": "NYC staffing firm ranks applicants with an AI resume screener.",
  "input": {"states": ["NYC"], "uses_ai_screening": true, "uses_video_interview": false, "employee_count": null},
  "expected": {
    "recognized_jurisdictions": ["nyc"],
    "unrecognized_jurisdictions": [],
    "law_ids_returned": ["nyc-ll144"],
    "in_scope_law_ids": ["nyc-ll144"]
  }
}
```

Citation case:

```json
{
  "id": "C01",
  "description": "U.S. Reports, landmark case",
  "input": {"text": "Brown v. Board of Education, 347 U.S. 483 (1954)"},
  "expected": {
    "citation_count": 1,
    "citations": [
      {"citation": "347 U.S. 483", "normalized_citation": "347 U.S. 483", "status": "FORM_VALID", "citation_type": "full_case"}
    ]
  }
}
```

Citation statuses used by the tool: `FORM_VALID`, `REPORTER_MISMATCH`, `SUSPICIOUS`, `MALFORMED`, `UNSUPPORTED_CITATION_TYPE`. The citation check is format-only by default. `FORM_VALID` does not mean the cited case exists.

## Run the benchmark

```bash
python -m pip install -e ".[dev]" && python -m pytest -q
```

Or with uv:

```bash
uv run --extra dev pytest -q
```

[`tests/test_evals.py`](../tests/test_evals.py) runs all 60 eval cases together with the server's other tests.

## License

MIT. See [LICENSE](../LICENSE).
