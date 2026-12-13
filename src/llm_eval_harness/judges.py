"""Provider-agnostic, auditable LLM-as-a-Judge orchestration."""
from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from .rubric import JudgeVote


@dataclass(frozen=True)
class JudgeRequest:
    case_id: str
    task: str
    response: str
    rubric_id: str
    rubric_version: str
    criterion_id: str
    criterion_description: str
    anchors: tuple[str, ...] = ()
    evidence_required: bool = False


@dataclass(frozen=True)
class JudgeResult:
    vote: JudgeVote
    evidence: tuple[str, ...]
    status: str
    raw_response_sha256: str


class JudgeBackend(Protocol):
    judge_id: str
    family: str

    async def judge(self, request: JudgeRequest) -> dict[str, Any]:
        """Return a structured pointwise judgement; implementations own API transport."""


def parse_judge_response(
    payload: dict[str, Any],
    *,
    judge_id: str,
    family: str,
    raw_response: str,
) -> JudgeResult:
    from hashlib import sha256

    required = {"score", "rationale"}
    if not required.issubset(payload):
        raise ValueError("judge response missing score or rationale")
    score = payload["score"]
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 1:
        raise ValueError("judge score must be numeric in [0, 1]")
    rationale = payload["rationale"]
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError("judge rationale must be a non-empty string")
    evidence = payload.get("evidence", [])
    if not isinstance(evidence, list) or any(not isinstance(item, str) for item in evidence):
        raise ValueError("judge evidence must be a list of strings")
    return JudgeResult(
        vote=JudgeVote(judge_id, family, float(score), rationale),
        evidence=tuple(evidence),
        status="scored",
        raw_response_sha256=sha256(raw_response.encode("utf-8")).hexdigest(),
    )


async def run_judge_panel(
    request: JudgeRequest,
    backends: Sequence[JudgeBackend],
    *,
    timeout_seconds: float = 60.0,
) -> tuple[JudgeResult, ...]:
    if not backends:
        raise ValueError("at least one judge backend is required")
    if len({backend.judge_id for backend in backends}) != len(backends):
        raise ValueError("judge backend ids must be unique")
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")

    async def invoke(backend: JudgeBackend) -> JudgeResult:
        payload = await asyncio.wait_for(backend.judge(request), timeout=timeout_seconds)
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        result = parse_judge_response(
            payload, judge_id=backend.judge_id, family=backend.family, raw_response=raw
        )
        if request.evidence_required:
            if not result.evidence:
                raise ValueError(f"judge {backend.judge_id} omitted required evidence")
            unsupported = [
                quote for quote in result.evidence
                if not quote.strip() or quote not in request.response
            ]
            if unsupported:
                raise ValueError(
                    f"judge {backend.judge_id} supplied evidence not present in the response"
                )
        return result

    return tuple(await asyncio.gather(*(invoke(backend) for backend in backends)))


@dataclass
class CallableJudgeBackend:
    """Small adapter for caller-supplied async functions; no provider SDK is required."""
    judge_id: str
    family: str
    call: Callable[[JudgeRequest], Awaitable[dict[str, Any]]]

    async def judge(self, request: JudgeRequest) -> dict[str, Any]:
        return await self.call(request)


def build_blinded_pairwise_request(
    *,
    case_id: str,
    task: str,
    response_a: str,
    response_b: str,
    rubric_id: str,
    rubric_version: str,
    criterion_id: str,
    criterion_description: str,
) -> dict[str, str]:
    """Randomization is deliberately caller-controlled and must be recorded in run metadata."""
    if not response_a or not response_b or response_a == response_b:
        raise ValueError("pairwise judging requires two distinct non-empty responses")
    return {
        "case_id": case_id,
        "task": task,
        "response_left": response_a,
        "response_right": response_b,
        "rubric_id": rubric_id,
        "rubric_version": rubric_version,
        "criterion_id": criterion_id,
        "criterion_description": criterion_description,
    }


