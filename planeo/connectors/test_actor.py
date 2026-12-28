import json
import unittest
import actor


class Actor(unittest.TestCase):
    def test_template(self):
        image = "registry.example.invalid/planeo/connector@sha256:" + "b" * 64
        plan = actor.template("farm", "field-manager", "cow-03", image, "a" * 64)
        self.assertEqual(
            plan["workerSelector"]["matchLabels"]["kagent.dev/worker-pool-name"], "kagent-default"
        )
        self.assertIn("cow-03", plan["containers"][0]["args"])
        self.assertNotIn("a" * 64, json.dumps(plan))
        for args in [
            ("farm", "curator", "cow-03", image),
            ("art", "curator", "cow-03", image),
            ("farm", "field-manager", "cow-99", image),
            ("farm", "field-manager", "cow-01", "latest"),
        ]:
            with self.assertRaises(ValueError):
                actor.template(*args, "a" * 64)
