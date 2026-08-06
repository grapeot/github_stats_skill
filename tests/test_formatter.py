"""Tests for formatters."""

import json

from rich.console import Console

from github_stats_skill.formatter import print_repo_table, print_summary_table, summary_to_json
from github_stats_skill.models import MonthlyStats, RepoStats, YearlySummary


def _make_summary() -> YearlySummary:
    months = [
        MonthlyStats(month="2026-01", public_commits=10, private_commits=5, prs_closed=2, repos_created=1),
        MonthlyStats(month="2026-02", public_commits=20, private_commits=10, prs_open=1, prs_closed=3, repos_created=2),
    ]
    repos = [
        RepoStats(repo="alice/a", additions=100, deletions=20, commits=5, visibility="public"),
        RepoStats(repo="alice/b", additions=200, deletions=50, commits=3, visibility="private"),
    ]
    return YearlySummary(year=2026, months=months, repos=repos)


def test_summary_table_prints(capsys):
    console = Console(force_terminal=False, width=120)
    summary = _make_summary()
    print_summary_table(summary, console)
    out = capsys.readouterr().out
    assert "2026" in out
    assert "GitHub Activity" in out


def test_repo_table_prints(capsys):
    console = Console(force_terminal=False, width=120)
    summary = _make_summary()
    print_repo_table(summary, console, top=1)
    out = capsys.readouterr().out
    assert "alice/a" in out


def test_summary_to_json():
    summary = _make_summary()
    js = summary_to_json(summary)
    data = json.loads(js)
    assert data["year"] == 2026
    assert data["totals"]["total_commits"] == 45
    assert data["totals"]["total_prs"] == 6
    assert data["totals"]["total_repos_created"] == 3
    assert len(data["months"]) == 2
    assert len(data["repos"]) == 2
    assert data["repos"][0]["repo"] == "alice/a"
    assert data["repos"][0]["additions"] == 100


def test_summary_to_json_empty():
    summary = YearlySummary(year=2026)
    js = summary_to_json(summary)
    data = json.loads(js)
    assert data["totals"]["total_commits"] == 0
    assert data["months"] == []
    assert data["repos"] == []
