"""Operator bootstrap for the pinned, synthetic Planeo Herdr rehearsal."""
import argparse
import fcntl
import hashlib
import json
import os
import platform
import shutil
import subprocess as sp
import sys
import tempfile
import time
import uuid
import zipfile
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request

HERE = Path(__file__).resolve().parent
LAB = Path.home() / ".pf269c1"
REV = "269c1d45a418a1ef3f03b3c00df88aeaa0c31f94"
SOURCE = "Planeo-Herdr-Factory.zip"
FILES = {
    SOURCE: (
        "https://raw.githubusercontent.com/ohanalabs-ai/herdr-core/4c5870119847c78a3c04a0ff149ec676e7d24fc1/" + SOURCE,
        "8cadb1beee7bb738e51791c5520da3eb5d0c45a9894c23cc245e1d9e7ca32e20",
    ),
    "app.tgz": (
        "https://releases.herdr.dev/app/0.1.21/herdr-app-macos-aarch64.tar.gz",
        "059211c15036c5c71ae5c8dd6b7f628c787d60cfd1d189314f50c88d6a2345dc",
    ),
    "core.tgz": (
        "https://releases.herdr.dev/core/0.1.23/herdr-core-macos-aarch64.tar.gz",
        "42627cb9328d181b80aaa82f64e4f404fd7df12f9f8c723269d7208d5ea76d09",
    ),
}


def check_archive(path, expected):
    if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise RuntimeError(f"SHA-256 check failed for {path}")


def archives():
    result = {}
    for name, (url, digest) in FILES.items():
        path = HERE / name if (HERE / name).is_file() else LAB / name
        if not path.exists():
            print(f"Fetching {name} ...", flush=True)
            with tempfile.TemporaryDirectory(dir=LAB) as tmp:
                part = Path(tmp) / name
                sp.run(["curl", "-q", "-fsSL", "--proto", "=https", "--retry", "2",
                        "--max-time", "240", "-o", part, url], check=True)
                check_archive(part, digest)
                part.rename(path)
        check_archive(path, digest)
        result[name] = path
        print(f"Verified {name}")
    with zipfile.ZipFile(result[SOURCE]) as z:
        if z.comment != REV.encode() or z.testzip():
            raise RuntimeError("Unexpected Git archive")
    return result


class Desk:
    def __init__(self, port=43975):
        self.port = port
        self.url = f"http://127.0.0.1:{port}/"
        self.local = build_opener(ProxyHandler({}))
        self.rev = self.state()["rev"]

    def state(self):
        with self.local.open(self.url + "state", timeout=4) as res:
            return json.load(res)

    def act(self, op, **kwargs):
        s = self.state()
        if self.rev != s["rev"]:
            raise RuntimeError("Workspace changed. Continue manually.")
        body = dict(messages=[], threadId=s["id"], runId=str(uuid.uuid4()),
                    forwardedProps=dict(op=op, rev=self.rev, **kwargs))
        req = Request(self.url + "ag-ui", json.dumps(body).encode(),
                      {"Content-Type": "application/json", "X-Planeo": s["nonce"]})
        with self.local.open(req, timeout=30) as res:
            if b"RUN_FINISHED" not in res.read():
                raise RuntimeError(f"Missing completion for {op}")
        self.rev += 1


def setup(desk, crew):
    if desk.rev != 0:
        print("Resuming existing work. No fixture changes.")
        return False
    crew()
    for profile, role, subject in (("farm", "field-manager", "cow-03"), ("studio", "curator", "piece-02")):
        desk.act("switch", id=profile)
        desk.act("grant", role=role)
        desk.act("lookup", subject=subject)
        crew()
    desk.act("switch", id="vote")
    crew()
    desk.act("interview", who="Release manager",
             text="Vote looks healthy. Can we prove this is the build we reviewed?",
             accept="Require runtime, SBOM, provenance, remediation, test and PR evidence.")
    for op in ("design", "approve_design", "run"):
        desk.act(op)
    s = desk.state()
    if s["rev"] != desk.rev or s["status"] != "blocked" or not s["verified"]:
        raise RuntimeError("Check the Vote rehearsal in Evidence.")
    print("Synthetic design approved. Release remains blocked for human review.")
    return True


