"""End-to-end stdio and local policy tests. No external processes except Python."""

import json
import sqlite3
import subprocess
import unittest

import legacy


class Tools(unittest.TestCase):
    def test_live_stdio(self):
        for profile in legacy.catalog():
            tenant = profile["tenant"]
            result = legacy.demo(tenant)
            self.assertEqual(result["tools"], [profile["tool"]])
            self.assertEqual(result["row"], legacy.fixtures(tenant)[profile["subject"]])
            self.assertTrue(result["scope_denied"])
        self.assertEqual(legacy.demo("farm", "cow-04")["row"]["name"], "Atlas")
        self.assertEqual(legacy.demo("art", "piece-04")["row"]["title"], "Poppy Study")

    def test_generated_server_and_preinitialize(self):
        launch = legacy.generate("farm", "field-manager", "cow-02")["mcpServers"]["farm_read"]
        request = {"jsonrpc": "2.0", "method": "tools/list", "id": 0}
        proc = subprocess.run(
            [launch["command"], *launch["args"]],
            text=True,
            input=json.dumps(request) + "\n",
            capture_output=True,
            check=True,
            timeout=5,
        )
        self.assertLess(json.loads(proc.stdout)["error"]["code"], 0)
        self.assertEqual(proc.stderr, "")

    def test_operator_allowlist(self):
        for args in [
            ("farm", "curator", "cow-01"),
            ("other", "principal", "cow-01"),
            ("farm", "field-manager", "' or true"),
            ("farm", "field-manager", ""),
        ]:
            with self.assertRaises(ValueError):
                legacy.generate(*args)

    def test_subject_is_sealed(self):
        with legacy.fixture_db() as path:
            with legacy.reader("farm", "field-manager", "cow-01", path) as service:
                self.assertEqual(service.read("farm_read", {"subject": "cow-01"})["name"], "Lua")
                for params in (
                    {"subject": "cow-02"},
                    {"subject": "cow-01", "tenant": "art"},
                    {"subject": "cow-01", "role": "curator"},
                    {"subject": ["cow-01"]},
                    {"subject": "cow-01", "sql": "SELECT 1"},
                    {},
                    None,
                ):
                    with self.assertRaises(PermissionError):
                        service.read("farm_read", params)
                with self.assertRaises(PermissionError):
                    service.read("art_read", {"subject": "cow-01"})
                with self.assertRaises(sqlite3.OperationalError):
                    service.db.execute("DELETE FROM farm")

    def test_no_foreign_or_duplicate_row(self):
        with legacy.fixture_db() as path:
            with sqlite3.connect(path) as db:
                db.execute("UPDATE farm SET tenant='other' WHERE subject='cow-01'")
            with legacy.reader("farm", "field-manager", "cow-01", path) as service:
                with self.assertRaises(PermissionError):
                    service.read("farm_read", {"subject": "cow-01"})
            with sqlite3.connect(path) as db:
                db.execute("INSERT INTO farm SELECT * FROM farm WHERE subject='cow-02'")
            with legacy.reader("farm", "field-manager", "cow-02", path) as service:
                with self.assertRaises(PermissionError):
                    service.read("farm_read", {"subject": "cow-02"})

    def test_external_schema_pin(self):
        with legacy.fixture_db() as path:
            config = legacy.generate("farm", "field-manager", "cow-01", path)
            launch = config["mcpServers"]["farm_read"]
            with sqlite3.connect(path) as db:
                db.execute("DROP VIEW approved_farm")
                db.execute("CREATE VIEW approved_farm AS SELECT * FROM farm WHERE 1=1")
            proc = subprocess.run(
                [launch["command"], *launch["args"]], text=True, input="", capture_output=True, timeout=5
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertNotIn(str(path), proc.stderr)
            with sqlite3.connect(path) as db:
                db.execute("DROP VIEW approved_farm")
                db.execute("CREATE TABLE approved_farm AS SELECT * FROM farm")
            with self.assertRaises(ValueError):
                legacy.generate("farm", "field-manager", "cow-01", path)

    def test_bounded_policy(self):
        # Independently enumerate a finite allowlist model over tenant, role,
        # subject, requested tool and requested subject. Verify actual SQLite results.
        profiles = legacy.catalog()
        with legacy.fixture_db() as path:
            allowed = denied = 0
            for p in profiles:
                absent = p["subject"][:-2] + "99"
                for role in [q["role"] for q in profiles] + ["unknown"]:
                    for selected in [p["subject"], absent]:
                        for tool in [q["tool"] for q in profiles] + ["unknown"]:
                            for requested in [p["subject"], absent]:
                                try:
                                    with legacy.reader(p["tenant"], role, selected, path) as service:
                                        row = service.read(tool, {"subject": requested})
                                except (ValueError, PermissionError):
                                    denied += 1
                                    continue
                                self.assertEqual(
                                    (role, selected, tool, requested),
                                    (p["role"], p["subject"], p["tool"], p["subject"]),
                                )
                                self.assertEqual(list(row), p["columns"])
                                allowed += 1
            self.assertEqual((allowed, denied), (3, 189))


if __name__ == "__main__":
    unittest.main()
