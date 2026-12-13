# Roadmap

## P0 — Foundation and Inspect AI integration

**Completed in the current Draft PR**
- Project charter, architecture, and integration boundaries.
- Initial audit record and deterministic aggregation with explicit scored/unscored/error states.
- Rubric definitions, weighted scoring, evidence quote verification, and independent-family judge panel reduction.
- Framework-neutral Agent tool trace normalization and deterministic tool outcome metrics.
- Inspect AI deterministic Gold exact-match Scorer adapter.
- Inspect-native Agent task Scorer using environment-verified outcomes and sample metadata.
- CI core and Inspect integration jobs; Inspect AI 0.3.297 is pinned as an optional dependency.

**Still required before P0 can close**
- Migrate the complete original `gold_first_eval` kernel: contract, metric registry, scoring, leakage, provenance, board, pipeline, PHM pack, CLI, and original regression suite.
- Preserve and reconcile the original `uv.lock` with the Inspect AI optional dependency; the current pyproject pins the Inspect version but does not yet provide a complete transitive lock for every supported platform.
- Run an end-to-end Inspect task with a configured model provider, export the Inspect log, and verify the per-item audit export and publication gate.
- Add integration tests for negative Gold cases, invalid targets, and scorer error handling.

**Exit gate:** full legacy kernel regression passes; clean install; pinned dependency resolution; Inspect runtime task succeeds; content and Agent examples execute; per-item audit and aggregation reproduce; publish-gate negative tests pass.

## P1 — General content evaluation

**Implemented slice**
- Versioned Rubrics with criterion-level definitions, weights, and evidence requirements.
- Weighted scoring with explicit criterion coverage.
- Evidence quote verification against supplied source text.
- Independent-family judge panel reduction and disagreement detection.

**Remaining**
- Provider-backed LLM-as-a-Judge adapters.
- Blinded pairwise and pointwise protocols.
- Judge prompt/model version provenance, calibration, and adjudication queue.
- Human anchor set and inter-rater agreement.

## P2 — Agent task evaluation

**Implemented slice**
- Framework-neutral ordered tool events.
- Explicit successful, failed, rejected, and unknown tool outcomes.
- Task-success and tool-success profile metrics.

**Remaining**
- Extract tool events from declared Inspect Sample metadata; validate a full task log with actual tool transcript events.
- Constraint adherence, recovery, and policy-compliance scoring.
- Environment-aware task fixtures and reproducible replay metadata.
- End-to-end multi-turn Agent task with successful and failed tool calls.

## P3 — Analysis and reporting

**Implemented slice**
- Deterministic bootstrap confidence intervals and paired model comparison.
- Paired model comparison with strict case-id matching.
- Machine-readable per-item audit aggregation.
- Static HTML summary and per-item report with HTML escaping (first non-interactive workbench artifact).

**Remaining**
- Judge agreement statistics, subgroup analysis, and benchmark compatibility rules.
- Persisted report artifacts and CLI export workflow.

## P4 — Visual evaluation workbench

**Planned**
- Dataset and rubric management.
- Evaluation run launch and status.
- Model comparison and confidence interval charts.
- Per-item evidence/trajectory inspection.
- Publish-gate review and downloadable audit bundle.

The static HTML report is a first reporting artifact, not yet the interactive workbench.

## Non-goals until P0/P1 are stable
- Public leaderboard.
- Training-time optimization loops.
