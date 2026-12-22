"""Work out a league table from results."""
from __future__ import annotations

from .models import Match, TableRow


def build_table(matches: list[Match]) -> list[TableRow]:
    """Rank by points, goal difference, then goals scored.

    Leagues that split ties on head-to-head (such as La Liga) and points
    deductions are not covered, because results alone don't show them.
    """
    rows: dict[str, TableRow] = {}
    for match in matches:
        home = rows.setdefault(match.home, TableRow(0, match.home))
        away = rows.setdefault(match.away, TableRow(0, match.away))
        if match.played:
            _add_result(home, match.home_goals, match.away_goals)
            _add_result(away, match.away_goals, match.home_goals)

    table = sorted(
        rows.values(),
        key=lambda r: (-r.points, -r.goal_difference, -r.goals_for, r.team),
    )
    for position, row in enumerate(table, start=1):
        row.position = position
    return table


def _add_result(row: TableRow, scored: int, conceded: int) -> None:
    row.played += 1
    row.goals_for += scored
    row.goals_against += conceded
    if scored > conceded:
        row.won += 1
        row.points += 3
    elif scored == conceded:
        row.drawn += 1
        row.points += 1
    else:
        row.lost += 1
