"""Dependency-free HTML audit report renderer for the first evaluation workbench slice."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from html import escape

from .audit import ItemAudit, aggregate


def render_html_report(records: Iterable[ItemAudit], *, title: str = "LLM Evaluation Report") -> str:
    rows = list(records)
    if not rows:
        raise ValueError("cannot render an empty evaluation report")

    grouped: dict[str, list[ItemAudit]] = defaultdict(list)
    for row in rows:
        grouped[row.model].append(row)

    summary_rows = []
    for model, model_rows in sorted(grouped.items()):
        summary = aggregate(model_rows)
        mean_score = "—" if summary["mean_score"] is None else f"{summary['mean_score']:.4f}"
        summary_rows.append(
            "<tr>"
            f"<td>{escape(model)}</td>"
            f"<td>{summary['n_total']}</td>"
            f"<td>{summary['n_scored']}</td>"
            f"<td>{summary['coverage']:.1%}</td>"
            f"<td>{mean_score}</td>"
            "</tr>"
        )

    item_rows = []
    for row in rows:
        score = "—" if row.score is None else f"{row.score:.4f}"
        item_rows.append(
            "<tr>"
            f"<td>{escape(row.model)}</td>"
            f"<td>{escape(row.case_id)}</td>"
            f"<td>{escape(row.status)}</td>"
            f"<td>{score}</td>"
            f"<td>{escape(row.rubric_version)}</td>"
            f"<td>{escape(row.rationale)}</td>"
            "</tr>"
        )

    safe_title = escape(title)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{safe_title}</title>
<style>
:root {{ color-scheme: light dark; font-family: Inter, ui-sans-serif, system-ui, sans-serif; }}
body {{ max-width: 1100px; margin: 2rem auto; padding: 0 1rem; line-height: 1.5; }}
h1 {{ margin-bottom: .25rem; }}
.muted {{ opacity: .7; }}
table {{ border-collapse: collapse; width: 100%; margin: 1rem 0 2rem; }}
th, td {{ border-bottom: 1px solid #8886; padding: .55rem .65rem; text-align: left; vertical-align: top; }}
th {{ font-weight: 650; }}
code {{ overflow-wrap: anywhere; }}
</style>
</head>
<body>
<h1>{safe_title}</h1>
<p class="muted">Per-item audit is authoritative. Unscored items are excluded from the mean and remain visible as coverage gaps.</p>
<h2>Model summary</h2>
<table>
<thead><tr><th>Model</th><th>Items</th><th>Scored</th><th>Coverage</th><th>Mean score</th></tr></thead>
<tbody>{''.join(summary_rows)}</tbody>
</table>
<h2>Per-item audit</h2>
<table>
<thead><tr><th>Model</th><th>Case</th><th>Status</th><th>Score</th><th>Rubric</th><th>Rationale</th></tr></thead>
<tbody>{''.join(item_rows)}</tbody>
</table>
</body>
</html>"""
