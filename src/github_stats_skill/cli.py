"""CLI entry point for github-stats."""

from __future__ import annotations

import argparse
import os
import sys

from rich.console import Console

from .client import GitHubClient
from .collector import collect_contribution_calendar, collect_yearly_summary
from .dashboard import render_dashboard
from .formatter import print_repo_table, print_summary_table, summary_to_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="github-stats",
        description="Personal GitHub activity statistics and dashboard generator.",
    )

    # Shared arguments available both before and after the subcommand
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--year", type=int, default=None, help="Year to query (default: current)")
    shared.add_argument("--token", type=str, default=None, help="GitHub token (or set GH_TOKEN)")
    shared.add_argument(
        "--username", type=str, default=None, help="GitHub username (default: token owner)"
    )
    shared.add_argument(
        "--final-lines", action="store_true", help="Clone repos (depth=1) to count final lines"
    )

    parser.add_argument("--year", type=int, default=None, help="Year to query (default: current)")
    parser.add_argument("--token", type=str, default=None, help="GitHub token (or set GH_TOKEN)")
    parser.add_argument(
        "--username", type=str, default=None, help="GitHub username (default: token owner)"
    )

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("summary", help="Print monthly summary table", parents=[shared])

    dash_parser = sub.add_parser("dashboard", help="Generate static HTML dashboard", parents=[shared])
    dash_parser.add_argument("--output", type=str, default="site/index.html", help="Output HTML path")

    repos_parser = sub.add_parser("repos", help="Print per-repo stats table", parents=[shared])
    repos_parser.add_argument("--top", type=int, default=0, help="Show only top N repos")

    all_parser = sub.add_parser("all", help="Run all commands", parents=[shared])
    all_parser.add_argument("--output", type=str, default="site/", help="Output directory for dashboard")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    import datetime

    year = args.year or datetime.date.today().year
    console = Console()

    try:
        client = GitHubClient(token=args.token)
    except RuntimeError as e:
        console.print(f"[red]Error:[/red] {e}")
        return 1

    username = args.username or client.get_viewer_login()
    console.print(f"[dim]Querying GitHub for {username}, year {year}...[/dim]")

    final_lines = getattr(args, "final_lines", False)

    if args.command == "summary":
        summary = collect_yearly_summary(client, username, year, include_lines=False)
        print_summary_table(summary, console)
        return 0

    elif args.command == "dashboard":
        summary = collect_yearly_summary(
            client, username, year, include_lines=True, include_final_lines=final_lines
        )
        cal = collect_contribution_calendar(client, year)
        output = getattr(args, "output", "site/index.html")
        path = render_dashboard(summary, username, cal, output)
        console.print(f"[green]Dashboard written to {path}[/green]")
        return 0

    elif args.command == "repos":
        summary = collect_yearly_summary(
            client, username, year, include_lines=True, include_final_lines=final_lines
        )
        top = getattr(args, "top", 0)
        print_repo_table(summary, console, top=top)
        return 0

    elif args.command == "all":
        output_dir = getattr(args, "output", "site/")
        summary = collect_yearly_summary(
            client, username, year, include_lines=True, include_final_lines=final_lines
        )
        cal = collect_contribution_calendar(client, year)

        print_summary_table(summary, console)
        print_repo_table(summary, console, top=20)

        html_path = os.path.join(output_dir, "index.html")
        render_dashboard(summary, username, cal, html_path)
        json_path = os.path.join(output_dir, "stats.json")
        os.makedirs(output_dir, exist_ok=True)
        with open(json_path, "w") as f:
            f.write(summary_to_json(summary))

        console.print(f"\n[green]Dashboard:[/green] {html_path}")
        console.print(f"[green]JSON:[/green] {json_path}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
