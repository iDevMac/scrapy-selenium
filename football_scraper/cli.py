from __future__ import annotations

import argparse
import logging
import re
import sys
from pathlib import Path

from .api import LEAGUES, DataError, fetch_matches
from .export import save_matches, write_csv
from .models import TableRow
from .standings import build_table


def season(value: str) -> str:
    match = re.fullmatch(r"(\d{4})-(\d{2})", value)
    if not match or (int(match[1]) + 1) % 100 != int(match[2]):
        raise argparse.ArgumentTypeError("use the form 2025-26")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="football_scraper", description="Collect football fixtures, results and tables.")
    parser.add_argument("-v", "--verbose", action="store_true", help="show each request")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (
        ("matches", "save fixtures and results to CSV and SQLite"),
        ("table", "calculate the league table and save it to CSV"),
        ("verify", "check the calculated table against Wikipedia, using Selenium"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument("league", choices=sorted(LEAGUES))
        command.add_argument("season", type=season, help="for example 2025-26")
        if name == "verify":
            command.add_argument("--show-browser", action="store_true")
        else:
            command.add_argument("-o", "--output", type=Path, default=Path("output"))
    return parser


def format_table(rows: list[TableRow]) -> str:
    lines = [f"{'#':>2}  {'Team':<30}{'P':>3}{'W':>4}{'D':>4}{'L':>4}{'GD':>5}{'Pts':>5}"]
    for r in rows:
        lines.append(
            f"{r.position:>2}  {r.team:<30}{r.played:>3}{r.won:>4}{r.drawn:>4}"
            f"{r.lost:>4}{r.goal_difference:>+5}{r.points:>5}"
        )
    return "\n".join(lines)


def run(args: argparse.Namespace) -> int:
    matches = fetch_matches(args.league, args.season)
    if not matches:
        raise DataError(f"No matches listed for {args.league} {args.season}")
    stem = f"{args.league}_{args.season}"

    if args.command == "matches":
        write_csv(args.output / f"{stem}_matches.csv", matches)
        save_matches(args.output / "football.db", args.league, args.season, matches)
        played = sum(m.played for m in matches)
        print(f"Saved {len(matches)} matches ({played} played) to {args.output}/")
        return 0

    table = build_table(matches)
    if args.command == "table":
        write_csv(args.output / f"{stem}_table.csv", table)
        print(format_table(table))
        return 0

    from .browser import scrape_table, table_url  # only this command needs Chrome
    from .verify import compare

    published = scrape_table(
        table_url(args.league, args.season), headless=not args.show_browser
    )
    problems = compare(table, published)
    if problems:
        print(f"{len(problems)} difference(s):")
        print("\n".join(f"  {p}" for p in problems))
        return 1
    print(f"All {len(table)} teams match the published table.")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(message)s",
    )
    try:
        return run(args)
    except DataError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
