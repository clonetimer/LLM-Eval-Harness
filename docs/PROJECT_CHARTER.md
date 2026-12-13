# Project Charter

## Mission

Build an auditable, reproducible evaluation layer for large-language-model content and agent tasks. Inspect AI is the first execution-framework integration; the core contracts and audit model remain framework-independent.

## Scope

### In scope
- General content evaluation: factual correctness, completeness, reasoning quality, evidence support, instruction adherence, domain correctness, safety, robustness, and consistency.
- Agent evaluation: task success, tool-call validity, trajectory quality, recovery behavior, policy compliance, and final response quality.
- Gold-first scoring, per-item audit records, rubric/metric versioning, provenance, leakage checks, deterministic aggregation, and publication gates.
- Inspect AI Task / Solver / Scorer integration.

### Out of scope for the first release
- A hosted SaaS service or user/account management.
- A universal leaderboard that mixes incompatible datasets, rubrics, or model settings.
- Treating LLM-judge scores as objective ground truth.
- Automatic model training or fine-tuning.

## Evaluation hierarchy

1. Executable deterministic checks and validated Gold labels.
2. Evidence-based rubric scoring with explicit references to the response.
3. Independent LLM judges, with calibration and disagreement reporting.
4. Human adjudication and blind anchor sets.

A judge score never silently upgrades itself to Gold.

## Required per-item record

Each item records: dataset and case IDs, input hash, model identifier and generation configuration, raw output, rubric and metric versions, scorer/judge identity and version, score state, score value, evidence spans or tool events, rationale, warnings, and provenance.

## Release invariants

- Every aggregate is reproducible from per-item records.
- Missing, retired, or inapplicable metrics remain distinct from zero.
- A run cannot publish if required provenance, schema validation, audit coverage, or leakage gates fail.
- Comparisons require compatible evaluation contracts; incompatible runs are reported separately.
- Agent trajectories preserve ordered tool events and distinguish attempted, successful, and failed actions.

## Acceptance criteria for P0

- Clean install and deterministic core tests pass.
- Inspect AI integration imports and executes a minimal task/scorer smoke test.
- Content and agent examples run end-to-end.
- Per-item records and aggregate reports are emitted.
- Publish gate blocks intentionally invalid or incomplete runs.
- CI runs the same checks on pull requests.
