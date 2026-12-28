"""Local-only test of the cluster adapter and rendered Kubernetes objects."""

import http.client
import json
import secrets
import threading
import unittest

import deploy
import gateway
import legacy


class Cluster(unittest.TestCase):
    def test_stateless_fixture(self):
        key = secrets.token_hex(32)
        with gateway.server("art", key) as server:
            worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
            worker.start()
            try:

                def post(headers):
                    client = http.client.HTTPConnection(*server.server_address, timeout=2)
                    body = legacy.rpc(
                        "tools/call", {"name": "art_read", "arguments": {"subject": "piece-01"}}, 1
                    )
                    client.request(
                        "POST", "/mcp", json.dumps(body), {"Content-Type": "application/json", **headers}
                    )
                    response = client.getresponse()
                    result = response.status, response.read()
                    client.close()
                    return result

                valid = {"X-Planeo-Grant": key}
                self.assertEqual(post({})[0], 403)
                self.assertEqual(post({**valid, "Origin": "https://example.invalid"})[0], 403)
                self.assertEqual(post({**valid, "MCP-Protocol-Version": "bad"})[0], 400)
                status, body = post(valid)
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body)["result"]["structuredContent"]["title"], "Cobalt Garden")
            finally:
                server.shutdown()
                worker.join()

    def test_fixture_model(self):
        body = {
            "messages": [{"role": "user", "content": "check"}],
            "tools": [{"type": "function", "function": {"name": "farm_read"}}],
        }
        result = gateway.completion(body)
        call = result["choices"][0]["message"]["tool_calls"][0]["function"]
        self.assertEqual(call, {"name": "farm_read", "arguments": '{"subject": "cow-01"}'})
        body["messages"].append({"role": "tool", "content": "sensitive"})
        answer = gateway.completion(body)
        self.assertNotIn("sensitive", str(answer))
        self.assertEqual(answer["choices"][0]["finish_reason"], "stop")

    def test_streamed_model(self):
        body = {
            "messages": [{"role": "user", "content": "review"}],
            "stream": True,
            "tools": [{"type": "function", "function": {"name": "art_read"}}],
        }
        with gateway.server("model", None) as server:
            worker = threading.Thread(target=server.handle_request)
            server.timeout = 2
            worker.start()
            conn = http.client.HTTPConnection(*server.server_address, timeout=2)
            try:
                conn.request(
                    "POST", "/v1/chat/completions", json.dumps(body), {"Content-Type": "application/json"}
                )
                response = conn.getresponse()
                self.assertEqual(response.getheader("Content-Type"), "text/event-stream")
                chunks = response.read().decode().strip().split("\n\n")
                self.assertEqual(chunks[-1], "data: [DONE]")
                first, last = (json.loads(s.removeprefix("data: "))["choices"][0] for s in chunks[:-1])
                self.assertEqual(last["finish_reason"], "tool_calls")
                self.assertEqual(first["delta"]["tool_calls"][0]["function"]["name"], "art_read")
            finally:
                conn.close()
                worker.join()

    def test_deployment_contract(self):
        objects = deploy.manifests()
        self.assertEqual(len(objects), 23)
        self.assertNotIn("Secret", [o["kind"] for o in objects])
        refs = {o["metadata"]["name"]: o["spec"] for o in objects if o["kind"] == "AgentTemplate"}
        self.assertEqual(len(refs), 3)
        for name, obj in refs.items():
            tool = obj["tools"][0]["mcp"]
            self.assertEqual(tool["server"]["name"], name)
            self.assertTrue(tool["requireApproval"])
            self.assertEqual(tool["tools"], [name.removeprefix("legacy-") + "_read"])
        for spec in (o["spec"] for o in objects if o["kind"] == "Deployment"):
            pod = spec["template"]["spec"]
            self.assertFalse(pod["automountServiceAccountToken"])
            container = pod["containers"][0]
            self.assertIn("@sha256:", container["image"])
            self.assertTrue(container["securityContext"]["readOnlyRootFilesystem"])
            self.assertFalse(container["securityContext"]["allowPrivilegeEscalation"])


if __name__ == "__main__":
    unittest.main()