@dataclass(frozen=True)
class PairwiseAssignment:
    pair_id: str
    candidate_a_id: str
    candidate_b_id: str
    left_candidate_id: str
    right_candidate_id: str
    left_response: str
    right_response: str

    def __post_init__(self) -> None:
        if not self.pair_id or not self.candidate_a_id or not self.candidate_b_id:
            raise ValueError("pair and candidate identifiers are required")
        if self.candidate_a_id == self.candidate_b_id:
            raise ValueError("pairwise candidates must be distinct")
        if {self.left_candidate_id, self.right_candidate_id} != {
            self.candidate_a_id, self.candidate_b_id
        }:
            raise ValueError("left/right candidate ids must be a permutation of A/B")


@dataclass(frozen=True)
class PairwiseOutcome:
    pair_id: str
    left_candidate_id: str
    right_candidate_id: str
    winner: str

    def __post_init__(self) -> None:
        if self.winner not in {"left", "right", "tie"}:
            raise ValueError("winner must be left, right, or tie")


def randomize_pairwise_assignment(
    *,
    pair_id: str,
    candidate_a_id: str,
    candidate_b_id: str,
    response_a: str,
    response_b: str,
    seed: int,
) -> PairwiseAssignment:
    """Randomize display order deterministically and retain the hidden mapping."""
    import random

    if not response_a or not response_b or response_a == response_b:
        raise ValueError("pairwise judging requires distinct non-empty responses")
    if candidate_a_id == candidate_b_id:
        raise ValueError("candidate ids must be distinct")
    if random.Random(seed).getrandbits(1):
        return PairwiseAssignment(
            pair_id, candidate_a_id, candidate_b_id,
            candidate_a_id, candidate_b_id, response_a, response_b,
        )
    return PairwiseAssignment(
        pair_id, candidate_a_id, candidate_b_id,
        candidate_b_id, candidate_a_id, response_b, response_a,
    )


def position_bias_report(outcomes: Sequence[PairwiseOutcome]) -> dict[str, float | int]:
    """Measure left/right preference; ties are reported but excluded from preference rate."""
    if not outcomes:
        raise ValueError("position-bias analysis requires at least one outcome")
    left = sum(item.winner == "left" for item in outcomes)
    right = sum(item.winner == "right" for item in outcomes)
    ties = sum(item.winner == "tie" for item in outcomes)
    decisive = left + right
    left_rate = left / decisive if decisive else 0.5
    return {
        "n_total": len(outcomes),
        "n_decisive": decisive,
        "n_left_wins": left,
        "n_right_wins": right,
        "n_ties": ties,
        "left_win_rate": left_rate,
        "absolute_position_bias": abs(left_rate - 0.5) * 2,
    }


def pairwise_win_matrix(
    candidate_ids: Sequence[str],
    outcomes: Sequence[PairwiseOutcome],
) -> dict[str, dict[str, int]]:
    """Map each pairwise winner back to candidate identity, not display position."""
    ids = tuple(candidate_ids)
    if len(ids) != len(set(ids)) or not ids:
        raise ValueError("candidate_ids must be unique and non-empty")
    matrix = {a: {b: 0 for b in ids if b != a} for a in ids}
    for outcome in outcomes:
        if outcome.left_candidate_id not in matrix or outcome.right_candidate_id not in matrix:
            raise ValueError("outcome references an unknown candidate")
        if outcome.left_candidate_id == outcome.right_candidate_id:
            raise ValueError("outcome candidate ids must be distinct")
        if outcome.winner == "tie":
            continue
        winner = (
            outcome.left_candidate_id if outcome.winner == "left"
            else outcome.right_candidate_id
        )
        loser = (
            outcome.right_candidate_id if outcome.winner == "left"
            else outcome.left_candidate_id
        )
        matrix[winner][loser] += 1
    return matrix


