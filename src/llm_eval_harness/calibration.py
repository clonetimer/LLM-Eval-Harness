"""Judge calibration against human/expert anchor sets."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Anchor:
    case_id: str
    criterion_id: str
    reference_score: float
    judge_score: float

    def __post_init__(self) -> None:
        if not self.case_id or not self.criterion_id:
            raise ValueError("anchor identifiers are required")
        if not 0 <= self.reference_score <= 1 or not 0 <= self.judge_score <= 1:
            raise ValueError("anchor scores must be in [0, 1]")


def calibration_report(
    anchors: Sequence[Anchor],
    *,
    acceptable_absolute_error: float = 0.15,
) -> dict[str, float | int]:
    if not anchors:
        raise ValueError("calibration requires at least one anchor")
    if not 0 <= acceptable_absolute_error <= 1:
        raise ValueError("acceptable_absolute_error must be in [0, 1]")
    errors = [abs(item.judge_score - item.reference_score) for item in anchors]
    return {
        "n_anchors": len(anchors),
        "mean_absolute_error": sum(errors) / len(errors),
        "max_absolute_error": max(errors),
        "within_tolerance_rate": sum(
            error <= acceptable_absolute_error for error in errors
        ) / len(errors),
        "acceptable_absolute_error": acceptable_absolute_error,
    }


def exact_agreement(
    ratings_a: Sequence[int],
    ratings_b: Sequence[int],
) -> float:
    if not ratings_a or len(ratings_a) != len(ratings_b):
        raise ValueError("agreement requires equally sized non-empty rating sets")
    return sum(a == b for a, b in zip(ratings_a, ratings_b, strict=True)) / len(ratings_a)
