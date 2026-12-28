"""Deterministic workspaces. New roles receive no credentials or authority."""

from pathlib import Path
from uuid import uuid4
from copy import deepcopy
import re
import json
import os
from . import security
from .assurance import coverage
from .connectors import legacy
from .design import write_plan


class Invalid(ValueError):
    pass


def line(v, maxlen=400):
    if not isinstance(v, str) or not v.strip() or len(v) > maxlen or any(c in v for c in "<>\0"):
        raise Invalid("Use short plain text.")
    return " ".join(v.split())


def field(text, name):
    m = re.search(r"\b" + name + r"\s*:\s*([^\n.;]+)", text, re.I)
    return (
        list(dict.fromkeys(line(x, 40) for x in re.split(r",|\band\b", m.group(1)) if x.strip()))[:8]
        if m
        else []
    )


DEFAULTS = {
    "engineering": (
        "Engineering",
        "Interview, Architecture, Implementation, Verification, Release",
        ["Distinguished Engineer", "Principal Engineer", "Kubernetes", "Docker", "GitHub"],
    ),
    "farm": (
        "Farm",
        "Farmhouse, North pasture, South pasture, Weigh station, Corrals, Farm office",
        ["Farm manager", "Herd records", "Weigh station", "Movement lead", "Sales & accounts"],
    ),
    "art": (
        "Studio",
        "Sketch wall, Painting benches, Kiln, Gallery, Orders",
        ["Studio lead", "Sketch artist", "Porcelain artist", "Kiln lead", "Gallery curator"],
    ),
    "custom": (
        "Operations",
        "Intake, Workbench, Review, Dispatch",
        ["Coordinator", "Specialist", "Reviewer"],
    ),
}
MISSIONS = {
    "engineering": [
        "Summarize risks and request a human decision",
        "Break requirements into work and collect evidence",
        "Compare runtime identity with the candidate",
        "Check the SBOM and remediation evidence",
        "Match source, tests and review to the build",
    ],
    "farm": [
        "Review the farm schedule and exception log",
        "Compare the selected animal with herd records",
        "Record a weight check under the farm SOP",
        "Trace changes of pen and pasture",
        "Reconcile approved lots and sales records",
    ],
    "art": [
        "Review commissions and delivery dates",
        "Prepare a motif for review",
        "Track painted pieces and handoffs",
        "Check the studio firing record",
        "Coordinate gallery review and dispatch",
    ],
}


def parse_prompt(text):
    text = line(text, 1200)
    kind = next(
        (
            k
            for k, words in [
                ("farm", r"\b(farm\w*|cows?|bulls?|cattle|herds?|ranch\w*|pastures?)\b"),
                ("art", r"\b(studios?|artists?|porcelain|gallery|painters?|rizko|ceramic\w*)\b"),
                ("engineering", r"\b(software|devops|kubernetes|security|release|devsecops|github)\b"),
            ]
            if re.search(words, re.sub(r"(?i)\b(stations|roles|groups|agents)\s*:[^.;]+", "", text), re.I)
        ),
        "custom",
    )
    mode = (
        "solo"
        if kind != "engineering" and re.search(r"\b(solo|single|one person)\b", text, re.I)
        else "enterprise"
    )
    return dict(
        kind=kind,
        mode=mode,
        groups=field(text, "groups")
        or {
            "farm": ["Field operations", "Commercial office"],
            "art": ["Atelier", "Gallery"],
            "engineering": ["Delivery", "Assurance"],
            "custom": ["Operations"],
        }[kind],
        places=field(text, "stations") or DEFAULTS[kind][1].split(", "),
        people=field(text, "agents") or field(text, "roles") or DEFAULTS[kind][2],
        prompt=text,
    )


def specialist(name, mission, group):
    return dict(id=uuid4().hex[:12], name=line(name, 40), mission=line(mission, 240), group=group, tools=[])