def unpack(files):
    root = LAB / "Planeo-Herdr-Factory"
    with zipfile.ZipFile(files[SOURCE]) as z:
        if not root.exists():
            with tempfile.TemporaryDirectory(dir=LAB) as tmp:
                z.extractall(tmp)
                (Path(tmp) / root.name).rename(root)
        for entry in z.infolist():
            path = LAB / entry.filename
            if path.is_symlink() or not path.resolve().is_relative_to(LAB.resolve()):
                raise RuntimeError(f"Unsafe location {path}")
            if not entry.is_dir() and path.read_bytes() != z.read(entry):
                raise RuntimeError(f"Local changes detected in {path}. Use a separate folder for edits.")
    return root


def native(files):
    for name, bundle, binary, aliases in [
        ("app.tgz", "Herdr.app", "Herdr", ["herdr-app"]),
        ("core.tgz", "Herdr Core.app", "herdr-core", ["hc", "herdr-core"]),
    ]:
        target = LAB / bundle
        if not target.exists():
            with tempfile.TemporaryDirectory(dir=LAB) as tmp:
                sp.run(["tar", "-xzf", files[name], "-C", tmp], check=True)
                (Path(tmp) / bundle).rename(target)
        sp.run(["codesign", "--verify", "--deep", "--strict", target], check=True)
        exe = target / "Contents/MacOS" / binary
        for alias in aliases:
            link = LAB / "bin" / alias
            if link.is_symlink() and link.readlink() == exe:
                continue
            link.symlink_to(exe)
        sp.run([exe, "--version"], check=True)


def cli(*args):
    # Match planeo/desktop.sh, including the isolated App control socket.
    home = LAB / "desktop"
    env = dict(PATH=os.environ["PATH"], HOME=str(home), HC_SESSION="pf-desktop",
               HERDR_APP_HOME=str(home / ".config/herdr-app"), HERDR_APP_NO_UPDATE="1",
               XDG_RUNTIME_DIR=str(home / "run"), XDG_STATE_HOME=str(home / ".local/state"),
               SHELL="/bin/bash", LANG="en_US.UTF-8")
    result = sp.check_output(args, timeout=20, env=env, stderr=sp.PIPE)
    return json.loads(result)


def split():
    def tabs():
        spaces = cli("herdr-app", "ls")["spaces"]
        vote = next(s for s in spaces if s["name"] == "planeo-vote" and not s.get("machine"))
        return next(t["terminals"] for t in vote["tabs"] if t["name"] == "Kubernetes")

    pane = tabs()[0]
    cli("herdr-app", "do", "agent.focus", "--terminal", pane["terminal"])
    if len(tabs()) == 1:
        cli("herdr-app", "do", "pane.split", "--direction", "down", "--pane", pane["pane"])
    for _ in range(30):
        ids = {p["terminal"] for p in tabs()}
        rows = [r for r in cli("hc", "ls", "--json")["terminals"] if r["address"] in ids]
        if len(rows) == 2 and all(r["state"] == "live" for r in rows):
            roots = {r.get("cwd") for r in rows}
            if len(roots) == 1 and None not in roots and "/worktrees/planeo-vote/" in rows[0]["cwd"]:
                print("Verified two live terminals in", rows[0]["cwd"])
                return
        time.sleep(0.3)
    raise RuntimeError("Could not confirm the Kubernetes split. Review the two panes.")


