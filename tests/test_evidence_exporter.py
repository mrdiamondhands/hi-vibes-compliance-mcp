"""Tests for the evidence exporter (GRC bundle, OWASP-aligned records, retention manifest, SARIF link)."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from hi_vibes_compliance_mcp import evidence_exporter as ex  # noqa: E402

FIX = ROOT / "examples" / "evidence"
DECISION = FIX / "decision-chain.sample.json"
V1 = FIX / "v1-receipt-chain.sample.json"
SARIF = FIX / "predeploy-scan.sample.sarif.json"
LINK_TIME = "2026-12-28T18:00:00Z"


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "hi_vibes_compliance_mcp.evidence_exporter", *map(str, args)],
        capture_output=True, text=True, cwd=ROOT, env={"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin"},
    )


class ExporterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="evidence-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_both_chain_formats_verify(self):
        for path, fmt in ((DECISION, "decision-chain"), (V1, "v1")):
            report = ex.verify_chain(ex.load_json(path))
            self.assertEqual(report["result"], "PASS", report)
            self.assertEqual(report["format"], fmt)

    def test_export_writes_all_evidence_files(self):
        for path in (DECISION, V1):
            out = self.tmp / path.stem
            result = ex.export_evidence(path, out)
            self.assertEqual(result["result"], "OK")
            for name in ("vanta-drata-evidence-bundle.json", "owasp-agentic-evidence.json",
                         "retention-archive-manifest.json", "receipt-chain.archive.json"):
                self.assertTrue((out / name).is_file(), name)

    def test_grc_bundle_has_90_day_window_and_human_reviews(self):
        out = self.tmp / "grc"
        ex.export_evidence(DECISION, out)
        bundle = json.loads((out / "vanta-drata-evidence-bundle.json").read_text())
        window = bundle["evidence_summary"]["operational_window"]
        self.assertEqual(window["window_days"], 90)
        self.assertEqual(window["receipts_in_window"], 3)
        self.assertEqual(window["human_reviews_in_window"], 1)
        self.assertEqual(len(bundle["resources"]), 3)
        self.assertEqual(bundle["evidence_summary"]["chain_verification"], "PASS")

    def test_90_day_window_excludes_older_receipts(self):
        out = self.tmp / "old"
        ex.export_evidence(DECISION, out, as_of="2027-06-01T00:00:00Z")
        window = json.loads((out / "vanta-drata-evidence-bundle.json").read_text())["evidence_summary"]["operational_window"]
        self.assertEqual(window["receipts_in_window"], 0)

    def test_owasp_records_carry_identity_policy_and_integrity(self):
        out = self.tmp / "owasp"
        ex.export_evidence(DECISION, out)
        data = json.loads((out / "owasp-agentic-evidence.json").read_text())
        self.assertEqual(len(data["records"]), 3)
        tool = data["records"][1]
        self.assertEqual(tool["agent_identity"]["agent_id"], "agent-synthetic-a")
        self.assertEqual(tool["tool_interaction"]["tool_name"], "ticket_lookup")
        self.assertEqual(tool["authorization_decision"]["decision"], "pass")
        self.assertEqual(data["records"][2]["human_oversight"]["action"], "rejected")
        self.assertEqual(tool["integrity"]["prev_receipt_sha256"], data["records"][0]["integrity"]["receipt_sha256"])

    def test_retention_manifest_is_four_years_and_hashes_match(self):
        out = self.tmp / "ret"
        ex.export_evidence(V1, out)
        manifest = json.loads((out / "retention-archive-manifest.json").read_text())
        policy = manifest["retention_policy"]
        self.assertEqual(policy["minimum_retention_years"], 4)
        last = policy["last_record_utc"]
        self.assertEqual(policy["retain_until_utc"][:4], str(int(last[:4]) + 4))
        self.assertEqual(policy["colorado_retain_until_utc"][:4], str(int(last[:4]) + 3))
        for entry in manifest["files"]:
            digest = hashlib.sha256((out / entry["name"]).read_bytes()).hexdigest()
            self.assertEqual(digest, entry["sha256"], entry["name"])
        self.assertIn("not a SEC Rule 17a-4 compliant recordkeeping archive", manifest["recordkeeping_note"])

    def test_sarif_digest_links_into_runtime_chain(self):
        for path, key in ((DECISION, "receipt_sha256"), (V1, "receipt_hash")):
            out = self.tmp / ("sarif-" + path.stem)
            result = ex.export_evidence(path, out, sarif_path=SARIF, link_time=LINK_TIME)
            self.assertTrue(result["sarif_linked"])
            self.assertEqual(result["receipt_count"], 4)
            archived = json.loads((out / "receipt-chain.archive.json").read_text())
            self.assertEqual(ex.verify_chain(archived)["result"], "PASS")
            link = json.loads((out / "predeploy-runtime-link.json").read_text())
            self.assertEqual(link["predeploy_scan"]["sarif_sha256"], hashlib.sha256(SARIF.read_bytes()).hexdigest())
            self.assertEqual(link["runtime_receipt_sha256"], archived["receipts"][-1][key])
            self.assertEqual(archived["head_hash"], link["runtime_receipt_sha256"])
            owasp = json.loads((out / "owasp-agentic-evidence.json").read_text())
            self.assertEqual(owasp["records"][-1]["predeploy_scan"]["sarif_sha256"], link["predeploy_scan"]["sarif_sha256"])
            self.assertEqual((out / "predeploy-scan.sarif.json").read_bytes(), SARIF.read_bytes())

    def test_sarif_link_is_deterministic_for_fixed_time(self):
        a, _ = ex.link_sarif(ex.load_json(DECISION), SARIF, LINK_TIME)
        b, _ = ex.link_sarif(ex.load_json(DECISION), SARIF, LINK_TIME)
        self.assertEqual(a, b)

    def test_tampered_chain_is_refused(self):
        chain = json.loads(DECISION.read_text())
        chain["receipts"][1]["tool_call"]["outcome"] = "failed"
        bad = self.tmp / "tampered.json"
        bad.write_text(json.dumps(chain))
        with self.assertRaises(ex.EvidenceError):
            ex.export_evidence(bad, self.tmp / "bad-out")
        res = run_cli("verify", "--chain", bad)
        self.assertEqual(res.returncode, 1)

    def test_removed_receipt_is_detected(self):
        chain = json.loads(V1.read_text())
        del chain["receipts"][1]
        report = ex.verify_chain(chain)
        self.assertEqual(report["result"], "FAIL")

    def test_non_sarif_file_is_refused(self):
        res = run_cli("export", "--chain", DECISION, "--out-dir", self.tmp / "x", "--sarif", DECISION)
        self.assertEqual(res.returncode, 2)
        self.assertIn("SARIF", res.stderr)

    def test_cli_export(self):
        res = run_cli("export", "--chain", V1, "--out-dir", self.tmp / "cli", "--sarif", SARIF)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout)["receipt_count"], 4)

    def test_input_file_is_not_modified(self):
        before = DECISION.read_bytes()
        ex.export_evidence(DECISION, self.tmp / "ro", sarif_path=SARIF)
        self.assertEqual(DECISION.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
