# AGENTS.md - github_stats_skill

## Project

Public GitHub activity statistics CLI and static dashboard generator. Queries the GitHub API for a user's commits, PRs, repo creation, and code additions/deletions, then renders a summary table or a self-contained HTML dashboard.

## Structure

- `src/github_stats_skill/` — Python package: API client, data models, CLI, dashboard renderer.
- `scripts/` — convenience shell entrypoints.
- `tests/` — unit and integration tests.
- `docs/` — PRD, RFC, test strategy, working log.
- `site/` — generated static HTML dashboard output (gitignored unless explicitly committed).

## Development

- Use a project-local `.venv` created with `uv`; install with `uv pip install -e '.[dev]'`.
- Run tests: `python -m pytest -v`.
- Run lint: `ruff check src/ tests/`.
- Update `docs/working.md` for meaningful changes.
- Run the privacy scan documented in `docs/test.md` before any public push.

## Git

- Default branch: `master`.
- Only commit, push, or create GitHub assets when explicitly requested by the user.

## Safety

- This is a public repo. Never commit real tokens, private account info, internal paths, or 1Password references.
- Use fake placeholders in all public-facing files (README, docs, tests, fixtures).
- The `.env` file is gitignored; `.env.example` uses fake values only.