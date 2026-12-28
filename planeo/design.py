"""Export review material. Prompts never supply markup, paths or programs."""

import json
import os
import re
import subprocess
from pathlib import Path


def label(value, limit=90):
    return re.sub(r"[^\w ,.?!-]", " ", value, flags=re.UNICODE).strip()[:limit] or "Review"


def sequence(p):
    req = p["requirement"]
    names = {
        "engineering": ["Customer", "Principal", "Specialists", "Release owner"],
        "farm": ["Manager", "Field lead", "Herd records", "Farm owner"],
        "art": ["Collector", "Studio lead", "Atelier", "Curator"],
    }.get(p["kind"], ["Customer", "Lead", "Crew", "Reviewer"])
    parties = [
        dict(id="p" + str(i), label=name, type=["external", "frontend", "backend", "external"][i])
        for i, name in enumerate(names)
    ]
    first = p["tasks"][0]
    work = [
        (0, 1, req["id"] + "  " + label(req["problem"], 32)),
        (1, 3, "Review design and boundaries"),
        (3, 1, "Confirm the acceptance condition"),
        (1, 2, label(first["title"], 40)),
        (2, 1, "Return records and unresolved gaps"),
        (1, 3, "Request human decision"),
        (3, 0, "Return review outcome"),
    ]
    return dict(
        schema_version=1,
        diagram_type="sequence",
        participants=parties,
        messages=[
            dict(
                y=178 + i * 64,
                label=t,
                variant="return" if i in (2, 4, 6) else "emphasis" if i == 0 else "default",
                **{"from": f"p{a}", "to": f"p{b}"},
            )
            for i, (a, b, t) in enumerate(work)
        ],
        meta=dict(
            title=label(p["title"]) + "  /  " + req["id"],
            output="design.html",
            visual_preset="signal-flow",
            viewBox=[1120, 660],
        ),
    )


def write_plan(root, p):
    r = p["requirement"]
    target = root / p["id"] / r["id"]
    target.mkdir(mode=0o700, parents=True, exist_ok=True)
    d2 = ["direction: down", "owner: Customer {class: person}", "review: Human decision {class: person}"]
    steps = []
    for i, t in enumerate(p["tasks"], 1):
        node = f"unit{i}"
        d2.append(f"{node}: {label(t['owner'])} {{class: [service; new]}}")
        deps = [x.split("-")[1] for x in t["depends"]]
        for src in ["unit" + j for j in deps] or ["owner"]:
            d2.append(src + " -> " + node + ": handoff")
        steps.append(f"{i}. {label(t['title'])}")
        if deps:
            steps.append("   - depends: " + ", ".join(deps))
        steps.append("   - touches: " + node)
    d2.append(f"unit{len(p['tasks'])} -> review: evidence")
    graph = "\n".join(d2)
    plan = (
        f"""# {r["id"]}  /  {label(p["title"])}

> Goal: {label(r["problem"], 500)}

## Decisions
### D1: Who accepts the evidence?
- (recommended) The named customer reviews the check results.
- Defer this work until a reviewer is available.

## Views
### What changes: Specialists return evidence before approval
{label(r["accept"], 400)}
```d2
{graph}
```

## Steps
"""
        + "\n".join(steps)
        + "\n\n## Risks\n- A missing record blocks acceptance. No deployment is permitted.\n"
    )
    (target / "plan.md").write_text(plan)
    (target / "flow.d2").write_text(graph)
    src = target / "design.json"
    src.write_text(json.dumps(sequence(p), indent=2))
    engine = os.getenv("PLANEO_ARCHIFY")
    rendered = False
    if engine and Path(engine).is_absolute():
        try:
            for args in [
                ["validate", "sequence", str(src)],
                ["render", "sequence", str(src), str(target / "design.html")],
            ]:
                subprocess.run(
                    ["node", engine, *args], cwd=target, check=True, timeout=10, capture_output=True
                )
            rendered = (target / "design.html").is_file()
        except (subprocess.SubprocessError, OSError):
            pass
    return dict(path=f"{p['id']}/{r['id']}/plan.md", archify=rendered, diagram=graph)
