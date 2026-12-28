"""Read-only reuse of Planeo Labs security evidence records, frozen at the review date."""

from datetime import date
import json
from .review import BASE, rollup


def coverage(crew="vote"):
    if crew not in ("vote", "boutique"):
        raise ValueError("Unknown crew")
    return rollup(
        json.loads((BASE / "observations.json").read_text()), "example.invalid", crew, date(2026, 12, 10)
    )
