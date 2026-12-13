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
        return parse_judge_response(
            payload, judge_id=backend.judge_id, family=backend.family, raw_response=raw
        )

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
