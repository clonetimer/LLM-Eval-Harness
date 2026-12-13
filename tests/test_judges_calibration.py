import asyncio

import pytest

from llm_eval_harness.calibration import Anchor, calibration_report, exact_agreement
from llm_eval_harness.judges import (
    CallableJudgeBackend,
    JudgeRequest,
    PairwiseOutcome,
    build_blinded_pairwise_request,
    pairwise_win_matrix,
    parse_judge_response,
    position_bias_report,
    randomize_pairwise_assignment,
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


def test_pairwise_assignment_randomizes_order_reproducibly_and_keeps_mapping():
    first = randomize_pairwise_assignment(
        pair_id="p1", candidate_a_id="model-a", candidate_b_id="model-b",
        response_a="Answer A", response_b="Answer B", seed=11,
    )
    second = randomize_pairwise_assignment(
        pair_id="p1", candidate_a_id="model-a", candidate_b_id="model-b",
        response_a="Answer A", response_b="Answer B", seed=11,
    )
    assert first == second
    assert {first.left_candidate_id, first.right_candidate_id} == {"model-a", "model-b"}
    assert {first.left_response, first.right_response} == {"Answer A", "Answer B"}


def test_position_bias_and_candidate_win_matrix_are_separate():
    outcomes = [
        PairwiseOutcome("p1", "model-a", "model-b", "left"),
        PairwiseOutcome("p2", "model-b", "model-a", "left"),
        PairwiseOutcome("p3", "model-a", "model-b", "tie"),
    ]
    report = position_bias_report(outcomes)
    assert report["n_ties"] == 1
    assert report["left_win_rate"] == pytest.approx(1.0)
    matrix = pairwise_win_matrix(["model-a", "model-b"], outcomes)
    assert matrix["model-a"]["model-b"] == 1
    assert matrix["model-b"]["model-a"] == 1


def test_pairwise_randomization_rejects_duplicate_candidates():
    with pytest.raises(ValueError, match="distinct"):
        randomize_pairwise_assignment(
            pair_id="p", candidate_a_id="same", candidate_b_id="same",
            response_a="A", response_b="B", seed=1,
        )


def test_judge_panel_rejects_evidence_not_present_in_candidate_response():
    async def run():
        async def call(_request):
            return {
                "score": 0.95,
                "rationale": "Looks supported.",
                "evidence": ["fabricated quotation"],
            }

        backend = CallableJudgeBackend("j1", "family-a", call)
        request = JudgeRequest(
            "c1", "question", "actual response text", "r", "1",
            "evidence", "Evidence support", evidence_required=True,
        )
        return await run_judge_panel(request, [backend])

    with pytest.raises(ValueError, match="not present"):
        asyncio.run(run())


def test_judge_panel_rejects_missing_required_evidence():
    async def run():
        async def call(_request):
            return {"score": 0.8, "rationale": "Supported.", "evidence": []}

        backend = CallableJudgeBackend("j1", "family-a", call)
        request = JudgeRequest(
            "c1", "question", "response with evidence", "r", "1",
            "evidence", "Evidence support", evidence_required=True,
        )
        return await run_judge_panel(request, [backend])

    with pytest.raises(ValueError, match="omitted required evidence"):
        asyncio.run(run())


def test_judge_panel_accepts_verifiable_evidence_quote():
    async def run():
        async def call(_request):
            return {
                "score": 0.8,
                "rationale": "The cited phrase supports the claim.",
                "evidence": ["supported phrase"],
            }

        backend = CallableJudgeBackend("j1", "family-a", call)
        request = JudgeRequest(
            "c1", "question", "This is a supported phrase in the answer.", "r", "1",
            "evidence", "Evidence support", evidence_required=True,
        )
        return await run_judge_panel(request, [backend])

    result = asyncio.run(run())
    assert result[0].evidence == ("supported phrase",)


def test_bradley_terry_ranks_consistent_winner_above_loser():
    from llm_eval_harness.judges import bradley_terry_ranking

    outcomes = [
        PairwiseOutcome("1", "a", "b", "left"),
        PairwiseOutcome("2", "a", "b", "left"),
        PairwiseOutcome("3", "a", "c", "left"),
        PairwiseOutcome("4", "b", "c", "left"),
        PairwiseOutcome("5", "a", "c", "left"),
        PairwiseOutcome("6", "b", "c", "left"),
    ]
    ranking = bradley_terry_ranking(["a", "b", "c"], outcomes)
    assert ranking["a"] > ranking["b"] > ranking["c"]
    assert sum(ranking.values()) == pytest.approx(3.0)


def test_bradley_terry_rejects_disconnected_comparison_graph():
    from llm_eval_harness.judges import bradley_terry_ranking

    with pytest.raises(ValueError, match="disconnected"):
        bradley_terry_ranking(
            ["a", "b", "c"],
            [PairwiseOutcome("1", "a", "b", "left")],
        )


def test_adjudication_queue_selects_only_large_disagreements():
    from llm_eval_harness.calibration import build_adjudication_queue

    queue = build_adjudication_queue([
        ("c1", "correctness", [0.9, 0.85], ["quote a"]),
        ("c2", "evidence", [0.1, 0.8], ["quote b"]),
    ], disagreement_threshold=0.25)
    assert len(queue) == 1
    assert queue[0].case_id == "c2"
    assert queue[0].reason == "score_spread_exceeds_threshold"


def test_calibration_report_can_be_stratified_by_criterion():
    from llm_eval_harness.calibration import Anchor, calibration_by_criterion

    report = calibration_by_criterion([
        Anchor("c1", "correctness", 1.0, 0.9),
        Anchor("c2", "evidence", 0.0, 0.2),
    ])
    assert report["correctness"]["n_anchors"] == 1
    assert report["evidence"]["mean_absolute_error"] == pytest.approx(0.2)
