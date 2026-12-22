import csv
import sqlite3
from contextlib import closing
from dataclasses import replace

from football_scraper.export import save_matches, write_csv
from football_scraper.models import Match

FIXTURE = Match("Matchday 1", "2025-08-16", "15:00", "A", "B")


def test_csv(tmp_path):
    path = tmp_path / "new" / "matches.csv"
    write_csv(path, [replace(FIXTURE, home_goals=0, away_goals=2)])
    with path.open(encoding="utf-8") as handle:
        [row] = csv.DictReader(handle)
    assert (row["home"], row["home_goals"], row["away_goals"]) == ("A", "0", "2")


def test_rerun_updates_instead_of_duplicating(tmp_path):
    path = tmp_path / "football.db"
    save_matches(path, "premier-league", "2025-26", [FIXTURE])
    save_matches(path, "premier-league", "2025-26", [replace(FIXTURE, home_goals=1, away_goals=1)])
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT home_goals, away_goals FROM matches").fetchall() == [(1, 1)]
