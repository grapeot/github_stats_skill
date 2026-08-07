"""Static HTML dashboard generator with GitHub-style UI."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Template

from .models import ContributionCalendar, YearlySummary

DASHBOARD_TEMPLATE = """<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>GitHub Stats {{ summary.year }}</title>
<style>
:root {
  --bg: #0d1117;
  --surface: #161b22;
  --surface-hover: #1c2128;
  --border: #30363d;
  --text: #c9d1d9;
  --text-muted: #8b949e;
  --green-0: #161b22;
  --green-1: #0e4429;
  --green-2: #006d32;
  --green-3: #26a641;
  --green-4: #39d353;
  --yellow: #d29922;
  --magenta: #bc8cff;
  --red: #f85149;
}
[data-theme="light"] {
  --bg: #ffffff;
  --surface: #f6f8fa;
  --surface-hover: #eaeef2;
  --border: #d0d7de;
  --text: #1f2328;
  --text-muted: #656d76;
  --green-0: #ebedf0;
  --green-1: #9be9a8;
  --green-2: #40c463;
  --green-3: #30a14e;
  --green-4: #216e39;
}
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  background: var(--bg);
  color: var(--text);
  padding: 24px;
  max-width: 1100px;
  margin: 0 auto;
}
h1 { font-size: 24px; margin-bottom: 4px; }
h2 { font-size: 18px; margin: 24px 0 12px; }
.subtitle { color: var(--text-muted); font-size: 14px; margin-bottom: 24px; }
.theme-toggle {
  position: absolute; top: 24px; right: 24px;
  background: var(--surface); border: 1px solid var(--border);
  color: var(--text); padding: 6px 12px; border-radius: 6px;
  cursor: pointer; font-size: 13px;
}
.theme-toggle:hover { background: var(--surface-hover); }

/* Summary cards */
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin-bottom: 24px; }
.card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 8px; padding: 16px;
}
.card .label { font-size: 12px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.5px; }
.card .value { font-size: 28px; font-weight: 600; margin-top: 4px; }
.card .value.green { color: var(--green-4); }
.card .value.yellow { color: var(--yellow); }
.card .value.magenta { color: var(--magenta); }
.card .value.red { color: var(--red); }

/* Heatmap */
.heatmap-wrapper { overflow-x: auto; padding-bottom: 8px; }
.heatmap { display: flex; gap: 3px; }
.heatmap-day {
  width: 12px; height: 12px; border-radius: 2px;
  border: 1px solid var(--border);
}
.heatmap-day.l0 { fill: var(--green-0); background: var(--green-0); }
.heatmap-day.l1 { background: var(--green-1); }
.heatmap-day.l2 { background: var(--green-2); }
.heatmap-day.l3 { background: var(--green-3); }
.heatmap-day.l4 { background: var(--green-4); }
.heatmap-col { display: flex; flex-direction: column; gap: 3px; }
.heatmap-legend { display: flex; align-items: center; gap: 6px; margin-top: 8px; font-size: 12px; color: var(--text-muted); }
.heatmap-legend .heatmap-day { width: 10px; height: 10px; }
.month-labels { display: flex; gap: 3px; margin-bottom: 4px; font-size: 11px; color: var(--text-muted); }
.month-labels span { min-width: 48px; }

/* Monthly chart */
.chart-row { display: flex; align-items: end; gap: 8px; margin-bottom: 4px; }
.chart-label { width: 60px; font-size: 13px; color: var(--text-muted); text-align: right; }
.chart-bar-group { flex: 1; display: flex; gap: 4px; align-items: end; height: 24px; }
.chart-bar { border-radius: 3px 3px 0 0; min-width: 20px; transition: opacity 0.2s; }
.chart-bar:hover { opacity: 0.8; }
.chart-bar.commits { background: var(--green-4); }
.chart-bar.prs { background: var(--yellow); }
.chart-bar.repos { background: var(--magenta); }
.chart-value { font-size: 11px; color: var(--text-muted); margin-left: 4px; }
.chart-legend { display: flex; gap: 16px; margin-bottom: 12px; font-size: 13px; color: var(--text-muted); }
.chart-legend-item { display: flex; align-items: center; gap: 6px; }
.chart-legend-dot { width: 10px; height: 10px; border-radius: 2px; }

/* Repo table */
.repo-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.repo-table th { text-align: left; padding: 8px 12px; border-bottom: 1px solid var(--border); color: var(--text-muted); font-weight: 600; }
.repo-table td { padding: 8px 12px; border-bottom: 1px solid var(--border); }
.repo-table tr:hover { background: var(--surface); }
.repo-table .num { text-align: right; font-variant-numeric: tabular-nums; }
.repo-table .add { color: var(--green-4); }
.repo-table .del { color: var(--red); }
.repo-table .net { font-weight: 600; }
.repo-table .vis { color: var(--text-muted); font-size: 11px; }

/* Tooltip */
.tooltip {
  position: relative; cursor: default;
}
.tooltip:hover::after {
  content: attr(data-tip);
  position: absolute; bottom: 18px; left: 50%; transform: translateX(-50%);
  background: var(--surface); border: 1px solid var(--border);
  padding: 4px 8px; border-radius: 4px; font-size: 11px;
  white-space: nowrap; z-index: 10; pointer-events: none;
}
</style>
</head>
<body>
<button class="theme-toggle" onclick="toggleTheme()">Toggle theme</button>
<h1>GitHub Stats {{ summary.year }}</h1>
<p class="subtitle">Activity summary for {{ username }}</p>

