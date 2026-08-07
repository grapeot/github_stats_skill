"""Data collection orchestrator."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from .client import GitHubClient
from .models import ContributionCalendar, DayContribution, MonthlyStats, RepoStats, YearlySummary


def collect_yearly_summary(
    client: GitHubClient,
    username: str,
    year: int,
    include_lines: bool = True,
    include_final_lines: bool = False,
    clone_dir: str | None = None,
) -> YearlySummary:
    """Collect all GitHub stats for a user in a given year."""
    # 1. Monthly commits
    commit_data = client.get_monthly_commits(username, year)

    # 2. Monthly PRs
    pr_data = {}
    for m in range(1, 13):
        pr_data[m] = client.get_prs_count(username, year, m)

    # 3. Repos created per month
    all_owned = client.get_owned_repos(pushed_after=f"{year}-01-01T00:00:00Z")
    repos_created_by_month: dict[str, int] = {}
    for repo in all_owned:
        if repo.get("isFork"):
            continue
        created = repo["createdAt"][:7]  # "2026-03"
        if created.startswith(str(year)):
            repos_created_by_month[created] = repos_created_by_month.get(created, 0) + 1

    # Build MonthlyStats
    months = []
    for m in range(1, 13):
        month_str = f"{year}-{m:02d}"
        cd = next((c for c in commit_data if c["month"] == month_str), None)
        pd = pr_data[m]
        months.append(
            MonthlyStats(
                month=month_str,
                public_commits=cd["public_commits"] if cd else 0,
                private_commits=cd["private_commits"] if cd else 0,
                prs_open=pd["open"],
                prs_closed=pd["closed"],
                repos_created=repos_created_by_month.get(month_str, 0),
            )
        )

    # 4. Per-repo stats (additions/deletions)
    repos: list[RepoStats] = []
    if include_lines:
        repos = _collect_repo_stats(client, year, all_owned)

    # 5. Final line counts (optional, requires clone)
    if include_final_lines and repos:
        _compute_final_lines(repos, clone_dir)

    return YearlySummary(year=year, months=months, repos=repos)


def _collect_repo_stats(
    client: GitHubClient, year: int, all_owned: list[dict]
) -> list[RepoStats]:
    """Build the full repo list and fetch contributor stats."""
    import datetime

    year_start_ts = int(datetime.datetime(year, 1, 1, tzinfo=datetime.UTC).timestamp())
    year_end_ts = int(datetime.datetime(year + 1, 1, 1, tzinfo=datetime.UTC).timestamp())

    # Union of repos committed to + repos pushed in the year
    committed_repos = set(client.get_repos_committed_in_year(year))
    pushed_repos = {
        r["nameWithOwner"]
        for r in all_owned
        if r["pushedAt"] and r["pushedAt"][:4] == str(year)
    }
    all_repo_names = sorted(committed_repos | pushed_repos)

    # Build a lookup for visibility/fork status
    repo_meta = {r["nameWithOwner"]: r for r in all_owned}

    # Fetch stats in parallel
    stats_results = client.fetch_contributor_stats_batch(all_repo_names, year_start_ts, year_end_ts)

    repos = []
    for stat in stats_results:
        name = stat["repo"]
        meta = repo_meta.get(name, {})
        repos.append(
            RepoStats(
                repo=name,
                commits=stat.get("commits", 0),
                additions=stat.get("additions", 0),
                deletions=stat.get("deletions", 0),
                visibility=meta.get("visibility", "unknown").lower() if meta else "unknown",
                is_fork=meta.get("isFork", False),
            )
        )

    # Sort by additions descending
    repos.sort(key=lambda r: r.additions, reverse=True)
    return repos


def _compute_final_lines(repos: list[RepoStats], clone_dir: str | None = None) -> None:
    """Clone each repo with depth=1 and count final lines."""
    clone_root = Path(clone_dir) if clone_dir else Path(tempfile.mkdtemp(prefix="gh_stats_"))
    clone_root.mkdir(parents=True, exist_ok=True)

    for repo in repos:
        repo_path = clone_root / repo.repo.replace("/", "_")
        if repo_path.exists():
            continue
        try:
            subprocess.run(
                [
                    "git", "clone", "--depth", "1",
                    f"https://github.com/{repo.repo}.git",
                    str(repo_path),
                ],
                capture_output=True,
                timeout=60,
                check=True,
            )
            repo.final_lines = count_lines(repo_path)
        except Exception:
            repo.final_lines = None

    # Cleanup
    if clone_dir is None:
        import shutil

        shutil.rmtree(clone_root, ignore_errors=True)


def count_lines(path: Path) -> int:
    """Count lines in a directory, skipping .git, node_modules, vendor, binaries."""
    skip_dirs = {".git", "node_modules", "vendor", "__pycache__", ".venv", "venv", "dist", "build"}
    total = 0
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        for fname in files:
            fpath = Path(root) / fname
            try:
                if _is_binary(fpath):
                    continue
                with open(fpath, encoding="utf-8", errors="ignore") as f:
                    total += sum(1 for _ in f)
            except Exception:
                continue
    return total


def _is_binary(path: Path, sample_size: int = 8192) -> bool:
    """Detect binary files by checking for null bytes in the first chunk."""
    try:
        with open(path, "rb") as f:
            chunk = f.read(sample_size)
        return b"\x00" in chunk
    except Exception:
        return True


def collect_contribution_calendar(client: GitHubClient, year: int) -> ContributionCalendar:
    """Fetch the daily contribution calendar for heatmap rendering."""
    weeks_data = client.get_contribution_calendar(year)
    if not weeks_data:
        return ContributionCalendar(year=year)

    all_days = [d for week in weeks_data for d in week]
    if not all_days:
        return ContributionCalendar(year=year)

    max_count = max(d["count"] for d in all_days) or 1
    days = []
    for d in all_days:
        count = d["count"]
        if count == 0:
            level = 0
        elif count <= max_count * 0.25:
            level = 1
        elif count <= max_count * 0.5:
            level = 2
        elif count <= max_count * 0.75:
            level = 3
        else:
            level = 4
        days.append(DayContribution(date=d["date"], count=count, level=level))

    cal = ContributionCalendar(year=year, days=days)
    cal.weeks = weeks_data  # type: ignore
    return cal
