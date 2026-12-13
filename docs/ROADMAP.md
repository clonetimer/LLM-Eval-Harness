# Roadmap

## P0 — Foundation and Inspect AI integration

**Implemented**
- Project charter, architecture, and integration boundaries.
- Per-item audit records with input/output fingerprints and explicit scored/unscored/error states.
- Inspect AI 0.3.297 deterministic Gold scorer and Agent task scorer.
- CI core and Inspect integration jobs.

**Still required**
- Full migration of the original `gold_first_eval` kernel: contract, metric registry, scoring, leakage, provenance, board, pipeline, PHM pack, CLI, and original regression suite.
- Complete cross-platform transitive dependency lock.
- End-to-end Inspect task with a configured model provider, Inspect log export, independent audit recomputation, and publication-gate negative test.

## P1 — General content evaluation

**Implemented**
- Versioned Rubrics with criterion definitions, weights, anchors, and evidence requirements.
- Weighted scoring with explicit criterion coverage; required evidence is checked against supplied source text.
- Provider-agnostic asynchronous judge orchestration with timeout and unique judge identities.
- OpenAI-compatible Chat Completions judge backend (optional `providers` extra), JSON-mode response validation, and untrusted-input framing.
- Independent-family judge panel reduction and explicit disagreement state.
- Human/expert anchor calibration report and exact agreement.

**Still required**
- Pairwise preference aggregation and position-bias controls.
- Calibration dataset management, adjudication workflow, and richer inter-rater statistics.
- Additional provider adapters and prompt-injection red-team tests.

## P2 — Agent task evaluation

**Implemented**
- Framework-neutral ordered tool events and success/error/rejected/unknown outcomes.
- Inspect-style tool message extraction with call/result pairing.
- Inspect-native Agent task Scorer that requires an environment-verified task outcome rather than agent self-report.

**Still required**
- Full Inspect Task/Agent sample with real multi-turn tool transcript, replay metadata, and end-to-end log validation.
- Constraint adherence, recovery, policy compliance, and side-effect validation metrics.
- Environment fixture library and deterministic replay harness.

## P3 — Analysis and reporting

**Implemented**
- Deterministic bootstrap confidence intervals and paired model comparisons with strict case-id matching.
- Cohen's kappa, exact agreement, and subgroup summaries.
- Machine-readable per-item audit aggregation and publication gate.
- Static HTML summary and per-item audit report with HTML escaping.

**Still required**
- Multiple-comparison controls, stratified/bootstrap options, and compatible-run enforcement.
- Dataset-level benchmark versioning and richer audit bundle export.

## P4 — Visual evaluation workbench

**Implemented first vertical slice**
- Optional Streamlit local dashboard.
- JSONL upload, model/status filters, coverage and score summaries, publication-gate status.
- Model comparison chart, paired comparison, per-item table, evidence/rationale inspection, and CSV export.
- CLI commands for static HTML reports and launching the dashboard.

**Still required**
- Dataset and rubric authoring/management.
- Run launch and live status integration with Inspect.
- Per-item trajectory timeline, judge disagreement review, adjudication controls.
- Persistent run registry, downloadable audit bundle, and usability/accessibility review.

## Release policy

The dashboard and reporting tools are evaluation interfaces, not substitutes for the audit kernel. A run is publishable only when its underlying per-item records, provenance, coverage, compatibility, and release gates pass.

No public leaderboard or training-time optimization loop until P0/P1 trust and reproducibility criteria are complete.
