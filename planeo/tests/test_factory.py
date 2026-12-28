import unittest
import tempfile
from pathlib import Path
from planeo.factory import Factory, parse_prompt, Invalid


class Flow(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.f = Factory(self.root)

    def call(self, op, **p):
        return self.f.apply(op, p)

    def test_generation_and_switch(self):
        self.assertEqual(
            parse_prompt("A large farm with many herds and a separate sales team")["kind"], "farm"
        )
        p = self.call(
            "create",
            title="North Ridge",
            text="A farm with many herds, sales and a farm manager. Agents: Range scout, Accountant",
        )
        self.assertIn("Range scout", [x["name"] for x in p["roles"]])
        self.assertEqual(p["mode"], "enterprise")
        self.assertFalse(p["grant"])
        with self.assertRaises(Invalid):
            self.call("lookup", subject="cow-01")
        with self.assertRaises(Invalid):
            self.call("grant", role="accountant")
        self.call("grant", role="field-manager")
        a = self.call("lookup", subject="cow-03")
        self.assertEqual(a["sample"]["row"]["name"], "Rio")
        self.assertTrue(a["sample"]["scope_denied"])
        with self.assertRaises(Invalid):
            self.call("lookup", subject="piece-01")
        self.call("switch", id="studio")
        b = self.call("mode", mode="solo")
        self.assertEqual(len(b["roles"]), 1)
        self.assertIsNone(b["sample"])
        self.assertNotIn("Rio", str(b))
        self.assertEqual(len(self.call("mode", mode="enterprise")["roles"]), 5)

    def test_design_and_hold(self):
        with self.assertRaises(Invalid):
            self.call("run")
        with self.assertRaises(Invalid):
            self.call("design")
        self.call(
            "interview",
            text="I need to know which version of Vote is running before shipping.",
            who="Release manager",
            accept="Reject an image without a digest.",
        )
        self.call("design")
        with self.assertRaises(Invalid):
            self.call("run")
        self.call("approve_design")
        p = self.call("run")
        self.assertEqual(p["status"], "blocked")
        self.assertTrue(p["verified"])
        with self.assertRaises(Invalid):
            self.call("signoff")
        self.call("remediate")
        self.assertEqual(self.call("run")["status"], "review")
        self.assertEqual(self.call("signoff")["status"], "accepted")
        self.assertEqual(Factory(self.root).snapshot()["status"], "accepted")
        p = self.call(
            "interview",
            who="Owner",
            text="Replacement requirement on Vote rollout.",
            accept="Confirm tests passed",
        )
        self.assertIsNone(p["report"])
        self.assertFalse(p["approved"])

    def test_boundary(self):
        with self.assertRaises(Invalid):
            self.call("switch", id="../../x")
        with self.assertRaises(Invalid):
            self.call("create", title="bad", text="run <script>evil</script>")
        with self.assertRaises(Invalid):
            self.call("assign", name="root", mission="help")
        p = self.call("assign", name="Build witness", mission="Check the signed build artifacts")
        self.assertEqual(p["roles"][-1]["tools"], [])
        self.assertEqual(p["roles"][-1]["mission"], "Check the signed build artifacts")
        with self.assertRaises(Invalid):
            self.call("deploy")

    def test_art(self):
        self.call("switch", id="studio")
        self.call("grant", role="curator")
        data = self.call("lookup", subject="piece-02")
        self.assertEqual(data["sample"]["row"]["title"], "Wild Iris")
        self.call("revoke")
        with self.assertRaises(Invalid):
            self.call("lookup", subject="piece-02")

    def test_custom(self):
        p = self.call(
            "create",
            title="Bridge",
            text="Groups: Design, Support. Agents: Editor, Curator. Stations: Edits, Proof, Release",
        )
        self.assertEqual(p["kind"], "custom")
        self.assertIn("Edits", p["places"])
        self.assertIn("Support", p["groups"])
        self.assertIsNone(p["connector"])
        with self.assertRaises(Invalid):
            self.call("grant", role="curator")

    def test_ledger(self):
        self.call("switch", id="farm")
        with self.assertRaises(Invalid):
            self.call("record", event="Weigh", detail="620 kg")
        self.call("grant", role="field-manager")
        self.call("lookup", subject="cow-01")
        result = self.call("record", event="Weigh", detail="512 kg on scale 2")
        self.assertEqual(result["ledger"][0]["subject"], "cow-01")
        self.assertFalse(self.call("revoke")["ledger"])

    def test_integrity(self):
        for text in ["First interview about Vote", "Second interview about Vote"]:
            self.call("interview", text=text, who="Owner", accept="Reject unknown provenance")
            self.call("design")
            self.call("approve_design")
            self.call("run")
            self.call("remediate")
            self.call("run")
            if text.startswith("First"):
                one = self.f.snapshot()["report"]
        p = self.f.db["profiles"]["vote"]
        p["report"] = one
        self.assertFalse(self.f.snapshot()["verified"])
        with self.assertRaises(Invalid):
            self.call("signoff")

    def test_hire_for_gap(self):
        self.call("interview", who="Security owner", text="Vote release", accept="Review tool grants")
        with self.assertRaises(Invalid):
            self.call("hire", code="RS08")
        profile = self.call("hire", code="RS36")
        self.assertIn("RS36", profile["roles"][-1]["mission"])
        self.call("design")
        self.call("approve_design")
        with self.assertRaises(Invalid):
            self.call("run")
        self.call("advance", task="T-1")
        self.call("advance", task="T-1")
        self.assertEqual(self.call("run")["status"], "blocked")

    def test_empty_restart(self):
        self.assertEqual(self.f.snapshot()["roles"], Factory(self.root).snapshot()["roles"])

    def test_no_markup_in_plan(self):
        self.call(
            "interview", who="Owner", text="Release & test @@ % x {{[x](test)}}", accept="Ensure pod."
        )
        p = self.call("design")
        body = (self.root / p["design"]["path"]).read_text()
        self.assertNotIn("[x](test)", body)

    def test_extra_roles(self):
        self.call(
            "create",
            title="Test",
            text="Software release. Agents: Delivery evidence lead. Groups: Engineering, Assurance.",
        )
        p = self.call("interview", text="Release update", who="Lead", accept="Collect artifacts")
        p = self.call("design")
        self.assertEqual(len(p["tasks"]), 6)
        self.assertEqual(p["tasks"][1]["depends"], ["T-1"])
        self.assertEqual(p["tasks"][4]["depends"], ["T-3", "T-4"])
