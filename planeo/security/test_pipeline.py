"""The public release review contract. No cluster, Herdr session or model calls."""
import json
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from planeo.security import fixture, new_signer, run, verify

TICKET = "VOTE-18"
ASK = "Can our customer review the Vote release? Preserve a human decision."


class VoteReview(unittest.TestCase):
    def setUp(self):
        self.key = new_signer()

    def review(self, manifest):
        return run(TICKET, ASK, manifest, signer=self.key)

    def test_ready_alone_does_not_identify_a_release(self):
        report = self.review(fixture("missing"))
        self.assertEqual((report["ticket"], report["requirement"]), (TICKET, ASK))
        self.assertEqual(report["crew"], "demo-website")
        self.assertEqual(report["status"], "blocked")
        self.assertEqual({c["id"]: c["status"] for c in report["checks"]},
                         {"readiness": "pass", "image": "missing", "sbom": "missing", "provenance": "missing",
                          "remediation": "mismatch", "tests": "missing", "approval": "missing"})
        self.assertEqual(len(report["gaps"]), 6)
        self.assertIn("CVE-DEMO-001", report["handoffs"][3]["summary"])
        self.assertIn("image", report["handoffs"][2]["summary"])
        self.assertTrue(report["human_hold"])
        self.assertFalse(report["deployed"])
        self.assertTrue(verify(report, self.key.public_key()))

    def test_corrected_claims_still_require_a_human(self):
        manifest = fixture("corrected")
        report = self.review(manifest)
        self.assertEqual(report["status"], "review")
        self.assertEqual(report["gaps"], [])
        self.assertTrue(all(c["status"] == "pass" for c in report["checks"]))
        self.assertIn("human.demo", report["checks"][-1]["evidence"])
        self.assertTrue(report["human_hold"])
        self.assertFalse(report["deployed"])
        manifest["workload"]["ready"] = False
        self.assertTrue(report["manifest"]["workload"]["ready"])
        self.assertTrue(verify(json.loads(json.dumps(report)), self.key.public_key()))

    def test_order_and_dependency_edges(self):
        report = self.review(fixture("corrected"))
        self.assertEqual([(h["role"], h["to"], h["depends_on"]) for h in report["handoffs"]], [
            ("principal", "k8s", []), ("principal", "docker", []), ("k8s", "github", [1]),
            ("docker", "github", [2]), ("github", "principal", [3, 4]),
            ("principal", "de", [5]), ("de", "human", [6])])
        previous = "0" * 64
        for step, (handoff, receipt) in enumerate(zip(report["handoffs"], report["receipts"], strict=True), 1):
            self.assertEqual((receipt["step"], receipt["role"], receipt["previous"]), (step, handoff["role"], previous))
            previous = receipt["digest"]

    def test_other_release_bad_status_or_false_readiness_blocks_review(self):
        other = "sha256:" + "0" * 64
        for part, field, value, check in [
            ("workload", "ready", False, "readiness"), ("workload", "digest", other, "image"),
            ("candidate", "digest", "vote:latest", "image"), ("sbom", "digest", other, "sbom"),
            ("build", "revision", "b" * 40, "provenance"), ("tests", "result", "failed", "tests"),
            ("tests", "digest", other, "tests"), ("remediation", "status", "open", "remediation"),
            ("remediation", "advisory", "unrelated", "remediation"), ("approval", "revision", "b" * 40, "approval"),
            ("approval", "decision", "rejected", "approval"),
        ]:
            with self.subTest(section=part, field=field):
                manifest = fixture("corrected")
                manifest[part][field] = value
                report = self.review(manifest)
                self.assertEqual(report["status"], "blocked")
                self.assertEqual(next(c for c in report["checks"] if c["id"] == check)["status"], "mismatch")

    def test_no_evidence_and_untrusted_fields(self):
        self.assertEqual(len(self.review({})["gaps"]), 7)
        for manifest in [None, {"command": "publish"}, {"workload": {"ready": 1}},
                         {"tests": {"ref": "file:///etc/hosts"}}, {"approval": ["self"]}]:
            with self.subTest(manifest=manifest), self.assertRaises(ValueError):
                self.review(manifest)
        for ticket, requirement in [("", ASK), ("bad ticket", ASK), (TICKET, ""), (TICKET, "\x1b[31m")]:
            with self.assertRaises(ValueError):
                run(ticket, requirement, {})
        with self.assertRaises(ValueError):
            fixture("../untrusted")

    def test_tamper_detection_and_independent_trust(self):
        report = self.review(fixture("corrected"))
        other = self.review(fixture("corrected"))
        self.assertFalse(verify(report, new_signer().public_key()))
        self.assertFalse(verify(report, self.key.public_key(), expected_run_id=other["run_id"]))
        for edit in [
            lambda r: r.update(ticket="VOTE-99"), lambda r: r.update(requirement="Ship it"),
            lambda r: r.update(deployed=True), lambda r: r.update(human_hold=False),
            lambda r: r.update(summary="approved"), lambda r: r.update(extra="unrecorded"),
            lambda r: r["manifest"]["workload"].update(ready=False),
            lambda r: r["checks"][0].update(status="missing"), lambda r: r["handoffs"].reverse(),
            lambda r: r["receipts"].reverse(), lambda r: r["receipts"].pop(),
            lambda r: r["receipts"][0].update(signature="invalid"),
            lambda r: r["receipts"][0].update(previous="f" * 64),
            lambda r: r["receipts"].__setitem__(0, other["receipts"][0]),
        ]:
            changed = deepcopy(report)
            edit(changed)
            self.assertFalse(verify(changed, self.key.public_key()))

    def test_cli_replay_duplicate_key_and_tamper(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            report, trust, manifest = (root / name for name in ("report.json", "trust.json", "input.json"))
            cli = [sys.executable, "-m", "planeo.security"]
            paths = ["--report", report, "--trust", trust]
            review = [*cli, "run", "--ticket", TICKET, "--requirement", ASK, "--manifest", manifest, *paths]
            check = [*cli, "verify", *paths]
            manifest.write_text('{"tests": {}, "tests": {}}')
            self.assertNotEqual(subprocess.run(review, capture_output=True).returncode, 0)
            self.assertFalse(report.exists())
            manifest.write_text(json.dumps(fixture("corrected")))
            subprocess.run(review, check=True, capture_output=True)
            self.assertNotEqual(subprocess.run(review, capture_output=True).returncode, 0)
            self.assertTrue(json.loads(subprocess.check_output(check))["verified"])
            data = json.loads(report.read_text())
            data["deployed"] = True
            report.write_text(json.dumps(data))
            self.assertNotEqual(subprocess.run(check, capture_output=True).returncode, 0)

    def test_bundled_rehearsals_replay(self):
        evidence = Path(__file__).with_name("evidence")
        for case in ("missing", "corrected"):
            report = evidence / f"{case}.json"
            trust = evidence / f"{case}.trust.json"
            result = subprocess.check_output([sys.executable, "-m", "planeo.security", "verify",
                                              "--report", report, "--trust", trust])
            self.assertTrue(json.loads(result)["verified"])
            self.assertEqual(json.loads(report.read_bytes())["manifest"], fixture(case))


if __name__ == "__main__":
    unittest.main()
