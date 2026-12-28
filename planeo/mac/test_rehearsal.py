"""Run with the pinned lab on sys.path, against its real AG-UI server on an ephemeral port."""
import sys
from unittest.mock import patch
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rehearsal import Desk, setup, check_archive, split
from planeo.server import serve


class TestRehearsal(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        server = serve(self.home, 0)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.desk = Desk(server.server_port)

    def test_first_start_then_resume(self):
        profiles = []
        record = lambda: profiles.append(self.desk.state()["id"])
        setup(self.desk, record)
        self.assertEqual(profiles, ["vote", "farm", "studio", "vote"])
        saved = self.desk.state()
        self.assertEqual(saved["status"], "blocked")
        self.assertTrue(saved["verified"])
        self.assertEqual(sum(x["status"] == "pass" for x in saved["report"]["checks"]), 1)
        setup(self.desk, record)
        self.assertEqual(saved, self.desk.state())
        self.assertEqual(len(profiles), 4)

    def test_never_replace_manual_interview(self):
        self.desk.act("interview", who="Operator", text="Please verify the app build.", accept="Evidence matches")
        saved = self.desk.state()
        setup(self.desk, self.fail)
        self.assertEqual(saved, self.desk.state())

    def test_interrupt_never_approves(self):
        def stop():
            raise RuntimeError("operator interrupted")
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            setup(self.desk, stop)
        self.assertIsNone(self.desk.state()["report"])

    def test_stale_revision(self):
        second = Desk(self.desk.port)
        second.act("switch", id="studio")
        with self.assertRaisesRegex(RuntimeError, "changed"):
            self.desk.act("switch", id="farm")
        self.assertEqual(second.state()["id"], "studio")

    def test_bad_digest(self):
        path = self.home / "sample"
        path.write_bytes(b"invalid")
        with self.assertRaisesRegex(RuntimeError, "SHA-256"):
            check_archive(path, "0" * 64)


class NativeCommands(unittest.TestCase):
    def setUp(self):
        self.panes = [{"terminal": "t3", "pane": "p3"}]
        self.splits = 0
        self.worktrees = ["kube", "kube"]

    def command(self, *args):
        if args == ("herdr-app", "ls"):
            tab = {"name": "Kubernetes", "terminals": self.panes}
            return {"spaces": [{"name": "planeo-vote", "tabs": [tab]}]}
        if args == ("herdr-app", "do", "agent.focus", "--terminal", "t3"):
            return {}
        if args == ("herdr-app", "do", "pane.split", "--direction", "down", "--pane", "p3"):
            self.splits += 1
            self.panes.append({"terminal": "t4", "pane": "p4"})
            return {}
        if args == ("hc", "ls", "--json"):
            return {"terminals": [dict(address=p["terminal"], state="live",
                                       cwd="/worktrees/planeo-vote/" + folder)
                                  for p, folder in zip(self.panes, self.worktrees)]}
        self.fail(f"Unexpected command {args}")

    def test_no_duplicate_split(self):
        with patch("rehearsal.cli", self.command):
            split()
            split()
        self.assertEqual(self.splits, 1)

    def test_reject_unrelated_shell(self):
        self.worktrees[-1] = "another"
        with patch("rehearsal.cli", self.command), patch("time.sleep"):
            with self.assertRaisesRegex(RuntimeError, "Kubernetes split"):
                split()


if __name__ == "__main__":
    unittest.main()
