import json
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from planeo.server import serve


class Transport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        s = serve(tmp.name, 0)
        self.url = "http://127.0.0.1:" + str(s.server_port)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        self.state = json.load(urlopen(self.url + "/state"))

    def post(self, data, origin=None):
        headers = {
            "Content-Type": "application/json",
            "Origin": origin or self.url,
            "X-Planeo": self.state["nonce"],
        }
        return urlopen(Request(self.url + "/ag-ui", data=json.dumps(data).encode(), headers=headers))

    def test_events(self):
        body = dict(
            threadId="vote", runId="test", messages=[dict(id="m", role="user", content="Who is assigned?")]
        )
        stream = self.post(body).read().decode()
        ev = [json.loads(line[6:]) for line in stream.splitlines() if line]
        self.assertEqual(
            [e["type"] for e in ev],
            [
                "RUN_STARTED",
                "STATE_SNAPSHOT",
                "ACTIVITY_SNAPSHOT",
                "TEXT_MESSAGE_START",
                "TEXT_MESSAGE_CONTENT",
                "TEXT_MESSAGE_END",
                "RUN_FINISHED",
            ],
        )
        self.assertIn("Kubernetes", ev[4]["delta"])
        self.assertEqual(ev[2]["content"]["layout"], "engineering")
        body.update(forwardedProps=dict(op="switch", id="studio", rev=0))
        with self.assertRaises(HTTPError) as e:
            self.post(body)
        self.assertEqual(e.exception.code, 409)
        with self.assertRaises(HTTPError) as e:
            self.post(body, "https://example.org")
        self.assertEqual(e.exception.code, 403)
        with self.assertRaises(HTTPError):
            urlopen(self.url + "/pilot-signing.key")

    def test_wrong_workspace(self):
        with self.assertRaises(HTTPError):
            self.post(dict(threadId="farm", runId="test", messages=[]))
