# Roadmap

## P0 — Foundation and Inspect AI integration

**Completed in the current Draft PR**
- Project charter, architecture, and integration boundaries.
- Initial audit record and deterministic aggregation with explicit scored/unscored/error states.
- Rubric definitions, weighted scoring, evidence quote verification, and independent-family judge panel reduction.
- Framework-neutral Agent tool trace normalization and deterministic tool outcome metrics.
- Inspect AI deterministic Gold exact-match Scorer adapter.
- CI core and Inspect integration jobs; Inspect AI 0.3.297 is pinned as an optional dependency.

**Still required before P0 can close**
- Migrate the complete original `gold_first_eval` kernel: contract, metric registry, scoring, leakage, provenance, board, pipeline, PHM pack, CLI, and original regression suite.
- Preserve and reconcile the original `uv.lock` with the Inspect AI optional dependency; the current pyproject pins the Inspect version but does not yet provide a complete transitive lock for every supported platform.
- Run an end-to-end Inspect task with a configured model provider, export the Inspect log, and verify the per-item audit export and publication gate.
- Add integration tests for negative Gold cases, invalid targets, and scorer error handling.

**Exit gate:** full legacy kernel regression passes; clean install; pinned dependency resolution; Inspect runtime task succeeds; content and Agent examples execute; per-item audit and aggregation reproduce; publish-gate negative tests pass.

## P1 — General content evaluation
- Versioned Rubrics with criterion-level definitions, weights, anchors, and evidence requirements.
- Deterministic checks and evidence/citation validation.
- LLM-as-a-Judge adapter with blinded pairwise and pointwise protocols.
- Independent judge panel, disagreement detection, and adjudication queue.
- Human anchor set and calibration report.

**Current implementation slice:** rubric contracts, weighted aggregation, evidence quote verification, and conservative two-family judge reduction are present. Provider-backed judge calls and human calibration are not implemented.

## P2 — Agent task evaluation
- Inspect task/solver/scorer interoperability.
- Ordered tool-call trace schema and tool outcome validation.
- Task success, constraint adherence, recovery, and trajectory metrics.
- Environment-aware task fixtures and reproducible replay metadata.

**Current implementation slice:** framework-neutral ordered tool events and success/error/rejected/unknown outcome accounting are present. Inspect-native trajectory extraction, replay, and end-to-end Agent tasks remain open.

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
