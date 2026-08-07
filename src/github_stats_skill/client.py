"""GitHub API client with retry, pagination, and rate-limit awareness."""

from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import httpx


class GitHubClient:
    """Thin wrapper over GitHub REST + GraphQL APIs."""

    REST_BASE = "https://api.github.com"
    GRAPHQL_URL = "https://api.github.com/graphql"

    def __init__(self, token: str | None = None, max_retries: int = 8, concurrency: int = 8):
        token = token or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if not token:
            raise RuntimeError(
                "No GitHub token found. Set GH_TOKEN env var or pass token= to GitHubClient."
            )
        self._token = token
        self._max_retries = max_retries
        self._concurrency = concurrency
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    # -- low-level --

    def _rest_get(self, path: str, params: dict | None = None) -> tuple[int, dict | list | None]:
        url = f"{self.REST_BASE}/{path.lstrip('/')}"
        with httpx.Client(headers=self._headers, timeout=30) as client:
            r = client.get(url, params=params)
            return r.status_code, r.json() if r.content else None

    def _graphql(self, query: str, variables: dict | None = None) -> dict:
        payload: dict = {"query": query}
        if variables:
            payload["variables"] = variables
        with httpx.Client(headers=self._headers, timeout=30) as client:
            r = client.post(self.GRAPHQL_URL, json=payload)
            r.raise_for_status()
            data = r.json()
            if "errors" in data:
                msgs = [e.get("message", "?") for e in data["errors"]]
                raise RuntimeError(f"GraphQL errors: {msgs}")
            return data["data"]

    # -- public API --

    def get_viewer_login(self) -> str:
        data = self._graphql("query { viewer { login } }")
        return data["viewer"]["login"]

    def get_monthly_commits(self, username: str, year: int) -> list[dict]:
        """Return per-month commit stats via contributionsCollection.

        Each entry: {month, public_commits, private_commits, top_repo, repo_count}
        """
        aliases = []
        for m in range(1, 13):
            start = f"{year}-{m:02d}-01T00:00:00Z"
            if m == 12:
                end = f"{year + 1}-01-01T00:00:00Z"
            else:
                end = f"{year}-{m + 1:02d}-01T00:00:00Z"
            aliases.append(
                f'm{m:02d}: contributionsCollection(from: "{start}", to: "{end}") {{'
                " totalCommitContributions restrictedContributionsCount"
                " commitContributionsByRepository(maxRepositories: 100) {"
                " repository { nameWithOwner } contributions { totalCount } } }"
            )
        query = f"query {{ viewer {{ {' '.join(aliases)} }} }}"
        data = self._graphql(query)

        results = []
        for m in range(1, 13):
            key = f"m{m:02d}"
            col = data["viewer"][key]
            repos = col.get("commitContributionsByRepository", [])
            top_repo = None
            top_count = 0
            for r in repos:
                c = r["contributions"]["totalCount"]
                if c > top_count:
                    top_count = c
                    top_repo = r["repository"]["nameWithOwner"]
            results.append(
                {
                    "month": f"{year}-{m:02d}",
                    "public_commits": col["totalCommitContributions"],
                    "private_commits": col["restrictedContributionsCount"],
                    "repo_count": len(repos),
                    "top_repo": top_repo,
                    "top_repo_commits": top_count,
                }
            )
        return results

    def get_prs_count(self, username: str, year: int, month: int) -> dict:
        """Count PRs authored in a given month. Returns {open, closed, total}."""
        import calendar

        last_day = calendar.monthrange(year, month)[1]
        date_range = f"{year}-{month:02d}-01..{year}-{month:02d}-{last_day:02d}"

        open_count = self._search_count(f"author:{username} created:{date_range} is:pr state:open")
        closed_count = self._search_count(
            f"author:{username} created:{date_range} is:pr state:closed"
        )
        return {"open": open_count, "closed": closed_count, "total": open_count + closed_count}

    def _search_count(self, q: str) -> int:
        """Return total_count from a search query."""
        status, data = self._rest_get("search/issues", params={"q": q, "per_page": 1})
        if status != 200 or data is None:
            return 0
        return data.get("total_count", 0)

    def get_owned_repos(self, pushed_after: str | None = None) -> list[dict]:
        """Paginate owned repos (incl forks, incl private), newest first.

        If pushed_after is given (ISO date), stop when createdAt < that date.
        Returns list of {nameWithOwner, createdAt, pushedAt, isFork, visibility}.
        """
        all_repos: list[dict] = []
        cursor: str | None = None
        while True:
            if cursor is None:
                query = (
                    "query { viewer {"
                    " repositories(first: 100, ownerAffiliations: [OWNER],"
                    " orderBy: {field: CREATED_AT, direction: DESC}) {"
                    " nodes { nameWithOwner createdAt pushedAt isFork visibility }"
                    " pageInfo { endCursor hasNextPage } } } }"
                )
                data = self._graphql(query)
            else:
                query = (
                    "query($cursor: String!) { viewer {"
                    " repositories(first: 100, ownerAffiliations: [OWNER],"
                    " orderBy: {field: CREATED_AT, direction: DESC}, after: $cursor) {"
                    " nodes { nameWithOwner createdAt pushedAt isFork visibility }"
                    " pageInfo { endCursor hasNextPage } } } }"
                )
                data = self._graphql(query, {"cursor": cursor})

            repos = data["viewer"]["repositories"]
            for node in repos["nodes"]:
                all_repos.append(
                    {
                        "nameWithOwner": node["nameWithOwner"],
                        "createdAt": node["createdAt"],
                        "pushedAt": node["pushedAt"],
                        "isFork": node["isFork"],
                        "visibility": node["visibility"],
                    }
                )

            if not repos["pageInfo"]["hasNextPage"]:
                break
            cursor = repos["pageInfo"]["endCursor"]

            if pushed_after and repos["nodes"]:
                oldest = min(n["createdAt"] for n in repos["nodes"])
                if oldest < pushed_after:
                    break

        return all_repos

    def get_repos_committed_in_year(self, year: int) -> list[str]:
        """Return unique repo names from contributionsCollection for the year."""
        aliases = []
        for m in range(1, 13):
            start = f"{year}-{m:02d}-01T00:00:00Z"
            end = f"{year}-{m + 1:02d}-01T00:00:00Z" if m < 12 else f"{year + 1}-01-01T00:00:00Z"
            aliases.append(
                f'm{m:02d}: contributionsCollection(from: "{start}", to: "{end}") {{'
                " commitContributionsByRepository(maxRepositories: 100) {"
                " repository { nameWithOwner } } }"
            )
        query = f"query {{ viewer {{ {' '.join(aliases)} }} }}"
        data = self._graphql(query)

        names: set[str] = set()
        for m in range(1, 13):
            key = f"m{m:02d}"
            for r in data["viewer"][key].get("commitContributionsByRepository", []):
                names.add(r["repository"]["nameWithOwner"])
        return sorted(names)

    def get_contributor_stats(self, repo: str, year_start_ts: int, year_end_ts: int = 0) -> dict:
        """Fetch stats/contributors for a repo, filtering to the token user.

        Returns {repo, commits, additions, deletions}.
        Handles 202 (computing) with retry.
        """
        for attempt in range(self._max_retries):
            status, data = self._rest_get(f"repos/{repo}/stats/contributors")
            if status == 200 and data and data != []:
                return self._parse_contributor_stats(repo, data, year_start_ts, year_end_ts)
            if status == 202 or data == []:
                time.sleep(4)
                continue
            # 404 or other error
            return {"repo": repo, "commits": 0, "additions": 0, "deletions": 0, "error": f"status:{status}"}

        return {"repo": repo, "commits": 0, "additions": 0, "deletions": 0, "error": "timeout"}

    def _parse_contributor_stats(
        self, repo: str, data: list, year_start_ts: int, year_end_ts: int = 0
    ) -> dict:
        """Parse stats/contributors response, summing weeks in the target year."""
        viewer = self.get_viewer_login()
        commits = 0
        additions = 0
        deletions = 0
        for contributor in data:
            if contributor.get("author", {}).get("login") == viewer:
                for week in contributor.get("weeks", []):
                    if week["w"] >= year_start_ts and week["c"] > 0:
                        if year_end_ts == 0 or week["w"] < year_end_ts:
                            commits += week["c"]
                            additions += week["a"]
                            deletions += week["d"]
                break
        return {"repo": repo, "commits": commits, "additions": additions, "deletions": deletions}

    def fetch_contributor_stats_batch(
        self, repos: list[str], year_start_ts: int, year_end_ts: int = 0
    ) -> list[dict]:
        """Fetch contributor stats for many repos in parallel."""
        results: list[dict] = [None] * len(repos)  # type: ignore

        def _fetch(idx_repo):
            idx, repo = idx_repo
            return idx, self.get_contributor_stats(repo, year_start_ts, year_end_ts)

        with ThreadPoolExecutor(max_workers=self._concurrency) as pool:
            futures = {pool.submit(_fetch, (i, r)): i for i, r in enumerate(repos)}
            for future in as_completed(futures):
                idx, result = future.result()
                results[idx] = result

        return results

    def get_contribution_calendar(self, year: int) -> list[list[dict]]:
        """Fetch daily contribution counts for the year via GraphQL.

        Returns a list of weeks, each week is a list of {date, count}.
        Preserves GitHub's week boundaries (Sunday-start) for correct heatmap alignment.
        """
        start = f"{year}-01-01T00:00:00Z"
        end = f"{year + 1}-01-01T00:00:00Z"
        query = (
            "query($from: DateTime!, $to: DateTime!) {"
            " viewer { contributionsCollection(from: $from, to: $to) {"
            " contributionCalendar { totalContributions weeks {"
            " contributionDays { date contributionCount } } } } } }"
        )
        data = self._graphql(query, {"from": start, "to": end})
        weeks = data["viewer"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        result = []
        for week in weeks:
            days = [
                {"date": d["date"], "count": d["contributionCount"]}
                for d in week["contributionDays"]
            ]
            result.append(days)
        return result
