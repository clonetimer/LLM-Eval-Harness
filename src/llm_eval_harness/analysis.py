"""Reproducible statistical summaries and paired model comparisons."""
from __future__ import annotations

import random
from collections.abc import Mapping, Sequence


def bootstrap_mean_interval(
    values: Sequence[float],
    *,
    confidence: float = 0.95,
    resamples: int = 4000,
    seed: int = 0,
) -> tuple[float, float]:
    if not values:
        raise ValueError("bootstrap requires at least one value")
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    if resamples < 100:
        raise ValueError("resamples must be at least 100")

    rng = random.Random(seed)
    n = len(values)
    means = sorted(
        sum(rng.choice(values) for _ in range(n)) / n
        for _ in range(resamples)
    )
    alpha = (1 - confidence) / 2
    low = means[int(alpha * resamples)]
    high = means[min(resamples - 1, int((1 - alpha) * resamples))]
    return low, high


def paired_model_comparison(
    model_a: dict[str, float],
    model_b: dict[str, float],
    *,
    confidence: float = 0.95,
    resamples: int = 4000,
    seed: int = 0,
) -> dict[str, float | int]:
    if not model_a or set(model_a) != set(model_b):
        raise ValueError("paired comparison requires identical, non-empty case ids")
    deltas = [model_b[key] - model_a[key] for key in sorted(model_a)]
    mean_delta = sum(deltas) / len(deltas)
    low, high = bootstrap_mean_interval(
        deltas, confidence=confidence, resamples=resamples, seed=seed
    )
    return {
        "n_pairs": len(deltas),
        "mean_delta_b_minus_a": mean_delta,
        "confidence_low": low,
        "confidence_high": high,
        "confidence": confidence,
    }


def cohen_kappa(ratings_a: Sequence[str], ratings_b: Sequence[str]) -> float:
    if not ratings_a or len(ratings_a) != len(ratings_b):
        raise ValueError("kappa requires equally sized non-empty rating sets")
    labels = set(ratings_a) | set(ratings_b)
    observed = sum(a == b for a, b in zip(ratings_a, ratings_b, strict=True)) / len(ratings_a)
    expected = sum(
        (ratings_a.count(label) / len(ratings_a))
        * (ratings_b.count(label) / len(ratings_b))
        for label in labels
    )
    if expected == 1:
        return 1.0 if observed == 1 else 0.0
    return (observed - expected) / (1 - expected)


def subgroup_summary(
    scores: Sequence[float],
    groups: Sequence[str],
) -> dict[str, dict[str, float | int]]:
    if not scores or len(scores) != len(groups):
        raise ValueError("subgroup analysis requires equally sized non-empty scores and groups")
    grouped: dict[str, list[float]] = {}
    for score, group in zip(scores, groups, strict=True):
        if not 0 <= score <= 1:
            raise ValueError("scores must be in [0, 1]")
        grouped.setdefault(group, []).append(score)
    return {
        group: {
            "n": len(values),
            "mean": sum(values) / len(values),
            "minimum": min(values),
            "maximum": max(values),
        }
        for group, values in sorted(grouped.items())
    }


def stratified_bootstrap_mean_interval(
    values: Sequence[float],
    strata: Sequence[str],
    *,
    confidence: float = 0.95,
    resamples: int = 4000,
    seed: int = 0,
) -> tuple[float, float]:
    """Bootstrap within predeclared strata while preserving each stratum's sample size."""
    if not values or len(values) != len(strata):
        raise ValueError("stratified bootstrap requires equally sized non-empty values and strata")
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    if resamples < 100:
        raise ValueError("resamples must be at least 100")

    grouped: dict[str, list[float]] = {}
    for value, stratum in zip(values, strata, strict=True):
        grouped.setdefault(stratum, []).append(value)
    rng = random.Random(seed)
    n_total = len(values)
    means = []
    for _ in range(resamples):
        sampled = []
        for stratum in sorted(grouped):
            group = grouped[stratum]
            sampled.extend(rng.choice(group) for _ in range(len(group)))
        means.append(sum(sampled) / n_total)
    means.sort()
    alpha = (1 - confidence) / 2
    return (
        means[int(alpha * resamples)],
        means[min(resamples - 1, int((1 - alpha) * resamples))],
    )


def holm_bonferroni(p_values: Mapping[str, float]) -> dict[str, float]:
    """Return Holm step-down adjusted p-values, keyed by the original hypothesis id."""
    if not p_values:
        raise ValueError("at least one p-value is required")
    if any(not 0 <= value <= 1 for value in p_values.values()):
        raise ValueError("p-values must be in [0, 1]")

    ordered = sorted(p_values.items(), key=lambda item: (item[1], item[0]))
    count = len(ordered)
    adjusted: dict[str, float] = {}
    running_max = 0.0
    for rank, (hypothesis, p_value) in enumerate(ordered):
        candidate = min(1.0, (count - rank) * p_value)
        running_max = max(running_max, candidate)
        adjusted[hypothesis] = running_max
    return adjusted


def paired_stratified_model_comparison(
    model_a: dict[str, float],
    model_b: dict[str, float],
    strata_by_case: dict[str, str],
    *,
    confidence: float = 0.95,
    resamples: int = 4000,
    seed: int = 0,
) -> dict[str, float | int]:
    """Paired B−A bootstrap, resampling case deltas within predeclared strata."""
    if not model_a or set(model_a) != set(model_b) or set(model_a) != set(strata_by_case):
        raise ValueError("paired stratified comparison requires identical case ids and strata")
    deltas = [model_b[key] - model_a[key] for key in sorted(model_a)]
    strata = [strata_by_case[key] for key in sorted(model_a)]
    low, high = stratified_bootstrap_mean_interval(
        deltas, strata, confidence=confidence, resamples=resamples, seed=seed
    )
    return {
        "n_pairs": len(deltas),
        "mean_delta_b_minus_a": sum(deltas) / len(deltas),
        "confidence_low": low,
        "confidence_high": high,
        "confidence": confidence,
        "n_strata": len(set(strata)),
    }


def paired_permutation_test(
    model_a: dict[str, float],
    model_b: dict[str, float],
    *,
    permutations: int = 10_000,
    seed: int = 0,
) -> dict[str, float | int]:
    """Two-sided paired sign-flip randomization test for mean score difference."""
    if not model_a or set(model_a) != set(model_b):
        raise ValueError("paired permutation test requires identical, non-empty case ids")
    if permutations < 100:
        raise ValueError("permutations must be at least 100")
    deltas = [model_b[key] - model_a[key] for key in sorted(model_a)]
    observed = abs(sum(deltas) / len(deltas))
    rng = random.Random(seed)
    extreme = 0
    for _ in range(permutations):
        permuted = sum(delta if rng.getrandbits(1) else -delta for delta in deltas) / len(deltas)
        if abs(permuted) >= observed - 1e-15:
            extreme += 1
    p_value = (extreme + 1) / (permutations + 1)
    mean_delta = sum(deltas) / len(deltas)
    if len(deltas) > 1:
        mean = mean_delta
        variance = sum((value - mean) ** 2 for value in deltas) / (len(deltas) - 1)
        standard_deviation = variance ** 0.5
        effect_size = mean_delta / standard_deviation if standard_deviation else (
            float("inf") if mean_delta > 0 else float("-inf") if mean_delta < 0 else 0.0
        )
    else:
        effect_size = 0.0
    return {
        "n_pairs": len(deltas),
        "mean_delta_b_minus_a": mean_delta,
        "cohen_dz": effect_size,
        "p_value_two_sided": p_value,
        "permutations": permutations,
    }
