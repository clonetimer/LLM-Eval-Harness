# Roadmap

## P0 — Original Gold-first kernel migration and Inspect AI foundation

**Recovered and independently verified (2026-12-13)**
- Original `gold_first_eval.zip` recovered from the active runtime; SHA-256 recorded in `docs/ORIGINAL_GOLD_FIRST_KERNEL_AUDIT.md`.
- Original zero-dependency regression runner: 41/41 passed.
- Original standalone `tools/verify_board.py`: 160 rows, four model aggregates independently recomputed exactly from the published per-item CSV.
- Source inventory and per-file SHA-256 recorded for the original Python modules and tests.
- Original archive's `.venv`, bytecode/cache, and placeholder Git metadata are excluded from the clean source handoff.

**Current repository integration**
- Inspect AI 0.3.297 deterministic Gold scorer and Agent scorer.
- CI verifies Inspect import and scorer execution.
- New audit/rubric/trace/report primitives exist alongside the original-kernel audit.

**Still required — P0 remains OPEN**
- Commit the original package modules as importable source in this repository: contract, kernel metrics/leakage/provenance/scoring/board, pipeline, CLI, PHM bearing pack, classifier, and baselines.
- Migrate and run the original 41-test runner in repository CI, not only in the recovered local source tree.
- Integrate the original independent board verifier and its tamper-negative controls into CI.
- Reconcile the original `uv.lock` with the repository's Inspect, dashboard, and provider extras; generate a current complete lock with a supported uv version and verify clean installs.
- Execute an end-to-end Inspect evaluation with a configured model provider, export the Inspect log, independently reconstruct per-item audit, and verify publication-gate negative cases.

**P0 exit gate:** original package importable from a clean checkout; original 41/41 regression passes in CI; independent verifier passes and catches tampering; lock reproducible; Inspect task log is independently audited.

## P1 — General content evaluation

**Implemented**
- Versioned Rubric/Criterion contracts, weighted scoring, explicit criterion coverage.
- Evidence quote verification against declared source text.
- Async, provider-agnostic judge orchestration with timeout and unique judge identities.
- OpenAI-compatible Chat Completions judge backend (mocked HTTP test; no live key required).
- Independent-family judge panel reduction and explicit disagreement state.
- Human/expert anchor calibration, exact agreement, Cohen's kappa.
- Seeded randomized pairwise assignment, candidate/display mapping, position-bias report, and candidate win matrix.
- Strict Rubric JSON import/export and workbench preview.

**Still required**
- Pairwise preference aggregation with position-bias correction and Bradley–Terry/other declared ranking model.
- Calibration set versioning, blinded human adjudication queue, and prompt-injection red-team suite.
- Full pairwise aggregation/ranking model and randomized balanced position crossover campaign.
- External provider live smoke test under a controlled key and budget.

## P2 — Agent task evaluation

**Implemented**
- Inspect-native Agent Scorer requires environment-verified `task_success`; agent self-report is not accepted as ground truth.
- Inspect-style tool call/result extraction and ordered event accounting.
- Success/error/rejected/unknown outcomes.
- Trace policy: allowed/forbidden/required tools, max-call budget, all-calls-success policy, and final-answer requirement.
- Recovery-after-error metric; policy results are retained in per-item audit metadata.
- Workbench displays tool trajectory and policy violations.

**Still required**
- End-to-end multi-turn Inspect task with an actual agent solver and real tool execution.
- Environment fixture/replay and side-effect verification.
- Agent Scorer now blocks a successful environment task score when a declared trace policy fails.
- More robust constraint adherence, side-effect verification, recovery quality, and task-specific acceptance contracts.

## P3 — Statistics and reporting

**Implemented**
- Deterministic bootstrap confidence intervals and paired model comparison with strict case-ID matching.
- Stratified bootstrap preserving predeclared subgroup sizes.
- Holm step-down multiple-comparison correction.
- Exact agreement, Cohen's kappa, and subgroup score summaries.
- Machine-readable per-item audit aggregation, content fingerprints, and publication gate.
- Static HTML report with escaped untrusted content.

**Still required**
- Immutable DatasetManifest and RunManifest with canonical SHA-256 fingerprint.
- Strict comparison compatibility checks across dataset version/split/content/item IDs, Rubric, scorer, judge config and pack fingerprint.
- Run manifest JSON parser and provenance display in the workbench.
- Run-level compatibility checks integrated into paired comparison and report generation.
- Confidence interval and multiple-comparison reporting integrated into the workbench.
- Bootstrap for paired/clustered task-level data and explicit handling of repeated responses.
- Richer benchmark registry and exportable audit bundle.

