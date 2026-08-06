"""Tests for dashboard rendering."""

from pathlib import Path

from github_stats_skill.dashboard import render_dashboard
from github_stats_skill.models import (
    ContributionCalendar,
    DayContribution,
    MonthlyStats,
    RepoStats,
    YearlySummary,
)


def _make_summary() -> YearlySummary:
    months = [
        MonthlyStats(month="2026-01", public_commits=10, private_commits=5, prs_closed=2, repos_created=1),
        MonthlyStats(month="2026-02", public_commits=20, private_commits=10, prs_open=1, prs_closed=3, repos_created=2),
    ]
    repos = [
        RepoStats(repo="alice/a", additions=100, deletions=20, commits=5),
        RepoStats(repo="alice/b", additions=200, deletions=50, commits=3),
    ]
    return YearlySummary(year=2026, months=months, repos=repos)


def _make_calendar() -> ContributionCalendar:
    days = [DayContribution(date=f"2026-01-{d+1:02d}", count=d, level=min(d, 4)) for d in range(14)]
    return ContributionCalendar(year=2026, days=days)


def test_render_dashboard_basic(tmp_path: Path):
    summary = _make_summary()
    output = tmp_path / "index.html"
    render_dashboard(summary, "alice", output_path=str(output))
    assert output.exists()
    html = output.read_text()
    assert "GitHub Stats 2026" in html
    assert "alice" in html
    assert "Total Commits" in html


def test_render_dashboard_with_calendar(tmp_path: Path):
    summary = _make_summary()
    cal = _make_calendar()
    output = tmp_path / "dashboard.html"
    render_dashboard(summary, "alice", cal, str(output))
    html = output.read_text()
    assert "heatmap" in html.lower()
    assert "Contribution Heatmap" in html


def test_render_dashboard_empty_data(tmp_path: Path):
    summary = YearlySummary(year=2026)
    output = tmp_path / "empty.html"
    render_dashboard(summary, "alice", None, str(output))
    html = output.read_text()
    assert "GitHub Stats 2026" in html
    assert "0" in html


def test_render_dashboard_creates_parent_dirs(tmp_path: Path):
    summary = _make_summary()
    output = tmp_path / "nested" / "dir" / "index.html"
    render_dashboard(summary, "alice", None, str(output))
    assert output.exists()


def test_render_dashboard_has_theme_toggle(tmp_path: Path):
    summary = _make_summary()
    output = tmp_path / "index.html"
    render_dashboard(summary, "alice", None, str(output))
    html = output.read_text()
    assert "toggleTheme" in html
    assert 'data-theme="dark"' in html
