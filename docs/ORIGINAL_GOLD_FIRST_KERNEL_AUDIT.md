# Original Gold-first Kernel — Source Audit

Audit date: 2026-12-13

## Source identity

- Original uploaded archive: `gold_first_eval.zip`
- Original archive SHA-256: `a135a67a9794b6196623bc72a19ea676492fa79b1058bbce3ca864fba81cf698`
- Clean source-only handoff archive: `original_gold_first_kernel_clean.zip`
- Clean handoff SHA-256: `883b5eaa4f1ea4e4a87f986f5d2d521ae06e9e2318339484ae652cbe2980a7c8`
- Runtime used for audit: CPython 3.13.5
- Runtime dependency: NumPy; test runner uses Python standard library.

## Original source inventory

| Path | SHA-256 |
|---|---|
| `gold_first_eval/__init__.py` | `e52b781f82d799eec2b1ff3f6726ff4d3a92e5209cfe168409c0ec95b8bf0105` |
| `gold_first_eval/cli.py` | `fa34d812344f0fe89026f3bbb1900524711c5af5cc4ef054223dd677ed29a3f4` |
| `gold_first_eval/contract.py` | `9b29121be3ac9b1b49ef46cc1e17bbcfafd3210f0b8b0b61674a0fbaa8f2cc08` |
| `gold_first_eval/kernel/board.py` | `9231ca9890a0cc2e29ea464155a483a9ce956df18554b291eb86dbbdb26f71ac` |
| `gold_first_eval/kernel/leakage.py` | `000298c5caeb15bd1fa4e12c696f07d2301db828000d7007064ca05111140f59` |
| `gold_first_eval/kernel/metrics.py` | `6879e582c0160654dff6f5f3dcb73097ec9d7ab661575d8309962a7f61adf3c4` |
| `gold_first_eval/kernel/provenance.py` | `ca55c3bfc7f3e6da181d4030d86197979f9f477aeac2ab32f592f36dbf5e3e97` |
| `gold_first_eval/kernel/scoring.py` | `67f196cf416833225f176720497484fca8ede672252d948e9867bc8d34d546b2` |
| `gold_first_eval/packs/baselines.py` | `449356d438bf575772f7ac440b0c8036cdc366d6e92457d973f6597fdc4041c0` |
| `gold_first_eval/packs/bearing_de.py` | `e02db52dfc46f9c6d88824af70d088b6a20f43312bb2c8d66b23d4e75a43bc9a` |
| `gold_first_eval/packs/classifier.py` | `5d42c4c64a254f766d2557a42563262db809b34a10a913598a09bd18d70e49a4` |
| `gold_first_eval/pipeline.py` | `2abb159b4bb3d0747c4f24eeddc1f31fa2b743a2605a32e1deb24f7aa1fa8dee` |
| `tests/run_all.py` | `03f2712004e792ac92404741a9b7f9a7903d29ce671a5474dd5d663a1ad40e8c` |
| `tests/test_kernel.py` | `065dd5fa44e20c4ee23a0dfb14e82c297433884cdafd789772bd64916f8f690b` |
| `tools/verify_board.py` | `48f167f09b10d249ef1ffc631a6bcb06e157b25486f1c3f2eedff2fd7b2854de` |

## Reproduction evidence

The original zero-dependency runner was executed from the extracted source tree:

```text
41/41 passed, 0 failed
```

The independent audit script was executed against the original `examples/run1` outputs:

- 160 per-item rows.
- Four models.
- Every `board.json` mean exactly matched the independent recomputation from `per_item.csv`.
- The verifier imported no model or evaluation framework code.

Original model means reproduced:
- `chance_uniform`: 0.325000
- `measured_envelope`: 0.900000
- `natural_healthy`: 0.300000
- `oracle`: 1.000000

These are synthetic-pack internal consistency results, not real-world PHM accuracy claims.

## Migration boundary

The original archive includes a Windows virtual environment, bytecode/cache files, and a placeholder Git directory. Those are excluded from the clean source handoff. The source package, original test runners, independent verifier, README, project metadata, and lockfile are retained.

**Important status:** this document records source recovery and independent local verification. It does not claim that the original kernel has already been committed as importable source modules in this repository. Full P0 migration and cross-platform dependency-lock reconciliation remain open until the original modules and tests are integrated into the repository and pass its CI.