def profile(key, title, text):
    spec = parse_prompt(text)
    kind = spec["kind"]
    roster = []
    people = spec.pop("people")
    if kind == "engineering":
        people = list(dict.fromkeys(DEFAULTS[kind][2] + people))[:12]
    for j, person in enumerate(people):
        generic = f"Handle {person} work and hand exceptions to the lead"
        mission = (
            MISSIONS[kind][DEFAULTS[kind][2].index(person)]
            if kind in MISSIONS and person in DEFAULTS[kind][2]
            else generic
        )
        roster.append(specialist(person, mission, spec["groups"][j * len(spec["groups"]) // len(people)]))
    return dict(
        **spec,
        entries=[],
        id=key,
        title=line(title, 48),
        roster=roster,
        station=0,
        site=0,
        grant=False,
        sample=None,
        subject="",
        status="intake",
        requirement=None,
        design=None,
        approved=False,
        report=None,
        corrected=False,
        activities=[],
        tasks=[],
        history=[],
        discussion=[],
        selected="",
    )


def tasks(p):
    brief = p["requirement"]
    standard = p["kind"] == "engineering"
    roles = (
        ["Principal Engineer", "Kubernetes", "Docker", "GitHub", "Distinguished Engineer"]
        if standard
        else [x["name"] for x in active(p)]
    )
    titles = (
        [
            "Translate release criteria",
            "Match image and workload",
            "Trace component inventory",
            "Check tests and review",
            "Return evidence to owner",
        ]
        if standard
        else [r["mission"] for r in active(p)]
    )
    if standard:
        extras = [x for x in active(p) if x["name"] not in roles]
        roles = [r["name"] for r in extras] + roles
        titles = [r["mission"] for r in extras] + titles
        n = len(extras)

    def dependencies(i):
        if not i:
            return []
        if not standard or i <= n:
            return [f"T-{i}"]
        if i == n + 4:
            return [f"T-{n + 4}"]
        if i == n + 3:
            return [f"T-{n + 2}", f"T-{n + 3}"]
        return [f"T-{n + 1}"]

    return [
        dict(
            id=f"T-{i + 1}",
            owner=role,
            title=titles[i],
            state="ready" if i == 0 else "waiting",
            source=brief["id"],
            depends=dependencies(i),
        )
        for i, role in enumerate(roles)
    ]


def active(p):
    return p["roster"][:1] if p["mode"] == "solo" else p["roster"]


def evidence(p):
    return next((dict(r) for r in legacy.catalog() if r["tenant"] == p["kind"]), None)


def answer(p, q=""):
    r = p["report"]
    if p["design"] and re.search(r"\b(architecture|diagram|pr|plan|change)\b", q, re.I):
        return (
            "I traced "
            + p["requirement"]["id"]
            + " to "
            + str(len(p["tasks"]))
            + " tasks. "
            + (
                "Kubernetes and Docker report to GitHub review before the Principal returns the evidence. "
                if p["kind"] == "engineering"
                else "The handoff starts with " + p["tasks"][0]["owner"] + ". "
            )
            + "Open Architecture for the diagram and acceptance criteria."
        )
    if p["id"] == "vote" and re.search(r"\b(tool|access|grants?|MCP)\b", q, re.I):
        return "The Vote fixture has conflicting tool permissions in RS36. Keep access closed until a tool administrator reconciles both records. Open Security coverage to assign the review."
    if re.search(r"\b(who|staff|crew|roles?)\b", q, re.I):
        return (
            "I have "
            + ", ".join(x["name"] for x in active(p))
            + " assigned. "
            + (
                "The current handoff is with "
                + next(
                    (x["owner"] for x in p["tasks"] if x["state"] in ("ready", "working", "blocked")),
                    "the human reviewer",
                )
                + "."
                if p["tasks"]
                else "I still need a customer request."
            )
        )
    sample = p["sample"]
    if sample and p["kind"] in ("farm", "art"):
        x = sample["row"]
        if p["kind"] == "farm":
            intro = (
                f"{x['name']} is a {x['sex']} in {x['paddock']}. The latest record is {x['weight_kg']} kg."
            )
            if re.search("trait|sire|genetic|compare|herd", q, re.I):
                return f"{intro} Sire on file: {x['sire']}. Recorded trait: {x['trait']}. Compare only like-for-like records with your herd manager."
            return (
                intro
                + " "
                + str(x["action"]).rstrip(".")
                + ". Check the weigh log before moving the animal."
            )
        return f"{x['title']} is at {x['stage']}. The due date is {x['deadline']}. " + (
            "Confirm the next step in your own queue."
            if p["mode"] == "solo"
            else "Ask the studio lead to confirm the handoff before promising the gallery a delivery."
        )
    if r:
        fails = [t for t in r["checks"] if t["status"] != "pass"]
        if fails:
            return f"I would hold Vote. {len(fails)} evidence checks need attention. {fails[0]['evidence']} {fails[0]['action']}"
        return "All seven fixture checks passed. " + (
            "You accepted the rehearsal. No release was deployed."
            if p["status"] == "accepted"
            else "The release owner still needs to review the evidence."
        )
    if p["kind"] == "farm":
        return [
            "I can brief you on the herd and open work. Select an animal to see its record.",
            "Use the north herd ledger to check the recorded weights and ancestry.",
            "Review the south paddock roster before a transfer.",
            "Verify the scale ID and the animal tag before recording a weight.",
            "Record the origin, destination and approving manager for each move.",
            "The office tracks approved lots from traceability through sales and invoices.",
        ][p["station"] % 6]
    if p["kind"] == "art":
        return "Select a piece on the wall to see its recorded stage and due date. " + (
            "Your workspace is private to a single artist in this rehearsal."
            if p["mode"] == "solo"
            else "I can route its next review to the right studio."
        )
    return {
        "intake": "I need the customer’s problem and a testable acceptance condition before I staff this work.",
        "discovery": "I captured the interview. Next I’ll propose the architecture and the dependencies for review.",
        "design": "Please check the proposed design and the owner of each task before work starts.",
        "ready": "The plan is approved. The Principal can start the specialist review.",
        "working": "The crew has an active handoff. Complete the current task to release its dependents.",
        "review": "The team is ready for human review.",
        "accepted": "You accepted this rehearsal. No external action was taken.",
    }.get(p["status"], "Review the open work.")


def requirement_text(p):
    return json.dumps([p["id"], p["requirement"]], sort_keys=True, ensure_ascii=False)


def valid(p, key):
    report = p["report"]
    return bool(
        report
        and report.get("requirement") == requirement_text(p)
        and report.get("ticket") == "VOTE-18"
        and p.get("run_id")
        and security.verify(report, key.public_key(), expected_run_id=p["run_id"])
    )


class Factory:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(exist_ok=True, parents=True, mode=0o700)
        self.path = self.root / "workspaces.json"
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

        key = self.root / "pilot-signing.key"
        if not key.exists():
            with os.fdopen(os.open(key, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600), "wb") as f:
                f.write(Ed25519PrivateKey.generate().private_bytes_raw())
        self.key = Ed25519PrivateKey.from_private_bytes(key.read_bytes())
        self.db = (
            json.loads(self.path.read_text())
            if self.path.exists()
            else dict(
                current="vote",
                rev=0,
                profiles={
                    "vote": profile("vote", "Planeo · Vote", "Software security and release evidence"),
                    "farm": profile(
                        "farm",
                        "FarmFlows · Santa Luz",
                        "A large farm with herds, field operations, sales and accounting",
                    ),
                    "studio": profile(
                        "studio", "Rizko · Atelier", "Porcelain studio for multiple artists and a gallery"
                    ),
                },
            )
        )
        if not self.path.exists():
            self.save()

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            json.dump(self.db, f)
        tmp.replace(self.path)

    def snapshot(self):
        p = deepcopy(self.db["profiles"][self.db["current"]])
        p["roles"] = active(p)
        p["ledger"] = [
            e
            for e in p.pop("entries")
            if p["grant"] and e["subject"] == p["subject"] and e["site"] == p["site"]
        ]
        del p["roster"]
        p.update(
            rev=self.db["rev"],
            profiles=[
                dict(id=x["id"], title=x["title"], kind=x["kind"]) for x in self.db["profiles"].values()
            ],
            connector=evidence(p),
            verified=valid(p, self.key),
            brief=answer(p),
        )
        return p

    def apply(self, op, args):
        old = deepcopy(self.db)
        try:
            return self._apply(op, args)
        except Exception:
            self.db = old
            raise

    def _apply(self, op, args):
        db = self.db
        p = db["profiles"][db["current"]]
        kind = p["kind"]

        def must(cond, msg="Finish the preceding step first."):
            if not cond:
                raise Invalid(msg)

        if op == "read":
            return self.snapshot()
        if op == "switch":
            must(args.get("id") in db["profiles"], "Unknown workspace.")
            db["current"] = args["id"]
            p = db["profiles"][db["current"]]
        elif op == "create":
            must(len(db["profiles"]) < 32, "Workspace limit reached.")
            key = uuid4().hex[:12]
            p = profile(key, args.get("title"), args.get("text"))
            db["profiles"][key] = p
            db["current"] = key
        elif op == "hire":
            must(
                kind == "engineering" and p["id"] == "vote" and p["status"] == "discovery",
                "Capture the Vote interview before hiring.",
            )
            risk = next((r for r in coverage()["review"] if r["id"] == args.get("code")), None)
            must(risk and risk["state"] != "observed", "Choose an unresolved item.")
            return self._apply(
                "assign",
                dict(
                    name=risk["reviewer"] + " " + risk["id"],
                    mission=risk["id"] + " · " + risk["request"],
                    group=p["groups"][-1],
                ),
            )
        elif op == "assign":
            must(p["status"] in ("intake", "discovery"), "Capture a new interview before restaffing.")
            must(len(active(p)) < 12 and p["mode"] != "solo", "Select team mode before hiring.")
            group = args.get("group") or p["groups"][0]
            must(group in p["groups"], "Choose a group in this workspace.")
            role = specialist(args.get("name"), args.get("mission"), group)
            must(
                role["name"].casefold() not in ("root", "admin", "system") and len(role["mission"]) >= 8,
                "Choose a descriptive role and mission.",
            )
            must(
                all(r["name"].casefold() != role["name"].casefold() for r in p["roster"]),
                "Role already assigned.",
            )
            p["roster"].append(role)
        elif op == "mode":
            must(p["status"] in ("intake", "discovery"), "Capture a new interview before restaffing.")
            must(kind != "engineering" and args.get("mode") in ("solo", "enterprise"))
            p.update(mode=args["mode"], sample=None, grant=False, subject="", discussion=[])
        elif op == "site":
            must(kind in ("farm", "art") and args.get("site") in (0, 1, 2))
            must(p["status"] == "intake", "Create a separate workspace for new work at another site.")
            p.update(site=args["site"], subject="", sample=None, grant=False, discussion=[], station=0)
        elif op == "station":
            n = args.get("station")
            must(type(n) == int and 0 <= n < len(p["places"]))
            p.update(station=n, sample=None, subject="")
        elif op == "grant":
            c = evidence(p)
            must(c and args.get("role") == c["role"], "Only the defined connector role can be granted.")
            p["grant"] = True
        elif op == "revoke":
            p.update(grant=False, sample=None, discussion=[], subject="")
        elif op == "lookup":
            must(p["grant"] and evidence(p), "Approve the read-only connector before reading the record.")
            subject = args.get("subject")
            must(
                isinstance(subject, str) and subject in legacy.fixtures(kind),
                "Unknown subject for this workspace.",
            )
            sample = legacy.demo(kind, subject)
            must(
                sample["subject"] == subject and sample["tenant"] == kind and sample["scope_denied"],
                "MCP scope check failed.",
            )
            p.update(sample=sample, subject=subject)
        elif op == "record":
            must(p["sample"] and p["grant"], "Read a record before adding a local note.")
            event = args.get("event")
            must(
                event
                in {
                    "farm": ["Weigh", "SOP", "Move", "Trace lot", "Sale", "Invoice"],
                    "art": ["Brief", "Sketch", "Paint", "Fire", "Exhibit", "Dispatch"],
                }.get(kind, [])
            )
            p["entries"].append(
                dict(
                    site=p["site"],
                    event=event,
                    subject=p["subject"],
                    detail=line(args.get("detail"), 220),
                    step=db["rev"] + 1,
                )
            )
        elif op == "interview":
            req = dict(
                id="REQ-" + str(db["rev"] + 1),
                who=line(args.get("who"), 70),
                problem=line(args.get("text"), 1000),
                accept=line(args.get("accept"), 480),
            )
            if p["requirement"]:
                p["history"].append({k: p[k] for k in ["requirement", "design", "report", "status"]})
            p.update(
                status="discovery",
                requirement=req,
                approved=False,
                report=None,
                design=None,
                tasks=[],
                corrected=False,
            )
        elif op == "design":
            must(p["status"] == "discovery")
            p["tasks"] = tasks(p)
            p.update(design=write_plan(self.root, p), status="design")
        elif op == "approve_design":
            must(p["status"] == "design")
            p.update(status="ready", approved=True)
        elif op == "run":
            must(kind == "engineering" and p["approved"] and p["status"] in ("ready", "blocked"))
            must(all(t["state"] == "done" for t in p["tasks"][:-5]), "Complete the custom handoffs first.")
            report = security.run(
                "VOTE-18",
                requirement_text(p),
                security.fixture("corrected" if p["corrected"] else "missing"),
                signer=self.key,
            )
            must(security.verify(report, self.key.public_key()), "Signature verification failed.")
            p.update(report=report, run_id=report["run_id"], status=report["status"])
            for task, role in zip(p["tasks"][-5:], ["principal", "k8s", "docker", "github", "de"]):
                failed = any(c["role"] == role and c["status"] != "pass" for c in report["checks"])
                task["state"] = (
                    "blocked"
                    if failed
                    else "waiting"
                    if role == "de" and report["status"] == "blocked"
                    else "review"
                    if role == "de"
                    else "done"
                )
        elif op == "remediate":
            must(p["status"] == "blocked")
            p["history"].append(dict(status="blocked", report=p["report"]))
            p.update(corrected=True, report=None, status="ready", tasks=tasks(p))
        elif op == "advance":
            must(p["approved"] and p["status"] in ("ready", "working"))
            i = next(i for i, t in enumerate(p["tasks"]) if t["state"] != "done")
            must(kind != "engineering" or i < len(p["tasks"]) - 5)
            task = p["tasks"][i]
            must(args.get("task") == task["id"], "A dependency is still open.")
            task["state"] = "working" if task["state"] == "ready" else "done"
            p["status"] = "working"
            if task["state"] == "done":
                if i + 1 < len(p["tasks"]):
                    p["tasks"][i + 1]["state"] = "ready"
                else:
                    p["status"] = "review"
                if kind == "engineering" and i + 1 == len(p["tasks"]) - 5:
                    p["status"] = "ready"
        elif op == "signoff":
            must(p["status"] == "review")
            if kind == "engineering":
                must(valid(p, self.key) and p["report"]["status"] == "review")
            p.update(status="accepted")
            for t in p["tasks"]:
                t["state"] = "done"
        elif op == "ask":
            q = line(args.get("text"), 350)
            p["discussion"] = (p["discussion"] + [dict(question=q, answer=answer(p, q))])[-8:]
        else:
            raise Invalid("Unrecognized operation.")
        db["rev"] += 1
        p["activities"] = (p["activities"] + [dict(step=db["rev"], action=op, status=p["status"])])[-40:]
        data = self.snapshot()
        self.save()
        return data
