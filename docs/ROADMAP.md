# Roadmap

## P0 — Foundation and Inspect AI integration
- Normalize the Gold-first kernel into a reusable Python package.
- Define dataset, case, rubric, metric, run manifest, per-item result, and publication contracts.
- Implement Inspect AI scorer adapters for deterministic Gold and rubric/judge results.
- Add agent trajectory normalization and task-level scoring.
- Establish CI, examples, and reproducible smoke tests.

**Exit gate:** clean install, core tests, Inspect runtime smoke, content example, agent example, audit export, and publish-gate negative test all pass.

## P1 — General content evaluation
- Versioned rubrics and criterion-level anchors.
- Deterministic checks, evidence/citation validation, and structured output validation.
- LLM-as-a-Judge adapter with blinded pairwise and pointwise protocols.
- Two-judge disagreement detection and adjudication queue.
- Human anchor set and calibration report.

**Exit gate:** every criterion has an operational definition, scoring anchors, evidence policy, and missing-data behavior.

## P2 — Agent task evaluation
- Inspect task/solver/scorer interoperability.
- Ordered tool-call trace schema and tool outcome validation.
- Task success, constraint adherence, recovery, and trajectory metrics.
- Environment-aware task fixtures and reproducible replay metadata.

**Exit gate:** successful, failed, unsafe, and partially completed trajectories are distinguished in item-level records.

## P3 — Analysis and reporting
- Per-item audit viewer data model and machine-readable reports.
- Confidence intervals, bootstrap comparisons, judge agreement, and subgroup analysis.
- Compatible-run comparison rules and benchmark versioning.

## P4 — Release and governance
- CI release gates, signed manifests, dataset/rubric fingerprints, and release artifacts.
- Documentation, examples, migration guide, and versioned release process.

## Non-goals until P0/P1 are stable
- Polished web UI.
- Public leaderboard.
- Training-time optimization loops.
