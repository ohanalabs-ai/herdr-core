"""Create named Herdr tabs for local role monitors, each in a disposable worktree."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.request import urlopen

BASE = "http://127.0.0.1:43975"


def state():
    with urlopen(BASE + "/state", timeout=4) as response:
        return json.load(response)


def app(*argv):
    return json.loads(subprocess.check_output(["herdr-app", *argv], timeout=15))


def safe(s):
    return "".join(c for c in str(s) if c.isprintable())


def monitor(profile, rid):
    last = None
    while True:
        try:
            s = state()
            r = next((r for r in s["roles"] if r["id"] == rid and s["id"] == profile), None)
        except (OSError, ValueError):
            r = None
        rev = s["rev"] if r else -1
        if rev != last:
            last = rev
            print("\033[2J\033[H\033[1;38;5;115mPLANEO   /   WORKTREE MONITOR\033[0m\n")
            status = "idle"
            if r:
                print(safe(s["title"]), "   /   ", safe(r["name"]), "\n")
                print(safe(r["mission"]), "\n")
                t = next((t for t in s["tasks"] if t["owner"] == r["name"]), None)
                if t:
                    print(t["source"], " → ", t["id"], "  ", safe(t["title"]), "  /  ", t["state"].upper())
                    if t["state"] in ["blocked", "working", "done"]:
                        status = t["state"]
                    if t["state"] == "review":
                        status = "blocked"
                if s["report"]:
                    role = {"Kubernetes": "k8s", "Docker": "docker", "GitHub": "github"}.get(r["name"])
                    for c in s["report"]["checks"]:
                        if role and role != c["role"]:
                            continue
                        print(
                            "\n" + ("  PASS  " if c["status"] == "pass" else "  HOLD  ") + safe(c["title"])
                        )
                        if c["status"] != "pass":
                            print("        " + safe(c["action"]))
                elif s["sample"]:
                    print("\nA scoped record is open in the operator view.")
                print(
                    "\n\033[38;5;109mSynthetic task signals  /  No model attached  /  Ctrl-C exits\033[0m"
                )
            else:
                print("Inactive workspace or server offline. This tab stays bound to its original role.")
            print("\033]7501;state=" + status + ":app=planeo-fixture\033\\", end="", flush=True)
        time.sleep(1.5)


def git(path, *args):
    subprocess.run(
        [
            "git",
            "-C",
            str(path),
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "commit.gpgSign=false",
            "-c",
            "user.name=Planeo Fixture",
            "-c",
            "user.email=lab@example.invalid",
            *args,
        ],
        check=True,
    )


def disposable_home():
    home = Path(os.environ["HERDR_APP_HOME"])
    if not (home / "planeo-lab.json").is_file() or not os.getenv("HC_SESSION", "").startswith("pf-"):
        raise SystemExit("Use the disposable lab profile and a separate pf-* HC_SESSION.")
    return home


def open_plan():
    home = disposable_home()
    if "architect" not in json.loads((home / "planeo-lab.json").read_text())["extras"]:
        raise SystemExit("This private profile needs the optional Architect mod.")
    s = state()
    if not s["design"]:
        raise SystemExit("Draft a design first.")
    name = "planeo-" + s["id"]
    space = next(
        (a for a in app("ls")["spaces"] if a["name"] == name and a["active"] and not a.get("machine")), None
    )
    if not space:
        raise SystemExit("Select and provision the matching local crew first.")
    owner = "Principal Engineer" if s["kind"] == "engineering" else s["roles"][0]["name"]
    tab = next(t for t in space["tabs"] if t["name"] == owner)
    terminal = tab["terminals"][0]["terminal"]
    rid = next(r["id"] for r in s["roles"] if r["name"] == owner)
    root = home / "worktrees" / name / rid
    path = root / ".architect" / (s["requirement"]["id"] + ".md")
    if not path.resolve().is_relative_to(home.resolve() / "worktrees") or not (root / ".git").is_file():
        raise SystemExit("Use the lab worktree only.")
    path.parent.mkdir(mode=0o700, exist_ok=True)
    with urlopen(BASE + "/plan", timeout=5) as r:
        plan = r.read()
    if not plan.startswith(("# " + s["requirement"]["id"] + " ").encode()) or state()["rev"] != s["rev"]:
        raise SystemExit("Plan changed during export. Retry.")
    if not path.exists():
        with path.open("xb") as f:
            f.write(plan)
    if path.read_bytes() != plan:
        raise SystemExit("A different plan already exists here.")
    checker = home / "mods/architect/bin/architect.mjs"
    subprocess.run(["node", str(checker), "check", str(path)], check=True)
    app("do", "agent.focus", "--terminal", terminal)
    print(
        app(
            "do",
            "pane.split",
            "--direction",
            "right",
            "--mod",
            "architect",
            "--props",
            json.dumps(dict(cwd=str(root), terminal=terminal, plan=str(path))),
        )
    )
    app("do", "pane.zoom")


def provision():
    home = disposable_home()
    s = state()
    name = "planeo-" + s["id"]
    if not re.fullmatch(r"planeo-[a-z0-9]+", name):
        raise ValueError("Invalid profile ID")
    existing = app("ls")["spaces"]
    if any(space.get("machine") or not space["name"].startswith("planeo-") for space in existing):
        raise SystemExit("Only use a dedicated local lab instance.")
    match = next((a for a in existing if a["name"] == name), None)
    root = home / "worktrees" / name
    repo = root / "project"
    if not match:
        repo.mkdir(parents=True)
        git(repo, "init", "-q")
        (repo / "README.md").write_text("Disposable Planeo role worktrees. Synthetic inputs only.\n")
        git(repo, "add", "README.md")
        git(repo, "commit", "-qm", "chore: seed rehearsal")
        result = app("do", "space.new", json.dumps(dict(name=name, folder=str(repo), tab="Human review")))
        match = next(a for a in app("ls")["spaces"] if a["name"] == name)
        print("Reviewer", result.get("terminal"))
    app("do", "space.select", json.dumps(dict(id=match["id"])))
    for role in s["roles"]:
        if not re.fullmatch(r"[0-9a-f]{12}", role["id"]):
            raise ValueError("Invalid role ID")
        folder = root / role["id"]
        label = safe(role["name"])
        if any(t["name"] == label for t in match["tabs"]):
            continue
        if not folder.exists():
            git(repo, "worktree", "add", "-q", "--detach", str(folder), "HEAD")
        argv = [sys.executable, str(Path(__file__).resolve()), "--monitor", s["id"], role["id"]]
        tab = app(
            "do",
            "tab.new",
            json.dumps(dict(space=match["id"], name=label, folder=str(folder), focus=False, argv=argv)),
        )
        print(label, tab.get("terminal"))
    app("do", "layout.switch", "--name", "planeo-factory")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument("--provision", action="store_true")
    g.add_argument("--plan", action="store_true")
    g.add_argument("--monitor", nargs=2)
    a = parser.parse_args()
    if a.monitor:
        monitor(*a.monitor)
    elif a.plan:
        open_plan()
    else:
        provision()
