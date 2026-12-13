import asyncio

import pytest

from llm_eval_harness.calibration import Anchor, calibration_report, exact_agreement
from llm_eval_harness.judges import (
    CallableJudgeBackend,
    JudgeRequest,
    build_blinded_pairwise_request,
    parse_judge_response,
    run_judge_panel,
)


def test_judge_response_is_schema_checked_and_hashed():
    result = parse_judge_response(
        {"score": 0.8, "rationale": "The answer is supported.", "evidence": ["quote"]},
        judge_id="j1",
        family="model-family-a",
        raw_response='{"score":0.8}',
    )
    assert result.vote.score == 0.8
    assert result.evidence == ("quote",)
    assert result.raw_response_sha256


def test_invalid_judge_score_is_rejected():
    with pytest.raises(ValueError, match="score"):
        parse_judge_response(
            {"score": 3, "rationale": "bad"},
            judge_id="j1",
            family="family-a",
            raw_response="{}",
        )


def test_async_judge_panel_runs_independent_backends():
    async def make_backend(judge_id, family, score):
        async def call(_request):
            return {"score": score, "rationale": "anchored judgement", "evidence": []}
        return CallableJudgeBackend(judge_id, family, call)

    async def run():
        backends = [
            await make_backend("j1", "family-a", 0.8),
            await make_backend("j2", "family-b", 0.9),
        ]
        request = JudgeRequest("c1", "question", "response", "r1", "1", "correctness", "Correctness")
        return await run_judge_panel(request, backends)

    results = asyncio.run(run())
    assert len(results) == 2
    assert {item.vote.family for item in results} == {"family-a", "family-b"}


def test_pairwise_request_keeps_response_order_explicit():
    result = build_blinded_pairwise_request(
        case_id="c1", task="answer", response_a="A", response_b="B",
        rubric_id="r", rubric_version="1", criterion_id="quality",
        criterion_description="Which is better?",
    )
    assert result["response_left"] == "A"
    assert result["response_right"] == "B"


def test_calibration_report_compares_judge_to_human_anchor():
    report = calibration_report([
        Anchor("c1", "correctness", 1.0, 0.9),
        Anchor("c2", "correctness", 0.0, 0.1),
    ])
    assert report["mean_absolute_error"] == pytest.approx(0.1)
    assert report["within_tolerance_rate"] == 1.0


def test_exact_agreement():
    assert exact_agreement([1, 2, 3], [1, 0, 3]) == pytest.approx(2 / 3)
