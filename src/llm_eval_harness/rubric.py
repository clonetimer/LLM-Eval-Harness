"""Versioned rubrics, evidence checks, and conservative judge-panel reduction."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Criterion:
    criterion_id: str
    description: str
    weight: float
    anchors: tuple[str, ...] = ()
    requires_evidence: bool = False

    def __post_init__(self) -> None:
        if not self.criterion_id or not self.description:
            raise ValueError("criterion_id and description are required")
        if self.weight <= 0:
            raise ValueError("criterion weight must be positive")


@dataclass(frozen=True)
class Rubric:
    rubric_id: str
    version: str
    criteria: tuple[Criterion, ...]

    def __post_init__(self) -> None:
        if not self.rubric_id or not self.version or not self.criteria:
            raise ValueError("rubric id, version, and at least one criterion are required")
        ids = [criterion.criterion_id for criterion in self.criteria]
        if len(ids) != len(set(ids)):
            raise ValueError("criterion ids must be unique")


@dataclass(frozen=True)
class Evidence:
    quote: str
    source: str
    start: int | None = None
    end: int | None = None


@dataclass(frozen=True)
class CriterionResult:
    criterion_id: str
    status: str
    score: float | None
    evidence: tuple[Evidence, ...] = ()
    rationale: str = ""

    def __post_init__(self) -> None:
        if self.status not in {"scored", "unscored"}:
            raise ValueError("criterion status must be scored or unscored")
        if self.status == "scored" and (self.score is None or not 0 <= self.score <= 1):
            raise ValueError("scored criterion requires a score in [0, 1]")
        if self.status == "unscored" and self.score is not None:
            raise ValueError("unscored criterion must not carry a numeric score")


@dataclass(frozen=True)
class RubricResult:
    status: str
    score: float | None
    coverage: float
    criterion_results: tuple[CriterionResult, ...]


def score_rubric(
    rubric: Rubric,
    results: Iterable[CriterionResult],
    *,
    minimum_coverage: float = 1.0,
    evidence_sources: Mapping[str, str] | None = None,
) -> RubricResult:
    rows = tuple(results)
    by_id = {row.criterion_id: row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError("criterion results must have unique ids")
    expected = {criterion.criterion_id for criterion in rubric.criteria}
    if set(by_id) != expected:
        raise ValueError("criterion results must exactly match rubric criteria")
    if not 0 <= minimum_coverage <= 1:
        raise ValueError("minimum_coverage must be in [0, 1]")

    def is_measured(criterion: Criterion) -> bool:
        result = by_id[criterion.criterion_id]
        if result.status != "scored":
            return False
        if not criterion.requires_evidence:
            return True
        if not result.evidence or evidence_sources is None:
            return False
        return all(
            evidence.source in evidence_sources
            and validate_evidence(evidence, evidence_sources[evidence.source])
            for evidence in result.evidence
        )

    weight_total = sum(c.weight for c in rubric.criteria)
    measured_weight = sum(c.weight for c in rubric.criteria if is_measured(c))
    coverage = measured_weight / weight_total
    if coverage < minimum_coverage or measured_weight == 0:
        return RubricResult("unscored", None, coverage, rows)

    weighted = sum(
        c.weight * by_id[c.criterion_id].score
        for c in rubric.criteria
        if is_measured(c)
    )
    return RubricResult("scored", weighted / measured_weight, coverage, rows)


@dataclass(frozen=True)
class JudgeVote:
    judge_id: str
    family: str
    score: float
    rationale: str = ""

    def __post_init__(self) -> None:
        if not self.judge_id or not self.family:
            raise ValueError("judge_id and family are required")
        if not 0.0 <= self.score <= 1.0:
            raise ValueError("judge score must be in [0, 1]")


@dataclass(frozen=True)
class PanelDecision:
    status: str
    score: float | None
    votes: tuple[JudgeVote, ...]
    disagreement: float | None


def validate_evidence(evidence: Evidence, source_text: str) -> bool:
    if not evidence.quote or not evidence.source:
        return False
    if evidence.start is None or evidence.end is None:
        return evidence.quote in source_text
    if evidence.start < 0 or evidence.end < evidence.start:
        return False
    return source_text[evidence.start:evidence.end] == evidence.quote


def reduce_judges(
    votes: Iterable[JudgeVote],
    *,
    minimum_families: int = 2,
    max_range: float = 0.35,
) -> PanelDecision:
    panel = tuple(votes)
    if not panel:
        return PanelDecision("unscored", None, (), None)
    if len({vote.judge_id for vote in panel}) != len(panel):
        raise ValueError("judge_id values must be unique within a panel")
    families = {vote.family for vote in panel}
    spread = max(v.score for v in panel) - min(v.score for v in panel)
    if len(families) < minimum_families:
        return PanelDecision("unscored", None, panel, spread)
    if spread > max_range:
        return PanelDecision("disagreement", None, panel, spread)
    return PanelDecision("scored", sum(v.score for v in panel) / len(panel), panel, spread)
