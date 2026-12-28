"""Generate a read-only MCP stdio launch profile from a reviewed SQLite view."""

import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile


# Only identifiers in this registry can enter SQL. The operator supplies the
# grant at launch. Subjects are bound values and never SQL fragments.
PROFILES = {
    "farm": ("field-manager", "cow", ("name", "sex", "weight_kg", "paddock", "sire", "trait", "action")),
    "art": ("curator", "piece", ("title", "stage", "deadline")),
    "engineering": ("principal", "service", ("service", "release", "status")),
}
EXAMPLES = {
    "farm": [
        ("Lua", "cow", 512, "North", "Orion", "Calving ease +5", "Confirm the next weight check"),
        ("Iris", "cow", 474, "East", "Cedar", "Maternal index 108", "Review the feed record"),
        ("Rio", "bull", 792, "West", "Atlas Sr", "Growth index 114", "Verify the pedigree record"),
        ("Atlas", "bull", 830, "West", "Orion", "Growth index 112", "Review the weigh-in trend"),
        ("Sol", "cow", 496, "South", "Oak", "Calving ease +6", "Reconcile the paddock log"),
        ("Nina", "cow", 535, "North", "Cedar", "Maternal index 111", "Confirm the new tag"),
    ],
    "art": [
        ("Cobalt Garden", "Proof review", "2027-01-12"),
        ("Wild Iris", "Framing", "2027-01-14"),
        ("Blue Finch", "Photography", "2027-01-16"),
        ("Poppy Study", "Catalog review", "2027-01-18"),
    ],
    "engineering": [("Vote", "vote-rc.3", "Awaiting human review")],
}
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")
LIMIT = 65536


def profile(tenant, subject=None):
    if tenant not in PROFILES:
        raise ValueError("unknown tenant")
    role, prefix, columns = PROFILES[tenant]
    if subject is None:
        subject = prefix + "-01"
    if not isinstance(subject, str) or not re.fullmatch(prefix + "-[0-9]{2,8}", subject):
        raise ValueError("invalid subject")
    return dict(tenant=tenant, role=role, subject=subject, tool=tenant + "_read", columns=list(columns))


def fixtures(tenant):
    p = profile(tenant)
    return {
        f"{PROFILES[tenant][1]}-{i:02d}": dict(zip(p["columns"], row, strict=True))
        for i, row in enumerate(EXAMPLES[tenant], 1)
    }


def catalog():
    return [profile(tenant) for tenant in PROFILES]


@contextmanager
def fixture_db():
    with tempfile.TemporaryDirectory(prefix="planeo-mcp-") as folder:
        path = Path(folder) / "sample.sqlite"
        db = sqlite3.connect(path)
        try:
            for tenant in PROFILES:
                cols = ", ".join(profile(tenant)["columns"])
                db.execute(f"CREATE TABLE {tenant} (tenant TEXT, subject TEXT, {cols}, internal_note TEXT)")
                db.execute(f"CREATE VIEW approved_{tenant} AS SELECT tenant, subject, {cols} FROM {tenant}")
                for subject, row in fixtures(tenant).items():
                    values = (tenant, subject, *row.values(), "internal-only")
                    insert = f"INSERT INTO {tenant} VALUES ({','.join('?' for _ in values)})"
                    db.execute(insert, values)
                    # Same ID in another tenant. A missing tenant filter breaks the tests.
                    db.execute(insert, ("outside", subject, *["outside"] * len(row), "internal-only"))
            db.commit()
        finally:
            db.close()
        yield path


class Tool:
    def __init__(self, p, db):
        self.p = p
        self.db = db
        self.view = "approved_" + p["tenant"]
        required = ["tenant", "subject", *p["columns"]]
        sql = db.execute(
            "SELECT sql FROM main.sqlite_schema WHERE type='view' AND name=?", (self.view,)
        ).fetchone()
        if not sql or [r[1] for r in db.execute(f"PRAGMA main.table_info({self.view})")] != required:
            raise ValueError("view mismatch")
        self.digest = hashlib.sha256(sql[0].encode()).hexdigest()

    def describe(self):
        p = self.p
        return {
            "name": p["tool"],
            "description": "Read the approved record for " + p["subject"],
            "annotations": {"readOnlyHint": True, "openWorldHint": False},
            "inputSchema": {
                "type": "object",
                "required": ["subject"],
                "additionalProperties": False,
                "properties": {"subject": {"type": "string", "enum": [p["subject"]]}},
            },
        }

    def read(self, name, args):
        p = self.p
        if name != p["tool"] or args != {"subject": p["subject"]}:
            raise PermissionError
        cols = ", ".join(p["columns"])
        rows = self.db.execute(
            f"SELECT {cols} FROM main.{self.view} "
            "WHERE tenant COLLATE BINARY = ? AND subject COLLATE BINARY = ? LIMIT 2",
            (p["tenant"], p["subject"]),
        ).fetchall()
        if len(rows) != 1:
            raise PermissionError
        row = dict(zip(p["columns"], rows[0], strict=True))
        for key, value in row.items():
            if key == "weight_kg":
                if type(value) is not int or not 0 < value < 5000:
                    raise PermissionError
            elif not isinstance(value, str) or len(value.encode()) > 1024:
                raise PermissionError
        return row


@contextmanager
def reader(tenant, role, subject, path, digest=None):
    p = profile(tenant, subject)
    if role != p["role"]:
        raise ValueError("role not permitted")
    db = sqlite3.connect(Path(path).resolve(strict=True).as_uri() + "?mode=ro", uri=True, timeout=1)
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("BEGIN")
        tool = Tool(p, db)
        if digest is not None and tool.digest != digest:
            raise ValueError("review the view again")
        yield tool
    finally:
        db.close()


