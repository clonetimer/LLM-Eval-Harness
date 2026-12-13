# Inspect AI Integration

## Responsibility split

Inspect AI owns task execution primitives (Task, Dataset, Solver, Scorer, evaluation orchestration). LLM-Eval-Harness owns evaluation contracts, Gold-first policy, per-item audit schema, provenance, aggregation, and publication gates.

## Adapter design

- Convert a Harness case into an Inspect Sample without discarding stable case identifiers or metadata.
- Implement Inspect Scorer adapters that return criterion-level metrics and preserve explanation/evidence in scorer metadata.
- Keep scoring functions deterministic when a Gold oracle or executable check exists.
- Keep judge-based scoring explicitly labeled as judge-derived, with model, prompt, rubric, and sampling metadata.
- Normalize Inspect samples and scorer outputs into the project's versioned per-item audit record.

## Content task

A content task evaluates a generated response against a versioned case contract and rubric. Gold checks run first. Rubric/judge criteria run only for dimensions not fully decidable by deterministic checks or where the rubric explicitly requires qualitative judgment.

## Agent task

An agent task retains the ordered interaction trajectory. Tool calls are not treated as successful merely because they were emitted: the record must include tool outcome, validation, and task-state effect where available.

## Compatibility policy

- Pin a tested Inspect AI version range in optional dependencies.
- Avoid depending on private Inspect internals.
- Add an integration smoke test against the minimum and latest supported versions.
- Preserve the framework-independent core so another Harness can be added without changing evaluation contracts.

## P0 validation

1. Import the adapter with the Inspect extra installed.
2. Execute one deterministic content sample.
3. Execute one agent sample with at least one successful and one failed tool event.
4. Export per-item audit records and verify aggregation.
5. Verify invalid provenance or missing required audit fields block publication.