## P4 — Visual evaluation workbench

**Implemented first vertical slice**
- Optional Streamlit dashboard with JSONL upload and model/status filtering.
- Coverage, scored count, mean score, and publication gate display.
- Model comparison chart and paired comparison.
- Per-item input/output/rationale/evidence inspection.
- Agent tool trajectory and policy violation display.
- Optional Rubric JSON upload, strict validation, preview, and normalized export.
- Filtered CSV and JSONL export.
- CLI for static HTML report and dashboard launch.
- Synthetic demo dataset.

**Still required**
- Dataset registry and split/leakage manifest management.
- Upload and inspect versioned run provenance manifest.
- Rubric authoring/versioning workflow beyond upload/preview.
- Inspect evaluation launch, live run status, and log import.
- Judge disagreement/adjudication queue and multi-turn trajectory timeline.
- Persistent run registry, complete downloadable audit bundle, and usability/accessibility review.

## Release policy

The workbench is a review interface, not the authority for scoring. The original Gold-first kernel, per-item audit records, provenance, compatibility, leakage checks, and release gates remain authoritative.

No merge to `main` or public release until P0 exit criteria pass.


## P1–P3 follow-up — 2026-12-13

### P1 judge evidence integrity
- LLM judge results are schema-validated.
- When a Rubric criterion requires evidence, every judge must provide at least one non-empty quotation.
- Each quotation must be an exact substring of the candidate response; fabricated or missing evidence rejects the judge result.
- This is a source-grounding check, not a proof that the quoted source supports the claim. Semantic entailment remains a separate review dimension.

### P3 protocol-safe paired comparison
- Dataset and run fingerprints now validate hexadecimal SHA-256 syntax, not only digest length.
- Comparison compatibility includes generation configuration as well as dataset content, split, item IDs, Rubric, scorer, judge configuration, and pack fingerprint.
- `paired_run_comparison` requires exact manifest item coverage for both models and validates all scores.
- The existing dashboard still has a single-manifest upload path; multi-run compatibility enforcement in the UI remains a follow-up.

### Current scope boundary
- P1–P3 remain implementation slices, not final research-grade acceptance.
- The original Gold-first source migration and CI integration remain separate P0 blockers.


## P1–P3 reliability follow-up — 2026-12-13

### P1
- Added regularized Bradley–Terry ranking from pairwise outcomes.
- Symmetric pseudo-win prior handles complete-separation cases where the unregularized MLE diverges.
- Disconnected comparison graphs are rejected as non-identifiable.
- Pairwise crossover decision and judge evidence quote validation remain in place.

### P2
- Inspect message extraction now handles nested tool-call collections and correlates tool results using `tool_call_id`.
- Strict all-calls-success policy fails closed on `unknown` outcomes as well as explicit errors/rejections.
- Recovery requires a later successful retry of the same tool with matching arguments.
- Agent traces can carry environment-observed side effects; task policies can require explicit effects.

### P3
- Added paired stratified bootstrap model comparison using case-level paired deltas.
- Strata are predeclared and must cover exactly the same case IDs as both model score sets.
- Existing Holm correction and run compatibility checks remain available.

### CI
- Earlier P1/P2/P3 follow-up had one Core failure: unregularized Bradley–Terry does not have a finite MLE under complete separation.
- Added a symmetric pseudo-win prior to make the estimator finite for observed pairs.
- The regularized solver and new P1–P3 tests are awaiting the current CI run; no acceptance claim until that run completes.


## P1–P3 follow-up — 2026-12-13 (calibration, Agent contracts, inference)

### P1 — Calibration and adjudication
- Added criterion-stratified calibration summaries so aggregate calibration cannot hide a weak criterion.
- Added a deterministic adjudication queue builder that selects case/criterion rows whose judge score spread exceeds a configured threshold, retaining judge scores and evidence quotations.
- Existing exact evidence quotation validation, position crossover, and regularized Bradley–Terry ranking remain.

### P2 — Stronger Agent task contracts
- Added per-tool call budgets.
- Added ordered required-tool sequence checks.
- Existing required effects are sourced from environment-observed effects, not the Agent's final answer.
- Strict tool success still fails closed on unresolved outcomes.

### P3 — Paired inference
- Added a seeded paired sign-flip permutation test.
- Reports paired mean delta, two-sided randomization p-value, and Cohen's dz effect size.
- Added regression tests for deterministic results and case-pair validation.

### Validation status
- The implementation commits have triggered GitHub Actions.
- The latest run must complete before claiming these additions pass CI.
- These statistics are descriptive/inferential primitives; they do not replace preregistered analysis design or human calibration review.
