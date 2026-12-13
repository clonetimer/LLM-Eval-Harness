# LLM-Eval-Harness

Gold-first evaluation infrastructure for general LLM content and Agent tasks, with native Inspect AI integration.

## Principles

- Gold-first: deterministic gold and executable checks take precedence where available.
- Per-item auditability: every score is traceable to input/output fingerprints, rubric, judge, evidence, and scorer version.
- Explicit uncertainty: unavailable or unscored metrics are not silently converted to zero.
- Release gates: incomplete provenance, invalid contracts, leakage findings, or failed audit checks block publication.
- Inspect AI integration: Inspect owns task execution; this project owns the framework-independent evaluation and audit layer.

## Install

Core:
```bash
pip install -e ".[dev]"
```

Inspect AI:
```bash
pip install -e ".[inspect]"
```

LLM judge provider adapter:
```bash
pip install -e ".[providers]"
```

Local dashboard:
```bash
pip install -e ".[dashboard]"
llm-eval dashboard --port 8501
```

Render a static audit report:
```bash
llm-eval report --input per_item.jsonl --output report.html
```

## Current scope

1. General content evaluation: correctness, completeness, reasoning, evidence, instruction following, domain quality, safety, robustness, and consistency.
2. Agent task evaluation: task completion, tool-use validity, trajectory quality, policy compliance, and final-answer quality.
3. Audit and governance: immutable run manifests, per-item records, metric/rubric versions, reproducible aggregation, and publish gates.

## Development status

P1-P4 contain executable slices: Rubric/evidence scoring, asynchronous LLM judge orchestration, an OpenAI-compatible judge backend, seeded pairwise assignment and position-bias diagnostics, Inspect Agent trace extraction and policy scoring, bootstrap/stratified bootstrap and Holm correction, HTML reports, and a local Streamlit workbench with Rubric preview and trajectory inspection.

P0 is not yet closed. The original `gold_first_eval.zip` has been recovered and independently revalidated (41/41 original tests; independent per-item board recomputation passes), but its original modules and test runner are not yet committed as importable source in this repository. See `docs/ORIGINAL_GOLD_FIRST_KERNEL_AUDIT.md`. Full source migration, CI execution of the original runner/verifier, complete dependency lock, and end-to-end Inspect log audit remain required. Do not treat this repository as release-ready until those acceptance gates pass.

See [Project Charter](docs/PROJECT_CHARTER.md), [Architecture](docs/ARCHITECTURE.md), [Roadmap](docs/ROADMAP.md), and [Inspect Integration](docs/INSPECT_INTEGRATION.md).
