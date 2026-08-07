# Working Log

## Changelog

### 2026-08-06
- Scaffolded project structure: `docs/`, `src/github_stats_skill/`, `scripts/`, `tests/`.
- Wrote `AGENTS.md`, `.gitignore`, `.env.example`, `pyproject.toml`, `README.md`.
- Wrote PRD, RFC, test strategy.
- Initialized git repo with `master` branch.
- Implemented core library: client, collector, models, formatter, dashboard, CLI.
- 27 unit tests passing, ruff clean.
- Live integration test: summary, dashboard, repos all work against real GitHub API.
- GPT code review: fixed 8 issues (CLI arg order, fork counting, year-end boundary, summary performance, visibility default, final-lines flag, heatmap week alignment, RFC cache claim).

## Lessons Learned

- `argparse` global args must go before the subcommand; use `parents=[shared]` to allow them after too.
- GitHub `stats/contributors` weeks only have a lower bound (`w >= start`); need an upper bound to avoid summing future years.
- `contributionCalendar.weeks` already groups days by week (Sunday-start); don't flatten and re-chunk by 7, it misaligns the heatmap.
- `restrictedContributionsCount` counts all inaccessible contributions, not just private commits; treat `totalCommitContributions` as the visible total.