<div class="cards">
  <div class="card"><div class="label">Total Commits</div><div class="value green">{{ summary.total_commits }}</div></div>
  <div class="card"><div class="label">Public</div><div class="value">{{ summary.total_public_commits }}</div></div>
  <div class="card"><div class="label">Private</div><div class="value">{{ summary.total_private_commits }}</div></div>
  <div class="card"><div class="label">PRs Opened</div><div class="value yellow">{{ summary.total_prs }}</div></div>
  <div class="card"><div class="label">New Repos</div><div class="value magenta">{{ summary.total_repos_created }}</div></div>
  <div class="card"><div class="label">Lines Added</div><div class="value green">+{{ "{:,}".format(summary.total_additions) }}</div></div>
  <div class="card"><div class="label">Lines Deleted</div><div class="value red">-{{ "{:,}".format(summary.total_deletions) }}</div></div>
  <div class="card"><div class="label">Net Lines</div><div class="value">{{ "{:+,}".format(summary.net_lines) }}</div></div>
</div>

{% if calendar %}
<h2>Contribution Heatmap</h2>
<div class="heatmap-wrapper">
  <div class="heatmap">
    {% for col in calendar_cols %}
    <div class="heatmap-col">
      {% for day in col %}
      <div class="heatmap-day l{{ day.level }} tooltip" data-tip="{{ day.date }}: {{ day.count }} commits"></div>
      {% endfor %}
    </div>
    {% endfor %}
  </div>
</div>
<div class="heatmap-legend">
  <span>Less</span>
  <div class="heatmap-day l0"></div>
  <div class="heatmap-day l1"></div>
  <div class="heatmap-day l2"></div>
  <div class="heatmap-day l3"></div>
  <div class="heatmap-day l4"></div>
  <span>More</span>
</div>
{% endif %}

<h2>Monthly Breakdown</h2>
<div class="chart-legend">
  <div class="chart-legend-item"><div class="chart-legend-dot" style="background: var(--green-4)"></div> Commits</div>
  <div class="chart-legend-item"><div class="chart-legend-dot" style="background: var(--yellow)"></div> PRs</div>
  <div class="chart-legend-item"><div class="chart-legend-dot" style="background: var(--magenta)"></div> New Repos</div>
</div>
{% for m in summary.months %}
{% set max_val = [m.total_commits, m.total_prs, m.repos_created, 1] | max %}
<div class="chart-row">
  <div class="chart-label">{{ m.month }}</div>
  <div class="chart-bar-group">
    <div class="chart-bar commits tooltip" style="height: {{ (m.total_commits / max_val * 100) | int }}%; min-height: 2px;" data-tip="{{ m.total_commits }} commits"></div>
    <div class="chart-bar prs tooltip" style="height: {{ (m.total_prs / max_val * 100) | int }}%; min-height: 2px;" data-tip="{{ m.total_prs }} PRs"></div>
    <div class="chart-bar repos tooltip" style="height: {{ (m.repos_created / max_val * 100) | int }}%; min-height: 2px;" data-tip="{{ m.repos_created }} repos"></div>
    <span class="chart-value">{{ m.total_commits }} / {{ m.total_prs }} / {{ m.repos_created }}</span>
  </div>
</div>
{% endfor %}

{% if summary.repos %}
<h2>Top Repos by Additions</h2>
<table class="repo-table">
<thead>
<tr>
  <th>Repo</th>
  <th class="num">Commits</th>
  <th class="num">Additions</th>
  <th class="num">Deletions</th>
  <th class="num">Net</th>
  <th>Visibility</th>
  {% if has_final_lines %}<th class="num">Final Lines</th>{% endif %}
</tr>
</thead>
<tbody>
{% for r in summary.repos[:20] %}
<tr>
  <td>{{ r.repo }}</td>
  <td class="num">{{ r.commits }}</td>
  <td class="num add">+{{ "{:,}".format(r.additions) }}</td>
  <td class="num del">-{{ "{:,}".format(r.deletions) }}</td>
  <td class="num net">{{ "{:+,}".format(r.net_lines) }}</td>
  <td class="vis">{{ r.visibility }}</td>
  {% if has_final_lines %}<td class="num">{{ r.final_lines if r.final_lines is not none else "-" }}</td>{% endif %}
</tr>
{% endfor %}
</tbody>
</table>
{% endif %}

<script>
function toggleTheme() {
  const html = document.documentElement;
  const current = html.getAttribute('data-theme');
  html.setAttribute('data-theme', current === 'dark' ? 'light' : 'dark');
}
</script>
</body>
</html>"""


def render_dashboard(
    summary: YearlySummary,
    username: str,
    calendar: ContributionCalendar | None = None,
    output_path: str = "site/index.html",
) -> str:
    """Render the static HTML dashboard and write it to output_path."""
    # Use week-preserved data from the calendar if available
    calendar_cols = []
    if calendar and calendar.days:
        if hasattr(calendar, "weeks") and calendar.weeks:
            # weeks is a list of lists of {date, count} dicts from the API
            for week in calendar.weeks:
                col = []
                for d in week:
                    # Find the corresponding DayContribution by date
                    day_obj = next(
                        (dc for dc in calendar.days if dc.date == d["date"]), None
                    )
                    if day_obj:
                        col.append(day_obj)
                if col:
                    calendar_cols.append(col)
        else:
            # Fallback: group by 7 (less accurate alignment)
            current_col = []
            for day in calendar.days:
                current_col.append(day)
                if len(current_col) == 7:
                    calendar_cols.append(current_col)
                    current_col = []
            if current_col:
                calendar_cols.append(current_col)

    has_final_lines = any(r.final_lines is not None for r in summary.repos)

    template = Template(DASHBOARD_TEMPLATE)
    html = template.render(
        summary=summary,
        username=username,
        calendar=calendar,
        calendar_cols=calendar_cols,
        has_final_lines=has_final_lines,
    )

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8")
    return str(output)
