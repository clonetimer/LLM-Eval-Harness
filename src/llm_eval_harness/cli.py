"""Command-line entry points for reports and the local evaluation workbench."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from .audit import ItemAudit
from .report import render_html_report


def load_audit_jsonl(path: str | Path) -> list[ItemAudit]:
    records: list[ItemAudit] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                raw: dict[str, Any] = json.loads(line)
                records.append(ItemAudit(
                    case_id=raw["case_id"],
                    model=raw["model"],
                    output=raw["output"],
                    input_text=raw.get("input_text", ""),
                    rubric_version=raw["rubric_version"],
                    scorer_version=raw["scorer_version"],
                    status=raw["status"],
                    score=raw.get("score"),
                    evidence=tuple(raw.get("evidence", [])),
                    rationale=raw.get("rationale", ""),
                    generation_config=raw.get("generation_config", {}),
                    judge_id=raw.get("judge_id"),
                    judge_family=raw.get("judge_family"),
                    metadata=raw.get("metadata", {}),
                ))
            except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
                raise ValueError(f"invalid audit record at line {line_number}: {exc}") from exc
    if not records:
        raise ValueError("input contains no audit records")
    return records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="llm-eval")
    subparsers = parser.add_subparsers(dest="command", required=True)

    report = subparsers.add_parser("report", help="render a static HTML audit report")
    report.add_argument("--input", required=True, help="per-item audit JSONL")
    report.add_argument("--output", required=True, help="output HTML path")
    report.add_argument("--title", default="LLM Evaluation Report")

    dashboard = subparsers.add_parser("dashboard", help="launch the local Streamlit workbench")
    dashboard.add_argument("--port", type=int, default=8501)

    args = parser.parse_args(argv)
    if args.command == "report":
        records = load_audit_jsonl(args.input)
        Path(args.output).write_text(
            render_html_report(records, title=args.title), encoding="utf-8"
        )
        print(f"Wrote {args.output} ({len(records)} audit records)")
        return 0

    app_path = Path(__file__).with_name("dashboard_app.py")
    try:
        import streamlit  # noqa: F401
    except ImportError:
        parser.error("Install the dashboard extra: pip install -e '.[dashboard]'")
    return subprocess.call([
        sys.executable, "-m", "streamlit", "run", str(app_path),
        "--server.port", str(args.port),
    ])


if __name__ == "__main__":
    raise SystemExit(main())
