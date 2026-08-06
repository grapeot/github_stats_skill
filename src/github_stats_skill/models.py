"""Data models for GitHub stats."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class MonthlyStats:
    """One month of GitHub activity."""

    month: str  # "2026-01"
    public_commits: int = 0
    private_commits: int = 0
    prs_open: int = 0
    prs_closed: int = 0
    repos_created: int = 0

    @property
    def total_commits(self) -> int:
        return self.public_commits + self.private_commits

    @property
    def total_prs(self) -> int:
        return self.prs_open + self.prs_closed


@dataclass
class RepoStats:
    """Per-repo statistics for a year."""

    repo: str  # "owner/name"
    commits: int = 0
    additions: int = 0
    deletions: int = 0
    visibility: str = "public"
    is_fork: bool = False
    final_lines: int | None = None  # None if not computed

    @property
    def net_lines(self) -> int:
        return self.additions - self.deletions


@dataclass
class YearlySummary:
    """Aggregated yearly statistics."""

    year: int
    months: list[MonthlyStats] = field(default_factory=list)
    repos: list[RepoStats] = field(default_factory=list)

    @property
    def total_commits(self) -> int:
        return sum(m.total_commits for m in self.months)

    @property
    def total_public_commits(self) -> int:
        return sum(m.public_commits for m in self.months)

    @property
    def total_private_commits(self) -> int:
        return sum(m.private_commits for m in self.months)

    @property
    def total_prs(self) -> int:
        return sum(m.total_prs for m in self.months)

    @property
    def total_repos_created(self) -> int:
        return sum(m.repos_created for m in self.months)

    @property
    def total_additions(self) -> int:
        return sum(r.additions for r in self.repos)

    @property
    def total_deletions(self) -> int:
        return sum(r.deletions for r in self.repos)

    @property
    def net_lines(self) -> int:
        return self.total_additions - self.total_deletions

    @property
    def repos_with_commits(self) -> int:
        return sum(1 for r in self.repos if r.commits > 0)


@dataclass
class DayContribution:
    """Single day on the contribution calendar."""

    date: str  # "2026-01-15"
    count: int
    level: int = 0  # 0-4, for heatmap coloring


@dataclass
class ContributionCalendar:
    """Full year of daily contributions."""

    year: int
    days: list[DayContribution] = field(default_factory=list)

    @property
    def total(self) -> int:
        return sum(d.count for d in self.days)

    @property
    def max_day(self) -> int:
        return max((d.count for d in self.days), default=0)
