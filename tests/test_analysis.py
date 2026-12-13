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


def test_stratified_bootstrap_is_reproducible_and_validates_strata():
    from llm_eval_harness.analysis import stratified_bootstrap_mean_interval

    values = [0.1, 0.2, 0.8, 0.9]
    strata = ["easy", "easy", "hard", "hard"]
    first = stratified_bootstrap_mean_interval(values, strata, resamples=1000, seed=7)
    second = stratified_bootstrap_mean_interval(values, strata, resamples=1000, seed=7)
    assert first == second
    assert first[0] <= 0.5 <= first[1]
    with pytest.raises(ValueError, match="equally sized"):
        stratified_bootstrap_mean_interval(values, ["only-one"])


def test_holm_bonferroni_adjustment_is_monotonic_in_sorted_p_values():
    from llm_eval_harness.analysis import holm_bonferroni

    adjusted = holm_bonferroni({"h1": 0.01, "h2": 0.04, "h3": 0.03})
    assert adjusted == {"h1": pytest.approx(0.03), "h3": pytest.approx(0.06), "h2": pytest.approx(0.06)}
    assert all(value <= 1 for value in adjusted.values())


def test_paired_stratified_comparison_preserves_case_pairs_and_strata():
    from llm_eval_harness.analysis import paired_stratified_model_comparison

    result = paired_stratified_model_comparison(
        {"a": 0.2, "b": 0.4, "c": 0.3, "d": 0.5},
        {"a": 0.3, "b": 0.5, "c": 0.5, "d": 0.7},
        {"a": "easy", "b": "easy", "c": "hard", "d": "hard"},
        resamples=1000,
        seed=11,
    )
    assert result["n_pairs"] == 4
    assert result["n_strata"] == 2
    assert result["mean_delta_b_minus_a"] == approx(0.15)


def test_paired_stratified_comparison_rejects_missing_strata():
    from llm_eval_harness.analysis import paired_stratified_model_comparison

    with pytest.raises(ValueError, match="identical case ids"):
        paired_stratified_model_comparison(
            {"a": 0.2}, {"a": 0.3}, {"b": "easy"}, resamples=1000
        )


def test_paired_permutation_test_is_seeded_and_reports_effect_size():
    from llm_eval_harness.analysis import paired_permutation_test

    a = {"1": 0.2, "2": 0.3, "3": 0.4, "4": 0.5}
    b = {"1": 0.3, "2": 0.4, "3": 0.5, "4": 0.6}
    first = paired_permutation_test(a, b, permutations=1000, seed=19)
    second = paired_permutation_test(a, b, permutations=1000, seed=19)
    assert first == second
    assert first["mean_delta_b_minus_a"] == approx(0.1)
    assert first["cohen_dz"] > 0
    assert 0 <= first["p_value_two_sided"] <= 1
