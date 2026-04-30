# models/report.py — HTML and JSON report generator
"""
ReportGenerator receives the fully-processed incident list and writes:
  • output/report.html  — styled HTML table for stakeholder review
  • output/summary.json — machine-readable JSON summary
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from typing import List

from utils.helpers import count_by_severity, count_by_type, sort_by_severity

# Absolute path to the output directory (sibling of models/)
_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "output")


class ReportGenerator:
    """Generates HTML and JSON reports from a list of processed incidents."""

    _SEVERITY_COLOUR = {
        "critical": "#ef4444",
        "high":     "#f97316",
        "medium":   "#eab308",
        "low":      "#22c55e",
    }

    _TYPE_ICON = {
        "NetworkIncident":  "🌐",
        "AppIncident":      "🖥",
        "SecurityIncident": "🔐",
        "Incident":         "📋",
    }

    def __init__(self, incidents: list):
        self.incidents  = sort_by_severity(incidents)   # critical → low
        self.generated  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        os.makedirs(_OUTPUT_DIR, exist_ok=True)

    # ── HTML ─────────────────────────────────────────────────────────────────

    def generate_html(self, filename: str = "report.html") -> str:
        """Write a styled HTML report and return its absolute path."""
        path = os.path.join(_OUTPUT_DIR, filename)
        html = self._build_html()
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(html)
        return path

    def _build_html(self) -> str:
        rows        = "\n".join(self._row(inc) for inc in self.incidents)
        by_sev      = count_by_severity(self.incidents)
        by_type     = count_by_type(self.incidents)
        total       = len(self.incidents)

        _default_colour = "#6b7280"
        sev_badges  = " ".join(
            '<span class="badge" style="background:{};">{}: {}</span>'.format(
                self._SEVERITY_COLOUR.get(s, _default_colour), s.capitalize(), c
            )
            for s, c in sorted(by_sev.items(),
                               key=lambda x: ["critical","high","medium","low"].index(x[0])
                               if x[0] in ["critical","high","medium","low"] else 99)
        )

        type_badges = " ".join(
            f'<span class="badge badge-type">{self._TYPE_ICON.get(t, "📋")} {t}: {c}</span>'
            for t, c in by_type.items()
        )

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>IT Incident Triage Report</title>
  <link rel="preconnect" href="https://fonts.googleapis.com"/>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Syne:wght@400;600;800&display=swap" rel="stylesheet"/>
  <style>
    :root {{
      --bg:        #0b0f1a;
      --surface:   #111827;
      --border:    #1f2937;
      --text:      #e5e7eb;
      --muted:     #6b7280;
      --accent:    #38bdf8;
      --critical:  #ef4444;
      --high:      #f97316;
      --medium:    #eab308;
      --low:       #22c55e;
    }}
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Syne', sans-serif;
      background: var(--bg);
      color: var(--text);
      padding: 2rem;
      min-height: 100vh;
    }}

    /* ── Header ── */
    .header {{
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      border-bottom: 2px solid var(--accent);
      padding-bottom: 1.25rem;
      margin-bottom: 2rem;
    }}
    .header h1 {{
      font-size: 2rem;
      font-weight: 800;
      letter-spacing: -0.03em;
    }}
    .header h1 span {{ color: var(--accent); }}
    .header .meta {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.72rem;
      color: var(--muted);
      text-align: right;
    }}

    /* ── Summary cards ── */
    .summary {{
      display: flex;
      gap: 1rem;
      flex-wrap: wrap;
      margin-bottom: 2rem;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1.1rem 1.5rem;
      min-width: 130px;
    }}
    .card .value {{
      font-size: 2.2rem;
      font-weight: 800;
      line-height: 1;
    }}
    .card .label {{
      font-size: 0.7rem;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: 0.1em;
      margin-top: 0.3rem;
    }}

    /* ── Badges ── */
    .badges {{ display: flex; gap: 0.6rem; flex-wrap: wrap; margin-bottom: 2rem; }}
    .badge {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.7rem;
      font-weight: 600;
      color: #fff;
      border-radius: 4px;
      padding: 0.25rem 0.6rem;
    }}
    .badge-type {{
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--text);
    }}

    /* ── Table ── */
    .table-wrap {{
      overflow-x: auto;
      border-radius: 10px;
      border: 1px solid var(--border);
    }}
    table {{ width: 100%; border-collapse: collapse; }}
    thead tr {{
      background: var(--surface);
      font-size: 0.68rem;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      color: var(--muted);
    }}
    th, td {{ padding: 0.85rem 1rem; text-align: left; }}
    th {{ border-bottom: 1px solid var(--border); white-space: nowrap; }}
    tbody tr {{ border-bottom: 1px solid var(--border); transition: background 0.15s; }}
    tbody tr:last-child {{ border-bottom: none; }}
    tbody tr:hover {{ background: rgba(56,189,248,.04); }}

    .id-cell {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.78rem;
      color: var(--accent);
    }}
    .title-cell {{ font-size: 0.88rem; max-width: 280px; }}
    .desc-cell {{
      font-size: 0.78rem;
      color: var(--muted);
      max-width: 220px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .sev-pill {{
      display: inline-block;
      padding: 0.18rem 0.55rem;
      border-radius: 3px;
      font-size: 0.65rem;
      font-family: 'JetBrains Mono', monospace;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: #fff;
    }}
    .type-cell {{ font-size: 0.8rem; white-space: nowrap; }}
    .ticket-cell {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.72rem;
      color: var(--muted);
      white-space: pre-line;
    }}

    /* ── Footer ── */
    footer {{
      margin-top: 2rem;
      font-size: 0.7rem;
      color: var(--muted);
      font-family: 'JetBrains Mono', monospace;
      text-align: center;
    }}
  </style>
</head>
<body>
  <div class="header">
    <h1>IT Incident <span>Auto-Triage</span> Report</h1>
    <div class="meta">
      Generated: {self.generated}<br/>
      Total incidents: {total}
    </div>
  </div>

  <!-- Summary cards -->
  <div class="summary">
    <div class="card">
      <div class="value">{total}</div>
      <div class="label">Total</div>
    </div>
    <div class="card">
      <div class="value" style="color:var(--critical);">{by_sev.get("critical", 0)}</div>
      <div class="label">Critical</div>
    </div>
    <div class="card">
      <div class="value" style="color:var(--high);">{by_sev.get("high", 0)}</div>
      <div class="label">High</div>
    </div>
    <div class="card">
      <div class="value" style="color:var(--medium);">{by_sev.get("medium", 0)}</div>
      <div class="label">Medium</div>
    </div>
    <div class="card">
      <div class="value" style="color:var(--low);">{by_sev.get("low", 0)}</div>
      <div class="label">Low</div>
    </div>
  </div>

  <!-- Severity badges -->
  <div class="badges">{sev_badges}</div>
  <!-- Type badges -->
  <div class="badges">{type_badges}</div>

  <!-- Main table -->
  <div class="table-wrap">
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Title</th>
          <th>Description</th>
          <th>Type</th>
          <th>Severity</th>
          <th>Team</th>
          <th>Reporter</th>
          <th>Timestamp</th>
          <th>Tickets</th>
        </tr>
      </thead>
      <tbody>
        {rows}
      </tbody>
    </table>
  </div>

  <footer>IT Incident Auto-Triage &amp; Tracker · Python Training Project</footer>
</body>
</html>"""

    def _row(self, inc) -> str:
        sev_colour = self._SEVERITY_COLOUR.get(inc.severity, "#6b7280")
        type_icon  = self._TYPE_ICON.get(type(inc).__name__, "📋")
        tickets    = "\n".join(
            f"{platform.upper()}: {tid}"
            for platform, tid in inc.ticket_ids.items()
        ) or "—"
        # Truncate description for the table
        desc_short = (inc.description[:70] + "…") if len(inc.description) > 70 else inc.description

        return (
            f'<tr>'
            f'<td class="id-cell">{inc.id}</td>'
            f'<td class="title-cell">{inc.title}</td>'
            f'<td class="desc-cell" title="{inc.description}">{desc_short}</td>'
            f'<td class="type-cell">{type_icon} {type(inc).__name__}</td>'
            f'<td><span class="sev-pill" style="background:{sev_colour};">{inc.severity}</span></td>'
            f'<td style="font-size:0.8rem">{inc.assigned_team}</td>'
            f'<td style="font-size:0.78rem;color:var(--muted)">{inc.reported_by}</td>'
            f'<td style="font-size:0.72rem;font-family:\'JetBrains Mono\',monospace;'
            f'color:var(--muted)">{inc.timestamp[:16]}</td>'
            f'<td class="ticket-cell">{tickets}</td>'
            f'</tr>'
        )

    # ── JSON ─────────────────────────────────────────────────────────────────

    def export_json(self, filename: str = "summary.json") -> str:
        """Write a JSON summary and return its absolute path."""
        path = os.path.join(_OUTPUT_DIR, filename)
        summary = {
            "generated":   self.generated,
            "total":       len(self.incidents),
            "by_severity": count_by_severity(self.incidents),
            "by_type":     count_by_type(self.incidents),
            "incidents": [
                {
                    "id":            inc.id,
                    "title":         inc.title,
                    "type":          type(inc).__name__,
                    "severity":      inc.severity,
                    "assigned_team": inc.assigned_team,
                    "ticket_ids":    inc.ticket_ids,
                }
                for inc in self.incidents
            ],
        }
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)
        return path
