"""Summarize synthetic evidence coverage. No network, target access or remediation."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent


def read(name):
    with (BASE / name).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def rollup(rows, org, crew, as_of, days=30):
    entries = {r["id"]: r for r in read("backlog.csv")}
    grouped = defaultdict(list)
    if not org or not crew or days < 0:
        raise ValueError("supply a scope and a nonnegative maximum age")
    for row in rows:
        if row["org"] != org or row["crew"] != crew:
            continue
        age = (as_of - date.fromisoformat(row["date"])).days
        if age < 0 or row["id"] not in entries or row["result"] not in {"gap", "observed"}:
            raise ValueError("unexpected evidence date, capability or outcome")
        if not isinstance(row["source"], str) or not row["source"].strip():
            raise ValueError("missing source reference")
        grouped[row["id"]].append((age, row["result"], row["source"]))
    results = []
    for code, spec in entries.items():
        all_rows = grouped[code]
        recent = [row for row in all_rows if row[0] <= days]
        outcomes = {row[1] for row in recent}
        if len(outcomes) > 1:
            state = "conflict"
        elif outcomes:
            state = next(iter(outcomes))
        else:
            state = "stale" if all_rows else "missing"
        results.append(
            {
                "id": code,
                "capability": spec["planeo_scope"],
                "state": state,
                "reviewer": spec["specialist"],
                "priority": spec["priority"],
                "evidence": sorted({r[2] for r in all_rows}),
                "request": spec["required_evidence"],
            }
        )
    return {
        "org": org,
        "crew": crew,
        "as_of": as_of.isoformat(),
        "max_age_days": days,
        "summary": Counter(r["state"] for r in results),
        "review": results,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observations", type=Path, default=BASE / "observations.json")
    parser.add_argument("--org", required=True)
    parser.add_argument("--crew", required=True)
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    parser.add_argument("--days", type=int, default=30)
    args = parser.parse_args()
    print(
        json.dumps(
            rollup(
                json.loads(args.observations.read_text(encoding="utf8")),
                args.org,
                args.crew,
                args.as_of,
                args.days,
            ),
            indent=2,
        )
    )
