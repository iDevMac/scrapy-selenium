"""Runs a real headless Chrome against a saved page, so no network is needed."""
from pathlib import Path

import pytest
from selenium.common.exceptions import WebDriverException

from football_scraper.api import DataError
from football_scraper.browser import clean_team, open_browser, scrape_table, table_url

PAGE = Path(__file__).parent / "fixtures" / "table.html"


@pytest.fixture(scope="module")
def chrome():
    try:
        with open_browser():
            pass
    except WebDriverException:
        pytest.skip("Chrome is not available")


def test_url_uses_en_dash():
    assert table_url("premier-league", "2024-25").endswith("/2024%E2%80%9325_Premier_League")


def test_clean_team():
    assert clean_team("Liverpool (C)[a]") == "Liverpool"
    assert clean_team("Leicester City (R)") == "Leicester City"


def test_scrapes_late_table_with_rowspan_and_footnote(chrome):
    # The page also has a stadium table, which must be skipped.
    rows = scrape_table(PAGE.as_uri(), timeout=5)
    assert [(r.position, r.team, r.points) for r in rows] == [
        (1, "Lions", 6),
        (2, "Bears", 1),
        (3, "Foxes", 0),
    ]


def test_page_without_table(chrome, tmp_path):
    page = tmp_path / "empty.html"
    page.write_text("<p>Nothing here</p>")
    with pytest.raises(DataError, match="No league table appeared"):
        scrape_table(page.as_uri(), timeout=1)
