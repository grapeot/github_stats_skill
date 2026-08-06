"""Terminal table and JSON output formatters."""

from __future__ import annotations

import json

from rich.console import Console
from rich.table import Table

from .models import YearlySummary


def print_summary_table(summary: YearlySummary, console: Console | None = None) -> None:
    """Print the monthly summary table to the terminal."""
    console = console or Console()

    table = Table(title=f"GitHub Activity {summary.year}", show_lines=True)
    table.add_column("Month", style="cyan", no_wrap=True)
    table.add_column("Commits (public)", justify="right", style="green")
    table.add_column("+ Private", justify="right", style="dim")
    table.add_column("Total", justify="right", style="bold green")
    table.add_column("PRs (open)", justify="right", style="yellow")
    table.add_column("PRs (closed)", justify="right", style="yellow")
    table.add_column("PRs (total)", justify="right", style="bold yellow")
    table.add_column("New Repos", justify="right", style="magenta")

    for m in summary.months:
        table.add_row(
            m.month,
            str(m.public_commits),
            str(m.private_commits),
            str(m.total_commits),
            str(m.prs_open),
            str(m.prs_closed),
            str(m.total_prs),
            str(m.repos_created),
        )

    # Totals row
    table.add_row(
        "TOTAL",
        str(summary.total_public_commits),
        str(summary.total_private_commits),
        str(summary.total_commits),
        "",
        "",
        str(summary.total_prs),
        str(summary.total_repos_created),
        style="bold",
    )

    console.print(table)

    # Code stats
    if summary.repos:
        console.print()
        code_table = Table(title=f"Code Lines {summary.year}", show_lines=True)
        code_table.add_column("Metric", style="cyan")
        code_table.add_column("Value", justify="right", style="green")
        code_table.add_row("Repos with commits", str(summary.repos_with_commits))
        code_table.add_row("Total additions", f"+{summary.total_additions:,}")
        code_table.add_row("Total deletions", f"-{summary.total_deletions:,}")
        code_table.add_row("Net lines", f"{summary.net_lines:+,}")
        console.print(code_table)


def print_repo_table(summary: YearlySummary, console: Console | None = None, top: int = 0) -> None:
    """Print per-repo stats table. If top > 0, only show top N repos."""
    console = console or Console()

    repos = summary.repos[:top] if top > 0 else summary.repos

    table = Table(title=f"Per-Repo Stats {summary.year}", show_lines=True)
    table.add_column("Repo", style="cyan", no_wrap=False)
    table.add_column("Commits", justify="right", style="green")
    table.add_column("Additions", justify="right", style="green")
    table.add_column("Deletions", justify="right", style="red")
    table.add_column("Net", justify="right", style="bold")
    table.add_column("Visibility", style="dim")
    table.add_column("Final Lines", justify="right", style="magenta")

    for r in repos:
        final = str(r.final_lines) if r.final_lines is not None else "-"
        table.add_row(
            r.repo,
            str(r.commits),
            f"+{r.additions:,}",
            f"-{r.deletions:,}",
            f"{r.net_lines:+,}",
            r.visibility,
            final,
        )

    console.print(table)


def summary_to_json(summary: YearlySummary) -> str:
    """Serialize the summary to a JSON string."""
    return json.dumps(
        {
            "year": summary.year,
            "totals": {
                "public_commits": summary.total_public_commits,
                "private_commits": summary.total_private_commits,
                "total_commits": summary.total_commits,
                "total_prs": summary.total_prs,
                "total_repos_created": summary.total_repos_created,
                "total_additions": summary.total_additions,
                "total_deletions": summary.total_deletions,
                "net_lines": summary.net_lines,
                "repos_with_commits": summary.repos_with_commits,
            },
            "months": [
                {
                    "month": m.month,
                    "public_commits": m.public_commits,
                    "private_commits": m.private_commits,
                    "total_commits": m.total_commits,
                    "prs_open": m.prs_open,
                    "prs_closed": m.prs_closed,
                    "total_prs": m.total_prs,
                    "repos_created": m.repos_created,
                }
                for m in summary.months
            ],
            "repos": [
                {
                    "repo": r.repo,
                    "commits": r.commits,
                    "additions": r.additions,
                    "deletions": r.deletions,
                    "net_lines": r.net_lines,
                    "visibility": r.visibility,
                    "is_fork": r.is_fork,
                    "final_lines": r.final_lines,
                }
                for r in summary.repos
            ],
        },
        indent=2,
    )
