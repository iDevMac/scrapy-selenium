"""Scrape a published league table from a web page with Selenium."""
from __future__ import annotations

import logging
import re
from contextlib import contextmanager

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from .api import DataError
from .models import TableRow

log = logging.getLogger(__name__)

WIKIPEDIA_TITLES = {
    "premier-league": "Premier_League",
    "championship": "EFL_Championship",
    "la-liga": "La_Liga",
    "bundesliga": "Bundesliga",
    "serie-a": "Serie_A",
    "ligue-1": "Ligue_1",
}

# Columns are found by their heading, so a reordered table still works.
COLUMNS = {
    "Pos": "position",
    "Pld": "played",
    "W": "won",
    "D": "drawn",
    "L": "lost",
    "GF": "goals_for",
    "GA": "goals_against",
    "Pts": "points",
}


def table_url(league: str, season: str) -> str:
    # Wikipedia titles use an en dash: 2024–25_Premier_League
    return (
        "https://en.wikipedia.org/wiki/"
        f"{season.replace('-', '%E2%80%93')}_{WIKIPEDIA_TITLES[league]}"
    )


@contextmanager
def open_browser(headless: bool = True):
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1280,900")
    driver = webdriver.Chrome(options=options)
    try:
        yield driver
    finally:
        driver.quit()


def scrape_table(url: str, headless: bool = True, timeout: int = 15) -> list[TableRow]:
    log.info("Opening %s", url)
    try:
        with open_browser(headless) as driver:
            driver.get(url)
            return WebDriverWait(driver, timeout).until(_find_league_table)
    except TimeoutException as exc:
        raise DataError(f"No league table appeared on {url} within {timeout}s") from exc
    except WebDriverException as exc:
        raise DataError(f"Browser error on {url}: {exc.msg}") from exc


def _find_league_table(driver) -> list[TableRow]:
    """Return the first league table's rows, or [] so the wait tries again."""
    for table in driver.find_elements(By.CSS_SELECTOR, "table.wikitable"):
        rows = _read_table(table)
        if rows:
            return rows
    return []


def _read_table(table) -> list[TableRow]:
    """Read one table, or return [] if it isn't a league table."""
    lines = table.find_elements(By.CSS_SELECTOR, "tr")
    if not lines:
        return []
    headings = _cell_texts(lines[0])
    if not set(COLUMNS) <= set(headings):
        return []
    team_index = next((i for i, h in enumerate(headings) if h.startswith("Team")), None)
    if team_index is None:
        return []

    rows = []
    for line in lines[1:]:
        cells = _cell_texts(line)
        # The last column can span several rows, so rows may be one cell short.
        if len(cells) < len(headings) - 1:
            continue
        values = {
            field: _to_int(cells[headings.index(heading)])
            for heading, field in COLUMNS.items()
        }
        rows.append(TableRow(team=clean_team(cells[team_index]), **values))
    return rows


def _cell_texts(line) -> list[str]:
    cells = line.find_elements(By.CSS_SELECTOR, "th, td")
    return [(cell.get_attribute("textContent") or "").strip() for cell in cells]


def _to_int(text: str) -> int:
    """Read a number, ignoring footnotes such as "40[a]"."""
    match = re.match(r"\d+", text)
    if not match:
        raise DataError(f"Expected a number in the table, got {text!r}")
    return int(match.group())


def clean_team(text: str) -> str:
    """Drop footnotes and status marks: "Liverpool (C)[a]" -> "Liverpool"."""
    return re.sub(r"\s*(\[[^\]]*\]|\([A-Z, ]+\))", "", text).strip()
