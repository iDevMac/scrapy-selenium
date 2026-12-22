import pytest
import requests

from football_scraper.api import DataError, fetch_matches, parse_matches, parse_score


class FakeSession:
    def __init__(self, status=200, body=b"{}"):
        self.response = requests.Response()
        self.response.status_code = status
        self.response._content = body

    def get(self, url, timeout):
        self.url = url
        return self.response


@pytest.mark.parametrize(
    "raw, expected",
    [
        ({"ft": [2, 1], "ht": [1, 0]}, (2, 1)),
        ([0, 0], (0, 0)),
        (None, (None, None)),
        ({}, (None, None)),
    ],
)
def test_score_shapes(raw, expected):
    assert parse_score(raw) == expected


def test_goalless_draw_counts_as_played():
    payload = {"matches": [{"date": "2025-08-16", "team1": "A", "team2": "B", "score": [0, 0]}]}
    assert parse_matches(payload)[0].played


def test_changed_format_is_reported():
    with pytest.raises(DataError, match="format has changed"):
        parse_matches({"matches": [{"home": "A"}]})


def test_fetch_builds_url():
    session = FakeSession(body=b'{"matches": []}')
    assert fetch_matches("premier-league", "2025-26", session) == []
    assert session.url.endswith("/2025-26/en.1.json")


@pytest.mark.parametrize("status, body", [(404, b""), (500, b""), (200, b"<html>")])
def test_bad_responses_raise_data_error(status, body):
    with pytest.raises(DataError):
        fetch_matches("premier-league", "2025-26", FakeSession(status, body))
