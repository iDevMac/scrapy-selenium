# Football Data Scraper

Collects football fixtures, results and league tables for six European leagues, and checks its own calculations against a published table.

- **Requests** downloads match data, with timeouts and retries.
- **Selenium** reads the league table from Wikipedia in headless Chrome.
- Matches are saved to **CSV** and **SQLite**. Running it again updates scores without creating duplicates.

## Setup

Needs Python 3.10+ and, for `verify` only, Google Chrome.

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Use

```bash
python -m football_scraper matches premier-league 2025-26   # fixtures and results
python -m football_scraper table premier-league 2025-26     # calculated league table
python -m football_scraper verify premier-league 2025-26    # compare with Wikipedia
```

Leagues: `premier-league`, `championship`, `la-liga`, `bundesliga`, `serie-a`, `ligue-1`.
Files go to `output/`; change that with `-o`. Add `-v` before the command to see each request.

## How it works

| File | Job |
|---|---|
| `api.py` | Downloads match data and turns it into `Match` objects |
| `standings.py` | Calculates the table from results |
| `browser.py` | Scrapes the published table with Selenium |
| `verify.py` | Matches team names across sources and lists differences |
| `export.py` | Writes CSV and SQLite |

## Limits

- Tied teams are ranked by goal difference, then goals scored. Leagues that use head-to-head results first, such as La Liga, can differ in order.
- Points deductions don't appear in match results. `verify` reports them as differences, as with Everton in 2023-24.
- Current-season scores are only as fresh as the source, which can lag by weeks.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The browser tests run Chrome against a saved page and are skipped if Chrome is missing.

## Data and credits

Match data: [openfootball](https://github.com/openfootball/football.json) (public domain, CC0). Published tables: Wikipedia (CC BY-SA). Built with AI assistance (Claude).
