"""Compare the calculated table with the published one."""
from __future__ import annotations

import re
import unicodedata

from .models import TableRow

FIELDS = ("played", "won", "drawn", "lost", "goals_for", "goals_against", "points")


def team_key(name: str) -> str:
    """Make names comparable: "AFC Bournemouth" and "Bournemouth" match."""
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    text = text.lower().replace("&", " and ")
    words = re.findall(r"[a-z0-9]+", text)
    return " ".join(w for w in words if w not in {"fc", "afc"})


def compare(calculated: list[TableRow], published: list[TableRow]) -> list[str]:
    """Describe every difference. An empty list means the tables agree."""
    ours = {team_key(row.team): row for row in calculated}
    theirs = {team_key(row.team): row for row in published}

    problems = [f"{ours[k].team}: not in the published table" for k in ours.keys() - theirs.keys()]
    problems += [f"{theirs[k].team}: not in the results data" for k in theirs.keys() - ours.keys()]
    for key in ours.keys() & theirs.keys():
        for field in FIELDS:
            a, b = getattr(ours[key], field), getattr(theirs[key], field)
            if a != b:
                problems.append(f"{ours[key].team}: {field} calculated {a}, published {b}")
    return sorted(problems)
