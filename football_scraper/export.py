"""Save matches and tables to CSV and SQLite."""
from __future__ import annotations

import csv
import sqlite3
from contextlib import closing
from dataclasses import asdict
from pathlib import Path

from .models import Match, TableRow


def write_csv(path: Path, records: list[Match] | list[TableRow]) -> None:
    if not records:
        raise ValueError("Nothing to write")
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [asdict(record) for record in records]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def save_matches(path: Path, league: str, season: str, matches: list[Match]) -> None:
    """Insert matches, updating any already saved, so reruns never duplicate."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS matches (
                league TEXT, season TEXT, round TEXT, date TEXT, time TEXT,
                home TEXT, away TEXT, home_goals INTEGER, away_goals INTEGER,
                PRIMARY KEY (league, season, home, away)
            )"""
        )
        db.executemany(
            """INSERT INTO matches VALUES
                (:league, :season, :round, :date, :time,
                 :home, :away, :home_goals, :away_goals)
               ON CONFLICT (league, season, home, away) DO UPDATE SET
                round = excluded.round, date = excluded.date, time = excluded.time,
                home_goals = excluded.home_goals, away_goals = excluded.away_goals""",
            [{"league": league, "season": season, **asdict(m)} for m in matches],
        )
