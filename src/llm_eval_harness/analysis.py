"""Reproducible statistical summaries and paired model comparisons."""
from __future__ import annotations

import random
from collections.abc import Sequence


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
