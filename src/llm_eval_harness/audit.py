"""Versioned, per-item audit records and deterministic aggregation."""
from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from hashlib import sha256
from typing import Any


def content_hash(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ItemAudit:
    case_id: str
    model: str
    output: str
    rubric_version: str
    scorer_version: str
    status: str
    score: float | None
    input_text: str = ""
    evidence: tuple[str, ...] = ()
    rationale: str = ""
    generation_config: dict[str, Any] = field(default_factory=dict)
    judge_id: str | None = None
    judge_family: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.case_id or not self.model:
            raise ValueError("case_id and model must be non-empty")
        if self.status not in {"scored", "unscored", "error"}:
            raise ValueError(f"unsupported audit status: {self.status}")
        if self.status == "scored":
            if self.score is None or not 0.0 <= self.score <= 1.0:
                raise ValueError("scored records require score in [0, 1]")
        elif self.score is not None:
            raise ValueError("unscored/error records must not carry a numeric score")

    @property
    def input_sha256(self) -> str:
        return content_hash(self.input_text)

    @property
    def output_sha256(self) -> str:
        return content_hash(self.output)

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["evidence"] = list(self.evidence)
        result["input_sha256"] = self.input_sha256
        result["output_sha256"] = self.output_sha256
        return result


def aggregate(records: Iterable[ItemAudit]) -> dict[str, Any]:
    rows = list(records)
    if not rows:
        raise ValueError("cannot aggregate an empty audit set")
    scored = [row.score for row in rows if row.status == "scored" and row.score is not None]
    return {
        "n_total": len(rows),
        "n_scored": len(scored),
        "n_unscored": sum(row.status == "unscored" for row in rows),
        "n_error": sum(row.status == "error" for row in rows),
        "coverage": len(scored) / len(rows),
        "mean_score": sum(scored) / len(scored) if scored else None,
        "records_sha256": sha256(
            json.dumps([row.to_dict() for row in rows], sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
    }


def publish_gate(
    records: Iterable[ItemAudit],
    *,
    minimum_coverage: float = 1.0,
    allow_errors: bool = False,
) -> tuple[bool, tuple[str, ...]]:
    rows = list(records)
    reasons: list[str] = []
    if not rows:
        return False, ("empty_evaluation",)
    summary = aggregate(rows)
    if summary["coverage"] < minimum_coverage:
        reasons.append("insufficient_scoring_coverage")
    if summary["n_error"] and not allow_errors:
        reasons.append("evaluation_contains_errors")
    if any(not row.rubric_version or not row.scorer_version for row in rows):
        reasons.append("missing_scoring_provenance")
    return not reasons, tuple(reasons)
