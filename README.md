# LLM-Eval-Harness

Gold-first evaluation infrastructure for general LLM content and agent tasks, with native Inspect AI integration.

## Principles

- Gold-first: deterministic gold and executable checks take precedence where available.
- Per-item auditability: every score must be traceable to the input, output, rubric, judge, evidence, and scorer version.
- Explicit uncertainty: unavailable or unscored metrics are not silently converted to zero.
- Release gates: incomplete provenance, invalid contracts, leakage findings, or failed audit checks block publication.
- Inspect AI integration: use Inspect for task execution and scoring integration while keeping the evaluation kernel framework-independent.

## Initial scope

1. General content evaluation: correctness, completeness, reasoning, evidence, instruction following, domain quality, safety, robustness, and consistency.
2. Agent task evaluation: task completion, tool-use validity, trajectory quality, policy compliance, and final-answer quality.
3. Audit and governance: immutable run manifests, per-item records, metric/rubric versions, reproducible aggregation, and publish gates.

## Development status

The current branch contains the repository charter, initial audit/rubric/agent primitives, and an Inspect AI deterministic Gold scorer adapter. It does **not** yet contain the full migration of the original `gold_first_eval` package (contract, metrics, scoring, leakage, provenance, board, pipeline, and PHM pack). That migration remains a P0 requirement; the project must not be described as feature-complete until it is committed and tested.

See [Project Charter](docs/PROJECT_CHARTER.md), [Architecture](docs/ARCHITECTURE.md), [Roadmap](docs/ROADMAP.md), and [Inspect Integration](docs/INSPECT_INTEGRATION.md).