def crossover_decision(first: PairwiseOutcome, second: PairwiseOutcome) -> str:
    """Require agreement after swapping candidate positions; never average conflicts."""
    if (
        first.pair_id != second.pair_id
        or first.left_candidate_id != second.right_candidate_id
        or first.right_candidate_id != second.left_candidate_id
        or first.left_candidate_id == first.right_candidate_id
    ):
        raise ValueError("crossover requires the same pair in reversed order")

    def winner(outcome: PairwiseOutcome) -> str:
        if outcome.winner == "tie":
            return "tie"
        return (
            outcome.left_candidate_id if outcome.winner == "left"
            else outcome.right_candidate_id
        )

    a, b = winner(first), winner(second)
    return a if a == b else "disagreement"


def bradley_terry_ranking(
    candidate_ids: Sequence[str],
    outcomes: Sequence[PairwiseOutcome],
    *,
    max_iterations: int = 10_000,
    tolerance: float = 1e-10,
    prior_strength: float = 0.5,
) -> dict[str, float]:
    """Estimate Bradley–Terry strengths with MM updates; ties count as half-wins.

    Disconnected comparison graphs are rejected because relative strengths across
    disconnected components are not identifiable from the supplied observations.
    """
    ids = tuple(candidate_ids)
    if len(ids) < 2 or len(ids) != len(set(ids)):
        raise ValueError("at least two unique candidate ids are required")
    if not outcomes:
        raise ValueError("at least one pairwise outcome is required")
    if max_iterations < 1 or tolerance <= 0 or prior_strength <= 0:
        raise ValueError("invalid solver convergence settings or prior_strength")

    index = {candidate: i for i, candidate in enumerate(ids)}
    wins = [[0.0 for _ in ids] for _ in ids]
    games = [[0.0 for _ in ids] for _ in ids]
    adjacency = {candidate: set() for candidate in ids}

    for outcome in outcomes:
        left, right = outcome.left_candidate_id, outcome.right_candidate_id
        if left not in index or right not in index or left == right:
            raise ValueError("outcome contains unknown or identical candidates")
        i, j = index[left], index[right]
        adjacency[left].add(right)
        adjacency[right].add(left)
        games[i][j] += 1.0
        games[j][i] += 1.0
        if outcome.winner == "left":
            wins[i][j] += 1.0
        elif outcome.winner == "right":
            wins[j][i] += 1.0
        else:
            wins[i][j] += 0.5
            wins[j][i] += 0.5

    reached = {ids[0]}
    frontier = [ids[0]]
    while frontier:
        current = frontier.pop()
        for neighbour in adjacency[current] - reached:
            reached.add(neighbour)
            frontier.append(neighbour)
    if len(reached) != len(ids):
        raise ValueError("comparison graph is disconnected; ranking is not identifiable")

    # Symmetric pseudo-wins regularize complete-separation cases.
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            if games[i][j] > 0:
                wins[i][j] += prior_strength
                wins[j][i] += prior_strength
                games[i][j] += 2 * prior_strength
                games[j][i] += 2 * prior_strength

    strengths = [1.0 for _ in ids]
    for _ in range(max_iterations):
        updated = []
        for i in range(len(ids)):
            numerator = sum(wins[i])
            denominator = 0.0
            for j in range(len(ids)):
                if i != j and games[i][j] > 0:
                    denominator += games[i][j] / (strengths[i] + strengths[j])
            if numerator <= 0 or denominator <= 0:
                updated.append(strengths[i])
            else:
                updated.append(numerator / denominator)
        scale = sum(updated) / len(updated)
        updated = [value / scale for value in updated]
        delta = max(abs(a - b) for a, b in zip(updated, strengths, strict=True))
        strengths = updated
        if delta < tolerance:
            break
    else:
        raise RuntimeError("Bradley-Terry solver did not converge")
    return {candidate: strengths[index[candidate]] for candidate in ids}
