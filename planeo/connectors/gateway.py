"""Fixture-only stateless MCP adapter and deterministic Chat Completions responder."""

from contextlib import contextmanager
import hmac
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import re
import sys

import legacy


def completion(body):
    # Emit a single synthetic tool request. Never copy the prompt or tool result.
    previous = [m.get("role") for m in body.get("messages", []) if m.get("role") in ("user", "tool")]
    available = [t.get("function", {}).get("name") for t in body.get("tools", [])]
    choices = [
        (name, p)
        for p in legacy.catalog()
        for name in available
        if isinstance(name, str) and name.endswith(p["tool"])
    ]
    message = {"role": "assistant"}
    finish = "stop"
    if previous and previous[-1] == "tool":
        message["content"] = "Synthetic model received a tool response. Review the result separately."
    elif len(choices) == 1:
        name, p = choices[0]
        function = {"name": name, "arguments": json.dumps({"subject": p["subject"]})}
        message["tool_calls"] = [{"id": "call_fixture", "type": "function", "function": function}]
        finish = "tool_calls"
    else:
        message["content"] = "No unique approved fixture tool was supplied."
    return {
        "id": "chatcmpl-fixture",
        "object": "chat.completion",
        "created": 1760313600,
        "model": "gpt-4.1-mini",
        "choices": [{"index": 0, "message": message, "finish_reason": finish}],
    }


def stream(result):
    choice = result["choices"][0]
    message = choice["message"]
    if "tool_calls" in message:
        message["tool_calls"][0]["index"] = 0
    parts = []
    for delta, finish in [(message, None), ({}, choice["finish_reason"])]:
        item = {
            **result,
            "object": "chat.completion.chunk",
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
        }
        parts.append("data: " + json.dumps(item) + "\n\n")
    return ("".join(parts) + "data: [DONE]\n\n").encode()


class Handler(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, *args):
        pass  # No request logging or header reflection.

    def reply(self, status, data=b"", mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if status == 405:
            self.send_header("Allow", "POST")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.command == "GET" and self.path == "/readyz" and self.server.actor:
            return self.reply(200, b"{}")
        self.reply(405)

    do_DELETE = do_GET

    def do_POST(self):
        tenant = self.server.tenant
        model = tenant == "model"
        if self.path != ("/v1/chat/completions" if model else "/mcp"):
            return self.reply(404)
        if self.headers.get_all("Host") != [self.server.expected_host] or "Origin" in self.headers:
            return self.reply(403)
        if not model:
            keys = self.headers.get_all("X-Planeo-Grant", [])
            if len(keys) != 1 or not hmac.compare_digest(
                hashlib.sha256(keys[0].encode()).hexdigest(), self.server.digest
            ):
                return self.reply(403)
        sizes = self.headers.get_all("Content-Length", [])
        if (
            "Transfer-Encoding" in self.headers
            or len(sizes) != 1
            or not re.fullmatch("[0-9]{1,6}", sizes[0])
            or not 0 < int(sizes[0]) <= legacy.LIMIT
            or self.headers.get_content_type() != "application/json"
        ):
            return self.reply(400)
        raw = self.rfile.read(int(sizes[0]))
        if model:
            try:
                body = json.loads(raw)
                result = completion(body)
                if body.get("stream"):
                    return self.reply(200, stream(result), "text/event-stream")
                return self.reply(200, json.dumps(result).encode())
            except (ValueError, AttributeError, TypeError, RecursionError):
                return self.reply(400)
        version = self.headers.get("MCP-Protocol-Version", "2025-06-18")
        if version not in legacy.VERSIONS:
            return self.reply(400)
        p = legacy.profile(tenant, self.server.subject)
        with legacy.reader(tenant, p["role"], p["subject"], self.server.path) as tool:
            # Stateless HTTP has no session identifier. Revalidate the fixed grant
            # at every POST, independently of an initialize from another client.
            session = legacy.Session(tool)
            session.ready = True
            reply = session.handle(raw)
            if version == "2025-03-26" and reply:
                reply.get("result", {}).pop("structuredContent", None)
        if reply is None:
            return self.reply(202)
        return self.reply(200, json.dumps(reply).encode())


@contextmanager
def server(tenant, key, cluster=False, *, subject=None, actor_digest=None):
    if tenant != "model":
        legacy.profile(tenant, subject)
        if not re.fullmatch("[0-9a-f]{64}", actor_digest or key or ""):
            raise ValueError("missing lab grant")
    bind = ("0.0.0.0", 8080) if cluster else ("127.0.0.1", 0)
    with HTTPServer(bind, Handler) as http, legacy.fixture_db() as path:
        http.tenant, http.subject, http.path = tenant, subject, path
        http.actor = bool(actor_digest)
        http.digest = actor_digest or hashlib.sha256((key or "").encode()).hexdigest()
        http.expected_host = (
            f"legacy-{tenant}.kagent.svc.cluster.local:8080" if cluster else f"127.0.0.1:{http.server_port}"
        )
        if cluster and actor_digest:
            http.expected_host = "127.0.0.1:18947"
        yield http


if __name__ == "__main__":
    if len(sys.argv) != 2 or "KUBERNETES_SERVICE_HOST" not in os.environ:
        sys.exit("Use the local stdio server outside the disposable cluster.")
    with server(sys.argv[1], os.getenv("LAB_GRANT"), cluster=True) as http:
        http.serve_forever()
