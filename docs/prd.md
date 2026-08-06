# PRD: GitHub Stats Skill

## Problem

GitHub's built-in contribution graph shows a heatmap of daily activity but doesn't break down by month, doesn't count PRs or new repos, and doesn't show lines of code. Users who want a yearly retrospective ("what did I actually ship this year?") have to manually piece together data from multiple GitHub pages or write one-off scripts.

## Target users

Developers who want a quick, reproducible summary of their GitHub activity for a given year. The primary user is someone who contributes heavily (including via AI agents and automation) and wants to see the full picture: commits, PRs, new repos, and code volume.

## Goals

1. **Monthly summary table**: for a given year, show per-month counts of commits (public + private), PRs opened, and repos created.
2. **Static HTML dashboard**: a self-contained, GitHub-styled HTML page with heatmap visualizations and summary cards. No server, no JavaScript framework—just inline CSS and a small amount of vanilla JS for interactivity.
3. **Per-repo breakdown**: for each repo the user contributed to in the target year, show total additions, deletions, and final line count (the current state of the codebase).

## Non-goals

- Not a GitHub replacement. No real-time data, no OAuth login flow, no interactive filtering beyond basic year selection.
- Not a code-quality tool. Lines of code is a vanity metric; the tool reports it honestly without implying productivity.
- Not an org-level analytics tool. Single-user focus.

## Success criteria

- `github-stats summary --year 2026` prints a clean monthly table to the terminal in under 30 seconds for a user with ~100 repos.
- `github-stats dashboard --output site/index.html` produces a single HTML file that opens in any browser and renders a contribution heatmap styled like GitHub's.
- `github-stats repos --year 2026` lists every repo with additions, deletions, and final line count, using the GitHub stats API (no clone needed for additions/deletions; shallow clone only for final line count).
- The tool works for any GitHub user with a valid token, not just the author.
- All public files use fake placeholders; no real tokens or private data are committed.

## Constraints

- GitHub API rate limits: 5,000 requests/hour for authenticated users. The tool must batch and parallelize requests to stay within limits.
- The GitHub stats/contributors endpoint returns 202 (computing) on first hit and requires retry logic.
- Private repos require a token with `repo` scope; the tool must handle mixed public/private results gracefully.
- Final line counts require a shallow clone (`git clone --depth 1`); this must happen in an isolated temp directory that is cleaned up after use.