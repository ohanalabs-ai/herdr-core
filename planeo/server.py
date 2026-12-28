"""Single-operator event bridge. No model calls, external scripts or remote binding."""

import argparse
import json
import os
from pathlib import Path
import secrets
from threading import RLock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import uuid4
from ag_ui import core as c
from ag_ui.encoder import EventEncoder
from .factory import Factory, Invalid
from .assurance import coverage

ROOT = Path(__file__).parent
STATIC = {
    "/": ("web/index.html", "text/html"),
    "/app.js": ("web/app.js", "text/javascript"),
    "/style.css": ("web/style.css", "text/css"),
    "/catalog": ("catalog/gallery.json", "application/json"),
}
for icon in ["farm", "art", "solo", "office"]:
    STATIC["/" + icon + ".svg"] = ("web/" + icon + ".svg", "image/svg+xml")


def events(run, snap, op):
    mid = uuid4().hex
    yield c.RunStartedEvent(thread_id=run.thread_id, run_id=run.run_id)
    yield c.StateSnapshotEvent(snapshot=snap)
    yield c.ActivitySnapshotEvent(
        message_id="view-" + snap["id"],
        activity_type="planeo.view",
        content=dict(
            layout=snap["kind"],
            stations=snap["places"],
            groups=snap["groups"],
            roles=[x["id"] for x in snap["roles"]],
            status=snap["status"],
            mode=snap["mode"],
        ),
    )
    yield c.TextMessageStartEvent(message_id=mid, role="assistant")
    yield c.TextMessageContentEvent(
        message_id=mid, delta=snap["discussion"][-1]["answer"] if op == "ask" else snap["brief"]
    )
    yield c.TextMessageEndEvent(message_id=mid)
    yield c.RunFinishedEvent(thread_id=run.thread_id, run_id=run.run_id)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, body, mime="application/json", code=200):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if self.path == "/diagram":
            self.send_header(
                "Content-Security-Policy",
                "sandbox allow-scripts; default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data: blob:; font-src data:",
            )
        else:
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'",
            )
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def safe(self):
        host = "127.0.0.1:" + str(self.server.server_port)
        return (
            self.headers.get("Host") == host
            and self.headers.get("Origin", "http://" + host) == "http://" + host
        )

    def do_GET(self):
        if not self.safe():
            return self.send({}, code=403)
        if self.path in STATIC:
            name, mime = STATIC[self.path]
            return self.send((ROOT / name).read_bytes(), mime)
        with self.server.lock:
            f = self.server.factory
            snap = f.snapshot()
            if self.path == "/state":
                return self.send(dict(snap, nonce=self.server.nonce))
            if self.path in ("/coverage/vote", "/coverage/boutique") and snap["id"] == "vote":
                return self.send(coverage(self.path.split("/")[-1]))
            if self.path == "/report" and snap["report"]:
                return self.send(snap["report"])
            if snap["design"] and self.path in ("/plan", "/diagram", "/sequence"):
                if self.path == "/diagram" and not snap["design"]["archify"]:
                    return self.send({}, code=404)
                file, mime = {
                    "/plan": ("plan.md", "text/plain"),
                    "/diagram": ("design.html", "text/html"),
                    "/sequence": ("design.json", "application/json"),
                }[self.path]
                target = f.root / snap["id"] / snap["requirement"]["id"] / file
                if target.is_file() and target.resolve().is_relative_to(f.root):
                    return self.send(target.read_bytes(), mime)
        self.send({}, code=404)

    def do_POST(self):
        if self.path != "/ag-ui":
            return self.send({}, code=404)
        if not self.safe() or self.headers.get("X-Planeo") != self.server.nonce:
            return self.send({}, code=403)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 32768 or self.headers.get_content_type() != "application/json":
                return self.send({}, code=400)
            run = c.RunAgentInput.model_validate_json(self.rfile.read(n))
            args = run.forwarded_props or {}
            if not isinstance(args, dict):
                raise Invalid("Invalid action.")
            op = args.get("op", "ask" if run.messages else "read")
            with self.server.lock:
                f = self.server.factory
                if run.thread_id != f.db["current"] or (
                    op != "read" and args.get("rev", f.db["rev"] if op == "ask" else None) != f.db["rev"]
                ):
                    return self.send({"error": "Workspace changed. Reload before continuing."}, code=409)
                if op == "ask" and run.messages:
                    m = run.messages[-1]
                    if m.role != "user":
                        raise Invalid("Expected a user question.")
                    args["text"] = m.content
                snap = f.apply(op, args)
            enc = EventEncoder()
            return self.send(
                "".join(enc.encode(e) for e in events(run, snap, op)).encode(), "text/event-stream"
            )
        except Invalid as e:
            self.send({"error": str(e)}, code=422)
        except (ValueError, TypeError, KeyError, AttributeError):
            self.send({"error": "Invalid action or event data."}, code=400)
        except Exception:
            self.send({"error": "Local operation failed. Verify the setup and refresh."}, code=500)


def serve(home, port):
    s = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    s.factory = Factory(home)
    s.lock = RLock()
    s.nonce = secrets.token_urlsafe(32)
    return s


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.home() / ".local/state/planeo-factory")
    parser.add_argument("--port", type=int, default=43975)
    args = parser.parse_args()
    os.umask(0o077)
    with serve(args.home, args.port) as s:
        print(f"Planeo lab on http://127.0.0.1:{s.server_port}", flush=True)
        try:
            s.serve_forever()
        except KeyboardInterrupt:
            pass