def desktop(desk, root):
    def run(*args):
        sp.run(["bash", "planeo/desktop.sh", *args], cwd=root, check=True)

    if not (LAB / "desktop/.config/herdr-app/planeo-lab.json").exists():
        run("init")
    with (LAB / "app.log").open("ab") as log:
        sp.run(["bash", "planeo/desktop.sh", "check"], cwd=root, stdout=log, stderr=log, check=True)
        sp.Popen(["bash", "planeo/desktop.sh", "open"], cwd=root, stdin=sp.DEVNULL,
                 stdout=log, stderr=log, start_new_session=True)
    print("Dismiss the welcome card if it appears. Waiting for Herdr ...")
    for _ in range(90):
        try:
            cli("herdr-app", "status")
            break
        except sp.CalledProcessError:
            time.sleep(1)
    else:
        raise RuntimeError(f"Herdr did not respond. See {LAB / 'app.log'}")
    if setup(desk, lambda: run("crew")):
        split()
    else:
        run("crew")
    run("status")
    sp.run(["/usr/bin/open", desk.url + "#home"], check=True)


def foreground(root):
    import threading
    sys.path.insert(0, str(root))
    from planeo.server import serve
    from errno import EADDRINUSE
    try:
        server = serve(LAB / "state", 43975)
    except OSError as exc:
        if exc.errno == EADDRINUSE:
            raise RuntimeError("Port 43975 is occupied. No connection attempted. Check the original terminal.") from exc
        raise
    with server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            desk = Desk()
            desktop(desk, root)
            print(f"Keep this terminal open for {desk.url}  Ctrl+C stops the companion.")
            while thread.is_alive():
                thread.join(2)
        except KeyboardInterrupt:
            print("Stopping the companion. Close lab tabs in Herdr when finished.")
        finally:
            server.shutdown()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--verify-only", action="store_true", help="check downloads without executing them")
    modes.add_argument("--test", action="store_true", help="run lab and bootstrap tests without a window")
    args = parser.parse_args()
    if not (args.verify_only or args.test) and (sys.platform, platform.machine()) != ("darwin", "arm64"):
        raise RuntimeError("Use an Apple Silicon Mac for the desktop. Tests also work on Linux.")
    os.umask(0o077)
    LAB.mkdir(mode=0o700, exist_ok=True)
    if LAB.is_symlink() or LAB.stat().st_uid != os.getuid() or LAB.stat().st_mode & 0o077:
        raise RuntimeError(f"Expected an owner-only directory at {LAB}")
    with (LAB / "launch.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Already active. Check the original Planeo terminal.") from None
        files = archives()
        if args.verify_only:
            return
        root = unpack(files)
        os.environ["PLANEO_LAB_HOME"] = str(LAB)
        (LAB / "bin").mkdir(exist_ok=True)
        py = LAB / "venv/bin/python"
        if not py.is_file():
            sp.run([sys.executable, "-I", "-m", "venv", LAB / "venv"], check=True)
        os.environ["PATH"] = f"{LAB}/bin:{py.parent}:" + os.environ["PATH"]
        sp.run([py, "-I", "-m", "pip", "install", "--disable-pip-version-check",
                "--only-binary=:all:", "-r", root / "planeo/requirements.txt"], check=True)
        if args.test:
            sp.run(["bash", "planeo/test.sh"], cwd=root, check=True)
            sp.run([py, "-B", HERE / "test_rehearsal.py", "-v"], cwd=root,
                   env=dict(os.environ, PYTHONPATH=str(root)), check=True)
            return
        sp.run(["git", "--version"], check=True)
        native(files)
        # Re-exec the verified bootstrap under the lab interpreter, retaining the lock.
        os.set_inheritable(lock.fileno(), True)
        os.execv(py, [str(py), "-I", "-B", "-u", "-c",
                 "import sys;sys.path.insert(0,sys.argv[1]);import rehearsal as r;r.foreground(r.Path(sys.argv[2]))",
                 str(HERE), str(root)])


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, sp.SubprocessError) as error:
        sys.exit(f"Stopped. {error}")
