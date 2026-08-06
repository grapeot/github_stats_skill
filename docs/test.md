# Test Strategy: github_stats_skill

## Unit tests

Unit tests cover pure logic with no network calls. All external data is mocked or fixture-based.

### `tests/test_models.py`
- Data model construction and serialization (MonthlyStats, RepoStats, YearlySummary).
- Edge cases: zero months, empty repo list, negative net lines (deletions > additions).

### `tests/test_line_counter.py`
- Count lines in a mock directory tree (uses `tmp_path` fixture).
- Skip `.git/`, `node_modules/`, `vendor/`, binary files.
- Handle empty files, files with only whitespace, files with CRLF.

### `tests/test_formatter.py`
- Summary table formatting (column alignment, number formatting).
- JSON output schema validation.
- HTML template rendering with empty data, single month, full year.

## Integration tests

Integration tests hit the real GitHub API. They are opt-in via `GH_TOKEN` env var and a `--run-integration` flag. Without a token, they are skipped.

### `tests/test_collector_integration.py`
- Fetch commits for a known public user (e.g., `octocat`) for a known year.
- Fetch PRs for the same user.
- Fetch repo list and verify pagination.
- Fetch stats/contributors for a small repo and verify retry logic on 202.

### `tests/test_cli_integration.py`
- `github-stats summary --year 2025` prints a table.
- `github-stats dashboard --output /tmp/test_dashboard.html` produces a valid HTML file.
- `github-stats repos --year 2025` prints a repo table.

## Manual verification

- Open the generated HTML in a browser and verify the heatmap renders correctly.
- Compare the tool's commit count against GitHub's contribution graph for a sample month.
- Verify the privacy scan passes (see below).

## Privacy scan

Before any public push, run:

```bash
rg -n "real-email|real-phone|internal-path|op://|gho_|ghp_|real-token" src/ tests/ docs/ README.md
```

Zero matches required. Fix any hits before pushing.

## What "done" looks like

- `python -m pytest -v` passes all unit tests.
- `python -m pytest -v --run-integration` passes integration tests when `GH_TOKEN` is set.
- `ruff check src/ tests/` is clean.
- Privacy scan returns zero matches.
- The generated dashboard opens in a browser and renders the heatmap.