import pytest

from llm_eval_harness.benchmark import (
    DatasetManifest,
    RunManifest,
    compatibility_mismatches,
    manifest_sha256,
    require_compatible_runs,
)


def make_run(*, model="m1", rubric_version="1", split="test"):
    return RunManifest(
        run_id=f"run-{model}",
        model_id=model,
        dataset=DatasetManifest(
            "general-content", "2026.12", split, ("c1", "c2"), "a" * 64
        ),
        rubric_id="general", rubric_version=rubric_version,
        scorer_version="scorer/1", judge_config_sha256="b" * 64,
        pack_fingerprint="c" * 64, generation_config={"temperature": 0},
    )


def test_run_manifests_are_compatible_across_models_for_same_frozen_protocol():
    a, b = make_run(model="model-a"), make_run(model="model-b")
    require_compatible_runs(a, b)
    assert manifest_sha256(a) != manifest_sha256(b)


def test_run_comparison_blocks_rubric_or_dataset_split_drift():
    a, b = make_run(), make_run(model="m2", rubric_version="2", split="validation")
    mismatches = compatibility_mismatches(a, b)
    assert "rubric_version" in mismatches
    assert "dataset_split" in mismatches
    with pytest.raises(ValueError, match="incompatible"):
        require_compatible_runs(a, b)


def test_dataset_manifest_rejects_duplicate_item_ids():
    with pytest.raises(ValueError, match="unique"):
        DatasetManifest("d", "1", "test", ("x", "x"), "a" * 64)


def test_run_manifest_json_parser_is_strict():
    import json
    from dataclasses import asdict

    from llm_eval_harness.benchmark import run_manifest_from_dict

    original = make_run()
    payload = json.loads(json.dumps(asdict(original)))
    restored = run_manifest_from_dict(payload)
    assert restored == original
    payload["untracked_override"] = True
    with pytest.raises(ValueError, match="unknown fields"):
        run_manifest_from_dict(payload)


def test_paired_run_comparison_requires_protocol_compatibility_and_full_case_coverage():
    from llm_eval_harness.benchmark import paired_run_comparison

    a = make_run(model="model-a")
    b = make_run(model="model-b")
    result = paired_run_comparison(
        a, {"c1": 0.5, "c2": 0.6},
        b, {"c1": 0.7, "c2": 0.8},
        resamples=1000,
    )
    assert result["n_pairs"] == 2
    assert result["mean_delta_b_minus_a"] == pytest.approx(0.2)

    with pytest.raises(ValueError, match="exactly one score"):
        paired_run_comparison(a, {"c1": 0.5}, b, {"c1": 0.7}, resamples=1000)


def test_paired_run_comparison_rejects_generation_config_drift():
    from dataclasses import replace

    from llm_eval_harness.benchmark import paired_run_comparison

    a = make_run(model="model-a")
    b = replace(make_run(model="model-b"), generation_config={"temperature": 0.7})
    with pytest.raises(ValueError, match="generation_config"):
        paired_run_comparison(
            a, {"c1": 0.5, "c2": 0.6},
            b, {"c1": 0.7, "c2": 0.8},
            resamples=1000,
        )


def test_dataset_manifest_rejects_non_hex_fingerprint():
    with pytest.raises(ValueError, match="SHA-256"):
        DatasetManifest("d", "1", "test", ("c1",), "z" * 64)
