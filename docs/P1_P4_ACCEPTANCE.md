# P1–P4 Implementation and Acceptance Record

Date: 2026-12-13 (follow-up implementation)

Branch: `feat/inspect-ai-gold-first-foundation`

## P1 — General content evaluation

Implemented:
- Versioned Rubric and Criterion contracts with weights, anchors, and evidence requirements.
- Criterion-level results and weighted aggregation with explicit scoring coverage.
- Evidence quote verification against declared source text; evidence-required criteria cannot score when their evidence is absent or unverifiable.
- Async, provider-agnostic judge orchestration with timeout and unique judge identity checks.
- OpenAI-compatible Chat Completions backend using JSON response mode and an explicit untrusted-input boundary.
- Multi-family judge reduction with explicit `unscored` and `disagreement` outcomes.
- Human/expert anchor calibration using MAE and tolerance rate; exact agreement and Cohen's kappa helpers.

Validation:
- Mocked HTTP provider test passes without requiring a live provider key.
- Rubric missing-evidence, weighted-score, independent-family, and disagreement tests pass.

Not yet complete:
- Pairwise preference aggregation and position-bias experiments.
- Persistent calibration/anchor-set management and adjudication workflow.
- External provider live smoke test and prompt-injection red-team suite.

## P2 — Agent task evaluation

Implemented:
- Ordered tool event contract with explicit success/error/rejected/unknown outcomes.
- Inspect-style tool call/result pairing from message transcripts.
- Inspect-native Agent Scorer that requires an environment-verified `task_success` boolean; agent self-report is not accepted as task ground truth.
- Tool success/failure metrics preserved in per-item audit metadata.

Validation:
- Positive and negative Agent Scorer cases pass.
- Transcript extraction test confirms successful, failed, and unresolved tool calls are distinguished.

Not yet complete:
- End-to-end multi-turn Inspect task using a real agent solver and real tool execution.
- Environment fixture/replay, constraint adherence, recovery, side-effect and policy compliance metrics.

## P3 — Statistics and reporting

Implemented:
- Reproducible bootstrap mean confidence intervals.
- Paired model comparison with strict case-ID equality.
- Exact agreement, Cohen's kappa, and subgroup score summaries.
- Machine-readable per-item audit records and deterministic aggregate fingerprints.
- Static HTML report with HTML escaping and explicit coverage display.

Validation:
- Statistical tests verify deterministic bootstrap results, paired comparison rules, agreement, and subgroup summaries.
- HTML report tests verify empty-run rejection and escaping of untrusted model content.

Not yet complete:
- Stratified bootstrap, multiple-comparison handling, compatibility enforcement across dataset/rubric versions, and richer benchmark registry.

## P4 — Visual evaluation workbench

Implemented:
- Optional Streamlit local dashboard.
- JSONL upload and model/status filters.
- Coverage, scored count, mean score, and publication gate display.
- Model comparison table/chart and paired B−A comparison.
- Per-item audit table and case-level input/output/rationale/evidence inspection.
- Filtered CSV export.
- CLI: `llm-eval report` and `llm-eval dashboard`.
- Synthetic demo run under `examples/demo/per_item.jsonl`.

Validation:
- Dashboard dependency installation and Python compilation pass in CI.
- CLI/report tests pass.
- Demo fixture is explicitly labelled synthetic and is not benchmark evidence.

Not yet complete:
- Dataset/rubric editing, Inspect run launch/status, trajectory timeline, judge adjudication controls, persisted run registry, and downloadable audit bundle.

## CI evidence

GitHub Actions Run #123:
- Core: Ruff passed; 29 passed, 1 skipped, 5 deselected.
- Inspect integration: Inspect AI 0.3.297 import and 5 tests passed.
- Provider adapter: Ruff passed; 1 mocked HTTP test passed.
- Dashboard: compile and 4 tests passed.

Run URL: https://github.com/clonetimer/LLM-Eval-Harness/actions/runs/49075504570

## Release boundary

P1–P4 have working first implementation slices, but the project is not release-ready. P0 remains open until the complete original `gold_first_eval` kernel and regression suite are migrated, dependency locks are finalized, and a real Inspect model run is independently audited end-to-end.


## Follow-up implementation evidence

Additional P1-P4 code was added after the initial Run #123 acceptance:
- `judges.py`: deterministic randomized pairwise presentation, explicit candidate identity mapping, position-bias report, and win matrix.
- `agent_trace.py` and `inspect_adapter.py`: tool-use policy checks and recovery metrics carried into Inspect scorer audit metadata.
- `analysis.py`: stratified bootstrap and Holm multiple-comparison correction.
- `rubric_io.py` and `dashboard_app.py`: strict Rubric JSON import/export, preview, Agent trajectory display, and filtered JSONL export.

GitHub Actions Run #174 validates the follow-up code state:
- Core: Ruff passed; 39 passed, 1 skipped, 6 deselected.
- Inspect integration: Inspect AI 0.3.297 import passed; 6 tests passed.
- Provider adapter: Ruff passed; 1 mocked HTTP test passed.
- Dashboard: compile check passed; 4 CLI/report tests passed.

Run URL: https://github.com/clonetimer/LLM-Eval-Harness/actions/runs/49078378581

## P0 source recovery evidence

The original archive has now been recovered and re-run locally:
- Original archive SHA-256: `a135a67a9794b6196623bc72a19ea676492fa79b1058bbce3ca864fba81cf698`.
- Original runner: 41/41 passed.
- Independent board verifier: 160 rows, four model means exactly recomputed from `per_item.csv`.

This is source recovery and local reproduction only. The original modules/test runner have not yet been committed as importable project source, so P0 remains open.


## Latest P0–P4 follow-up (2026-12-13)

### Source audit correction
- The clean source-only handoff ZIP is 41/41 only after generating the omitted `examples/run1` board fixture using the documented CLI command.
- Immediate execution without generating fixtures is 38/41 because the three audit tests require `per_item.csv` and `board.json`.
- The clean handoff ZIP SHA-256 is recorded as `e5a2b6bf643a95dc28784f056a0f20fc3743b982a3f7233fbb9bbd279c9d7a39`. This differs from the separately referenced original archive digest. See `docs/ORIGINAL_GOLD_FIRST_KERNEL_AUDIT.md`.
- Original package files are still not committed as importable source in this repository; P0 remains open.

### P1
- Added strict pairwise randomized presentation and position-bias diagnostics in the earlier follow-up.
- Rubric JSON validation is available in the workbench.

### P2
- Agent task score now becomes zero when the environment reports task success but a declared trace policy fails. Policy violations are no longer merely advisory metadata.
- The Inspect scorer test asserts that a forbidden tool call blocks the score.

### P3
- Added immutable `DatasetManifest` and `RunManifest`.
- Added canonical manifest SHA-256 and strict compatibility comparison across dataset identity/version/split/content/item IDs, Rubric, scorer, judge config and pack fingerprint.
- Added strict JSON parsing for run manifests.

### P4
- Dashboard can upload, validate and inspect a run provenance manifest and export its normalized JSON.

These follow-up changes require the latest GitHub Actions run to pass before acceptance.
