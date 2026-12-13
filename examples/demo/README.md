# Demo evaluation run

This synthetic dataset demonstrates per-item audit import, model comparison, explicit unscored status, and the local workbench.

Run from the repository root:

```bash
llm-eval report --input examples/demo/per_item.jsonl --output examples/demo/report.html
llm-eval dashboard
```

Install the dashboard extra first with `pip install -e ".[dashboard]"`.

The scores are illustrative fixtures, not benchmark results and not claims about real models.
