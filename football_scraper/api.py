"""Fetch match data over HTTP with Requests."""
from __future__ import annotations

import logging

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .models import Match

log = logging.getLogger(__name__)

BASE_URL = "https://raw.githubusercontent.com/openfootball/football.json/master"

LEAGUES = {
    "premier-league": "en.1",
    "championship": "en.2",
    "la-liga": "es.1",
    "bundesliga": "de.1",
    "serie-a": "it.1",
    "ligue-1": "fr.1",
}


class DataError(Exception):
    """The source was unreachable or returned something unusable."""


def build_session() -> requests.Session:
    """A session that retries rate limits and server errors with backoff."""
    retry = Retry(
        total=4,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = "football-data-scraper/1.0"
    return session


def parse_score(raw) -> tuple[int | None, int | None]:
    """Return full-time goals.

    The source uses two shapes: {"ft": [2, 1], "ht": [1, 0]} and, for some
    matches, a bare [0, 0]. Matches not played yet have no score.
    """
    full_time = raw.get("ft") if isinstance(raw, dict) else raw
    if not full_time:
        return None, None
    if len(full_time) != 2:
        raise DataError(f"Unexpected score: {raw!r}")
    return int(full_time[0]), int(full_time[1])


def parse_matches(payload: dict) -> list[Match]:
    matches = []
    try:
        for item in payload["matches"]:
            home_goals, away_goals = parse_score(item.get("score"))
            matches.append(
                Match(
                    round=item.get("round", ""),
                    date=item["date"],
                    time=item.get("time", ""),
                    home=item["team1"],
                    away=item["team2"],
                    home_goals=home_goals,
                    away_goals=away_goals,
                )
            )
    except (KeyError, TypeError) as exc:
        raise DataError(f"The source format has changed: {exc!r}") from exc
    return matches


def fetch_matches(
    league: str, season: str, session: requests.Session | None = None
) -> list[Match]:
    """Download one season. `season` looks like "2025-26"."""
    url = f"{BASE_URL}/{season}/{LEAGUES[league]}.json"
    log.info("GET %s", url)
    try:
        response = (session or build_session()).get(url, timeout=15)
        if response.status_code == 404:
            raise DataError(f"No data for {league} {season}")
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise DataError(f"Could not fetch {url}: {exc}") from exc
    return parse_matches(payload)
