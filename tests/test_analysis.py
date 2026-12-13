import pytest
from pytest import approx

from llm_eval_harness.analysis import bootstrap_mean_interval, paired_model_comparison


def test_bootstrap_interval_is_reproducible():
    values = [0.1, 0.2, 0.3, 0.4, 0.5]
    first = bootstrap_mean_interval(values, resamples=1000, seed=17)
    second = bootstrap_mean_interval(values, resamples=1000, seed=17)
    assert first == second
    assert first[0] <= sum(values) / len(values) <= first[1]


def test_paired_comparison_requires_same_cases():
    with pytest.raises(ValueError, match="identical"):
        paired_model_comparison({"a": 0.2}, {"b": 0.3})


def test_paired_comparison_reports_b_minus_a_delta():
    result = paired_model_comparison(
        {"a": 0.2, "b": 0.4, "c": 0.6},
        {"a": 0.3, "b": 0.5, "c": 0.7},
        resamples=1000,
        seed=5,
    )
    assert result["n_pairs"] == 3
    assert result["mean_delta_b_minus_a"] == approx(0.1)
    assert result["confidence_low"] == approx(0.1)
    assert result["confidence_high"] == approx(0.1)


def test_cohen_kappa_and_subgroup_summary():
    from llm_eval_harness.analysis import cohen_kappa, subgroup_summary

    assert cohen_kappa(["pass", "fail", "pass"], ["pass", "fail", "fail"]) > 0
    groups = subgroup_summary([0.9, 0.7, 0.4], ["easy", "easy", "hard"])
    assert groups["easy"]["n"] == 2
    assert groups["easy"]["mean"] == approx(0.8)
    assert groups["hard"]["mean"] == approx(0.4)
