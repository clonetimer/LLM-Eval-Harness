from pytest import approx

from llm_eval_harness.agent_trace import AgentTrace, normalize_tool_events, score_trace
from llm_eval_harness.audit import ItemAudit, aggregate, publish_gate
from llm_eval_harness.rubric import (
    Criterion,
    CriterionResult,
    Evidence,
    JudgeVote,
    Rubric,
    reduce_judges,
    score_rubric,
    validate_evidence,
)


def record(case_id="c1", score=0.8, status="scored"):
    return ItemAudit(
        case_id=case_id, model="m1", output="answer", rubric_version="r1",
        scorer_version="s1", status=status, score=score if status == "scored" else None,
    )


def test_unscored_is_not_zero_and_coverage_is_explicit():
    summary = aggregate([record(), record("c2", status="unscored")])
    assert summary["mean_score"] == 0.8
    assert summary["coverage"] == 0.5
    assert summary["n_unscored"] == 1


def test_audit_records_input_and_output_fingerprints():
    row = ItemAudit(
        case_id="c1", model="m1", input_text="question", output="answer",
        rubric_version="r1", scorer_version="s1", status="scored", score=1.0,
    )
    assert row.to_dict()["input_sha256"]
    assert row.to_dict()["output_sha256"]


def test_publish_gate_blocks_missing_coverage():
    ok, reasons = publish_gate([record(), record("c2", status="unscored")])
    assert not ok
    assert "insufficient_scoring_coverage" in reasons


def test_publish_gate_passes_complete_audited_run():
    assert publish_gate([record()])[0]


def test_evidence_must_be_verifiable():
    source = "The satellite entered safe mode after the voltage drop."
    assert validate_evidence(Evidence("safe mode", "telemetry note"), source)
    assert not validate_evidence(Evidence("safe mode", "telemetry note", 0, 9), source)


def test_rubric_requires_exact_criterion_coverage():
    rubric = Rubric("content", "1", (
        Criterion("correctness", "Factual correctness", 2),
        Criterion("evidence", "Evidence support", 1, requires_evidence=True),
    ))
    result = score_rubric(rubric, (
        CriterionResult("correctness", "scored", 1.0),
        CriterionResult("evidence", "unscored", None),
    ))
    assert result.status == "unscored"
    assert result.score is None
    assert result.coverage == approx(2 / 3)


def test_evidence_required_criterion_cannot_score_without_verifiable_quote():
    rubric = Rubric("content", "1", (
        Criterion("evidence", "Evidence support", 1, requires_evidence=True),
    ))
    result = score_rubric(
        rubric,
        [CriterionResult("evidence", "scored", 1.0, (Evidence("invented quote", "source-a"),))],
        evidence_sources={"source-a": "This is the actual source."},
    )
    assert result.status == "unscored"
    assert result.score is None


def test_evidence_required_criterion_scores_with_verified_quote():
    rubric = Rubric("content", "1", (
        Criterion("evidence", "Evidence support", 1, requires_evidence=True),
    ))
    result = score_rubric(
        rubric,
        [CriterionResult("evidence", "scored", 1.0, (Evidence("actual source", "source-a"),))],
        evidence_sources={"source-a": "This is the actual source."},
    )
    assert result.status == "scored"
    assert result.score == 1.0


def test_rubric_weighted_score_is_reproducible():
    rubric = Rubric("content", "1", (
        Criterion("correctness", "Factual correctness", 2),
        Criterion("style", "Style", 1),
    ))
    result = score_rubric(rubric, (
        CriterionResult("correctness", "scored", 1.0),
        CriterionResult("style", "scored", 0.0),
    ))
    assert result.score == approx(2 / 3)


def test_judge_panel_requires_independent_families():
    one_family = [JudgeVote("j1", "family-a", .8), JudgeVote("j2", "family-a", .9)]
    assert reduce_judges(one_family).status == "unscored"
    panel = [JudgeVote("j1", "family-a", .8), JudgeVote("j2", "family-b", .9)]
    assert reduce_judges(panel).status == "scored"


def test_judge_disagreement_is_not_averaged_away():
    panel = [JudgeVote("j1", "family-a", .1), JudgeVote("j2", "family-b", .9)]
    result = reduce_judges(panel)
    assert result.status == "disagreement"
    assert result.score is None


def test_agent_trace_distinguishes_intent_from_outcome():
    events = normalize_tool_events([
        {"tool_name": "search", "status": "success", "result": "found"},
        {"tool_name": "write", "status": "error"},
    ])
    trace = AgentTrace("task-1", events, "Done", task_success=False)
    result = score_trace(trace)
    assert result["tool_calls"] == 2
    assert result["successful_tool_calls"] == 1
    assert result["failed_tool_calls"] == 1
    assert result["task_success"] is False
