"""Tests for data models."""

from github_stats_skill.models import (
    ContributionCalendar,
    DayContribution,
    MonthlyStats,
    RepoStats,
    YearlySummary,
)


def test_monthly_stats_defaults():
    m = MonthlyStats(month="2026-01")
    assert m.public_commits == 0
    assert m.private_commits == 0
    assert m.total_commits == 0
    assert m.total_prs == 0
    assert m.repos_created == 0


def test_monthly_stats_totals():
    m = MonthlyStats(month="2026-03", public_commits=100, private_commits=50, prs_open=2, prs_closed=10)
    assert m.total_commits == 150
    assert m.total_prs == 12


def test_repo_stats_net_lines():
    r = RepoStats(repo="alice/test", additions=1000, deletions=300)
    assert r.net_lines == 700


def test_repo_stats_negative_net():
    r = RepoStats(repo="alice/test", additions=100, deletions=500)
    assert r.net_lines == -400


def test_yearly_summary_aggregation():
    months = [
        MonthlyStats(month="2026-01", public_commits=10, private_commits=5, prs_closed=2, repos_created=1),
        MonthlyStats(month="2026-02", public_commits=20, private_commits=10, prs_open=1, prs_closed=3, repos_created=2),
    ]
    repos = [
        RepoStats(repo="alice/a", additions=100, deletions=20, commits=5),
        RepoStats(repo="alice/b", additions=200, deletions=50, commits=3),
    ]
    s = YearlySummary(year=2026, months=months, repos=repos)
    assert s.total_commits == 45
    assert s.total_public_commits == 30
    assert s.total_private_commits == 15
    assert s.total_prs == 6
    assert s.total_repos_created == 3
    assert s.total_additions == 300
    assert s.total_deletions == 70
    assert s.net_lines == 230
    assert s.repos_with_commits == 2


def test_yearly_summary_empty():
    s = YearlySummary(year=2026)
    assert s.total_commits == 0
    assert s.total_prs == 0
    assert s.total_repos_created == 0
    assert s.total_additions == 0
    assert s.net_lines == 0
    assert s.repos_with_commits == 0


def test_contribution_calendar():
    days = [
        DayContribution(date="2026-01-01", count=0, level=0),
        DayContribution(date="2026-01-02", count=5, level=2),
        DayContribution(date="2026-01-03", count=10, level=4),
    ]
    cal = ContributionCalendar(year=2026, days=days)
    assert cal.total == 15
    assert cal.max_day == 10


def test_contribution_calendar_empty():
    cal = ContributionCalendar(year=2026)
    assert cal.total == 0
    assert cal.max_day == 0
