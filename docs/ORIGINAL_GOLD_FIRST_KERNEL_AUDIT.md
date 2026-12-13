# Original Gold-first Kernel — Source Audit

Audit date: 2026-12-13

## Source handoff identity

The clean source-only handoff currently attached to this conversation is:
- File: `original_gold_first_kernel_vendor.zip`
- SHA-256: `e5a2b6bf643a95dc28784f056a0f20fc3743b982a3f7233fbb9bbd279c9d7a39`
- Contents: 14 files (12 package/CLI/pipeline modules, original test runner, independent board verifier).
- It excludes `examples/run1`, README, pyproject/lock, virtual environments, bytecode/cache and placeholder Git metadata.

The previously referenced original uploaded archive digest `a135a67a9794b6196623bc72a19ea676492fa79b1058bbce3ca864fba81cf698` is a distinct archive identity and is not the SHA-256 of the clean handoff zip above. Do not treat the two digests as interchangeable.

## Original source inventory

The source package comprises:
- `gold_first_eval/contract.py`
- `gold_first_eval/kernel/{board,leakage,metrics,provenance,scoring}.py`
- `gold_first_eval/packs/{baselines,bearing_de,classifier}.py`
- `gold_first_eval/pipeline.py`
- `gold_first_eval/cli.py`
- `gold_first_eval/__init__.py`
- `tests/run_all.py`
- `tools/verify_board.py`

The package depends on NumPy; the original test runner and independent verifier otherwise use the Python standard library.

## Reproduction procedure and result

The clean handoff intentionally omits generated example artifacts. Therefore, running `python tests/run_all.py` immediately after extraction produces 38/41 because three audit tests require `examples/run1/per_item.csv` and `board.json`.

The complete reproducible sequence is:

```bash
python -m gold_first_eval.cli --out examples/run1 --n-items 40 --seed 9
python tests/run_all.py
python tools/verify_board.py examples/run1
```

Observed results in CPython 3.13.5:
- Original test runner: **41/41 passed, 0 failed** after generating the required board fixture. Re-run on 2026-12-13 07:27 UTC produced the same result.
- Re-run generated board fingerprint: `74ae89ad0f2e19c1`; this is a newly generated validation run and is distinct from the original archived example board fingerprint.
- Independent board verifier: **160 rows**, four models, all model means exactly recomputed from the published per-item CSV. Re-run produced exact zero deltas for all four means.
- Reproduced model means:
  - `chance_uniform`: 0.325000
  - `measured_envelope`: 0.900000
  - `natural_healthy`: 0.300000
  - `oracle`: 1.000000

These are internal synthetic-pack consistency results, not real-world PHM accuracy claims.

## CI status of the new repository

At the time of this audit update, the current new-framework commit `f3059b6017bf891bc3b340d6a9480b1a0406cd25` passes GitHub Actions Run #199:
- Core: 43 passed, 1 skipped, 6 deselected; Ruff passed.
- Inspect integration: 6 passed; Inspect AI 0.3.297 imported successfully.
- Provider adapter: 1 passed; Ruff passed.
- Dashboard: 4 passed.

Run URL: https://github.com/clonetimer/LLM-Eval-Harness/actions/runs/49081682024

This CI validates the new framework's current tests. It does **not** yet run the original 41-test Gold-first suite or independent verifier from the repository checkout.

## Migration status

This handoff was inspected and executed locally. It has **not yet been migrated as importable source files** into this repository. The existing repository CI does not yet execute the original runner or independent verifier. The original modules, fixture-generation command, 41-test suite, verifier positive/negative controls, and a reconciled complete dependency lock must be committed and run from a clean checkout before P0 can close.

## Integrity boundary

The independent verifier deliberately imports no model or evaluation framework code. It recomputes row scores from `G/D/Q/Q_status` and recomputes model means from the CSV, then compares them with `board.json`. Its negative controls alter one row score and one published aggregate; both must be rejected.

The original framework's Gold-first rules remain authoritative: immutable latent state, deterministic rendering, code-derived Gold, explicit metric state/anchor, hard gates, provenance fingerprinting, leakage probes, and an independent publication audit.