def generate(tenant, role, subject, path=None):
    p = profile(tenant, subject)
    if p["role"] != role:
        raise ValueError("role not permitted")
    args = ["-I", "-B", str(Path(__file__).resolve()), "serve", tenant, role, subject]
    if path is not None:
        with reader(tenant, role, subject, path) as tool:
            args += ["--database", str(Path(path).resolve()), "--digest", tool.digest]
    return {"mcpServers": {p["tool"]: {"command": sys.executable, "args": args}}}


def rpc(method, params=None, rid=None):
    msg = {"jsonrpc": "2.0", "method": method, "params": params or {}}
    if rid is not None:
        msg["id"] = rid
    return msg


class Session:
    def __init__(self, tool):
        self.tool = tool
        self.version = None
        self.ready = False

    def handle(self, raw):
        result = {"jsonrpc": "2.0", "id": None}

        def error(code, message):
            return {**result, "error": {"code": code, "message": message}}

        try:
            msg = json.loads(raw.decode("utf8"))
        except (ValueError, RecursionError):
            return error(-32700, "Parse error")
        if (
            not isinstance(msg, dict)
            or msg.get("jsonrpc") != "2.0"
            or not isinstance(msg.get("method"), str)
            or ("id" in msg and type(msg["id"]) not in (str, int))
        ):
            return error(-32600, "Invalid request")
        method, params = msg["method"], msg.get("params", {})
        if "id" not in msg:
            if method == "notifications/initialized" and self.version:
                self.ready = True
            return None
        result["id"] = msg["id"]
        if not isinstance(params, dict):
            return error(-32602, "Invalid params")
        if method == "initialize" and self.version is None:
            requested = params.get("protocolVersion")
            if not isinstance(requested, str):
                return error(-32602, "Missing protocol version")
            self.version = requested if requested in VERSIONS else VERSIONS[0]
            payload = {
                "protocolVersion": self.version,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "planeo-reviewed-view", "version": "0.1.0"},
            }
        elif method == "ping":
            payload = {}
        elif not self.ready:
            return error(-32002, "Initialize first")
        elif method == "tools/list":
            payload = {"tools": [self.tool.describe()]}
        elif method == "tools/call":
            try:
                if params.keys() - {"name", "arguments", "_meta"}:
                    raise PermissionError
                row = self.tool.read(params.get("name"), params.get("arguments"))
            except (PermissionError, sqlite3.Error):
                payload = {"isError": True, "content": [{"type": "text", "text": "Read denied"}]}
            else:
                payload = {"isError": False, "content": [{"type": "text", "text": json.dumps(row)}]}
                if self.version != "2025-03-26":
                    payload["structuredContent"] = row
        else:
            return error(-32601, "Method not found")
        return {**result, "result": payload}


def serve(tool):
    session = Session(tool)
    while raw := sys.stdin.buffer.readline(LIMIT + 1):
        if len(raw) > LIMIT:
            raise ValueError("frame too large")
        reply = session.handle(raw)
        if reply is not None:
            print(json.dumps(reply), flush=True)


def demo(tenant, subject=None):
    p = profile(tenant, subject)
    launch = generate(tenant, p["role"], p["subject"])["mcpServers"][p["tool"]]
    wrong = p["subject"].split("-")[0] + ("-02" if p["subject"].endswith("-01") else "-01")
    messages = [
        rpc(
            "initialize",
            {
                "protocolVersion": VERSIONS[0],
                "capabilities": {},
                "clientInfo": {"name": "planeo-local", "version": "0.1"},
            },
            1,
        ),
        rpc("notifications/initialized"),
        rpc("tools/list", rid=2),
        rpc("tools/call", {"name": p["tool"], "arguments": {"subject": p["subject"]}}, 3),
        rpc("tools/call", {"name": p["tool"], "arguments": {"subject": wrong}}, 4),
    ]
    proc = subprocess.run(
        [launch["command"], *launch["args"]],
        capture_output=True,
        input="".join(json.dumps(msg) + "\n" for msg in messages),
        text=True,
        check=True,
        timeout=5,
    )
    init, listing, success, denied = [json.loads(line)["result"] for line in proc.stdout.splitlines()]
    if init["protocolVersion"] != VERSIONS[0] or success["isError"]:
        raise ValueError("unavailable fixture")
    return {
        **p,
        "row": success["structuredContent"],
        "tools": [t["name"] for t in listing["tools"]],
        "scope_denied": denied["isError"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("catalog")
    sample = commands.add_parser("demo")
    sample.add_argument("tenant", choices=PROFILES)
    sample.add_argument("subject", nargs="?")
    for action in ["generate", "serve"]:
        cmd = commands.add_parser(action)
        cmd.add_argument("tenant", choices=PROFILES)
        cmd.add_argument("role")
        cmd.add_argument("subject")
        cmd.add_argument("--database", type=Path, help="approved read-only snapshot")
        if action == "serve":
            cmd.add_argument("--digest")
    args = parser.parse_args()
    if args.command == "catalog":
        print(json.dumps(catalog()))
    elif args.command == "demo":
        print(json.dumps(demo(args.tenant, args.subject)))
    elif args.command == "generate":
        print(json.dumps(generate(args.tenant, args.role, args.subject, args.database), indent=2))
    elif args.database is not None:
        if not args.digest:
            raise ValueError("missing digest")
        with reader(args.tenant, args.role, args.subject, args.database, args.digest) as tool:
            serve(tool)
    else:
        if args.digest is not None:
            raise ValueError("unexpected digest")
        with fixture_db() as db, reader(args.tenant, args.role, args.subject, db) as tool:
            serve(tool)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sqlite3.Error, subprocess.SubprocessError):
        sys.exit("Connector unavailable. Review the selected grant and snapshot.")
