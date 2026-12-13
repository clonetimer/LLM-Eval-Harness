import asyncio
import math
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.inspect


def test_gold_exact_scorer_returns_auditable_inspect_score():
    pytest.importorskip("inspect_ai")
    from inspect_ai.scorer import Target

    from llm_eval_harness.inspect_adapter import gold_exact_scorer

    scorer = gold_exact_scorer()
    state = SimpleNamespace(
        output=SimpleNamespace(completion="  Paris  "),
        sample_id="capital-fr",
        input_text="What is the capital of France?",
        model="test-model",
    )
    score = asyncio.run(scorer(state, Target(["Paris"])))

    assert score.value == 1.0
    assert score.metadata["case_id"] == "capital-fr"
    assert score.metadata["metadata"]["judge_kind"] == "deterministic_gold"
    assert score.metadata["input_sha256"]
    assert score.metadata["output_sha256"]


def test_agent_scorer_uses_environment_outcome_and_preserves_tool_events():
    pytest.importorskip("inspect_ai")
    from inspect_ai.scorer import Target

    from llm_eval_harness.inspect_adapter import agent_task_scorer

    scorer = agent_task_scorer()
    state = SimpleNamespace(
        output=SimpleNamespace(completion="The task is complete."),
        sample_id="agent-1",
        input_text="Find the latest telemetry.",
        model="agent-model",
        metadata={
            "task_success": True,
            "tool_events": [
                {"tool_name": "search", "status": "success", "result": "record-1"},
                {"tool_name": "read", "status": "error"},
            ],
        },
    )
    score = asyncio.run(scorer(state, Target(["Find and summarize telemetry"])))

    assert score.value == 1.0
    assert score.metadata["metadata"]["trace_metrics"]["successful_tool_calls"] == 1
    assert score.metadata["metadata"]["trace_metrics"]["failed_tool_calls"] == 1


def test_agent_scorer_refuses_agent_self_report_without_environment_outcome():
    pytest.importorskip("inspect_ai")
    from inspect_ai.scorer import Target

    from llm_eval_harness.inspect_adapter import agent_task_scorer

    scorer = agent_task_scorer()
    state = SimpleNamespace(
        output=SimpleNamespace(completion="I succeeded."),
        sample_id="agent-2",
        input_text="Perform a task.",
        model="agent-model",
        metadata={"tool_events": []},
    )
    score = asyncio.run(scorer(state, Target(["Success"])))
    assert math.isnan(score.value)
    assert score.reason == "missing_environment_task_outcome"
