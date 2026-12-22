from football_scraper.models import Match, TableRow
from football_scraper.standings import build_table
from football_scraper.verify import compare, team_key


def match(home, away, hg=None, ag=None):
    return Match("", "2025-08-16", "", home, away, hg, ag)


def test_points_and_goals():
    top, bottom = build_table([match("A", "B", 3, 1), match("B", "A", 2, 2)])
    assert (top.team, top.points, top.won, top.drawn, top.goal_difference) == ("A", 4, 1, 1, 2)
    assert (bottom.team, bottom.points, bottom.lost, bottom.position) == ("B", 1, 1, 2)


def test_ties_use_goal_difference_then_goals_scored():
    table = build_table([match("A", "X", 1, 0), match("B", "Y", 3, 0), match("C", "Z", 4, 1)])
    assert [r.team for r in table[:3]] == ["C", "B", "A"]


def test_unplayed_fixture_lists_teams_without_points():
    assert [(r.played, r.points) for r in build_table([match("A", "B")])] == [(0, 0), (0, 0)]


def test_team_names_match_across_sources():
    assert team_key("AFC Bournemouth") == team_key("Bournemouth")
    assert team_key("Brighton & Hove Albion FC") == team_key("Brighton and Hove Albion")
    assert team_key("Manchester City FC") != team_key("Manchester United FC")


def test_compare_reports_points_deduction_and_missing_team():
    ours = [TableRow(1, "Everton FC", points=48), TableRow(2, "Fulham FC")]
    theirs = [TableRow(1, "Everton", points=40)]
    assert compare(ours, theirs) == [
        "Everton FC: points calculated 48, published 40",
        "Fulham FC: not in the published table",
    ]
