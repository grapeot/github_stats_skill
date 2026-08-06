# RFC: GitHub Stats Skill

## Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌────────────────┐
│  CLI (typer)│────▶│  Collector        │────▶│  Renderer      │
│  summary    │     │  - commits (GQL)  │     │  - table (rich)│
│  dashboard  │     │  - PRs (REST)     │     │  - HTML (jinja)│
│  repos      │     │  - repos (GQL)    │     │  - JSON         │
│  all        │     │  - lines (REST    │     └────────────────┘
└─────────────┘     │    stats + clone) │
                    └──────────────────┘
```

### Data collection

**Commits** — GraphQL `contributionsCollection` with monthly time windows. Each query fetches `totalCommitContributions` (public+visible) and `restrictedContributionsCount` (private). One GraphQL request with 12 month aliases covers the entire year.

**PRs** — REST search API (`/search/issues?q=author:USER+created:DATE_RANGE`). State is split into `open` and `closed` because the search API doesn't accept `state:all`. Two requests per month, 12 months = 24 requests total.

**Repos created** — GraphQL `repositories` with `ownerAffiliations: [OWNER]`, paginated by 100, ordered by `CREATED_AT DESC`. Stop pagination when `createdAt` falls before the target year. Filter to non-fork repos.

**Code additions/deletions** — REST `repos/{owner}/{repo}/stats/contributors` per repo. Returns weekly additions/deletions per author. Filter to the target user's author entry, sum weeks where `w >= year_start`. Handle 202 (computing) with retry (up to 8 attempts, 4s sleep). Parallelize with a thread pool (concurrency 8).

**Final line count** — For each repo, `git clone --depth 1` into a temp directory, then count lines by walking the tree and excluding `.git/`, `node_modules/`, and binary files. This is the only operation that requires cloning. The clone directory defaults to `tmp_clones/` inside the project (gitignored) and is cleaned up after counting.

### Repo discovery

The full repo list is the union of:
1. Repos appearing in `contributionsCollection.commitContributionsByRepository` (public repos committed to).
2. Owned repos with `pushedAt` in the target year (catches private repos not visible in contributions).
3. Fork repos with `pushedAt` in the target year (forks don't appear in contributions but may have commits).

### Caching

All API responses are cached to a local SQLite database (`runtime/cache.db`, gitignored) keyed by `(endpoint, params, year)`. Cache entries expire after 24 hours. This allows re-running the dashboard without re-hitting the API. The cache can be cleared with `--no-cache`.

### Visualization

The dashboard is a single HTML file with inline CSS and vanilla JS. No external dependencies, no build step. It includes:

- **Summary cards**: total commits, PRs, repos, lines added/deleted for the year.
- **Contribution heatmap**: a GitHub-style grid (weeks × days) colored by commit count. Data comes from the GraphQL `contributionCalendar` (daily commit counts). CSS-only, no canvas.
- **Monthly bar chart**: commits, PRs, and repos per month. Pure CSS bars.
- **Top repos table**: sorted by additions, showing additions/deletions/net lines.
- **GitHub UI styling**: uses GitHub's color palette (bg #0d1111, surface #161b22, border #30363d, green scale #0e4429 → #39d353 for heatmap, text #c9d1d9). Dark theme by default, with a light theme toggle.

### CLI

Built with `typer` (or `argparse` if we want zero extra deps—decision deferred to implementation). Subcommands:

- `summary` — print monthly table to terminal.
- `dashboard` — generate HTML file.
- `repos` — print per-repo table to terminal.
- `all` — run all three and write outputs to a directory.

### Privacy

- All public files use fake handles (`alice@example.com`, `replace-with-your-token`).
- The `runtime/` directory (SQLite cache, logs) is gitignored.
- The `tmp_clones/` directory is gitignored and cleaned after use.
- The generated dashboard is for personal use by default; if the user chooses to publish it, they are responsible for reviewing the content (repo names, commit counts) for privacy.

## Key design decisions

**Why GraphQL for commits instead of REST?** The `contributionsCollection` type gives us `totalCommitContributions` and `restrictedContributionsCount` in a single query with monthly time windows. The REST API would require iterating over every repo and every commit to get the same data.

**Why not just use the contribution calendar for everything?** The contribution calendar gives daily commit counts but not PRs, repo creation, or lines of code. We need multiple data sources.

**Why shallow clone for final line count?** The GitHub API doesn't expose a "total lines in repo" endpoint. The stats/contributors endpoint gives weekly additions/deletions but not the current total. A depth=1 clone is the cheapest way to get the final state. It's isolated in a temp directory and cleaned up.

**Why not use `cloc`?** It's an external dependency that may not be installed. We implement a simple line counter in Python that walks the tree, skips `.git/`, `node_modules/`, `vendor/`, and files that look binary (null bytes in first 8KB). This is good enough for a vanity metric.

## Migration

No migration needed; this is a new project.