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


def test_agent_scorer_extracts_tool_outcomes_from_inspect_messages():
    pytest.importorskip("inspect_ai")
    from inspect_ai.scorer import Target

    from llm_eval_harness.inspect_adapter import agent_task_scorer

    class MessageToolCall:
        def __init__(self, id, function, arguments):
            self.id = id
            self.function = function
            self.arguments = arguments

    class MessageTool:
        def __init__(self, id, content, error=None):
            self.id = id
            self.content = content
            self.error = error

    scorer = agent_task_scorer()
    state = SimpleNamespace(
        output=SimpleNamespace(completion="Found the telemetry record."),
        sample_id="agent-transcript",
        input_text="Find telemetry.",
        model="agent-model",
        metadata={"task_success": True},
        messages=[
            MessageToolCall("c1", "search", {"query": "telemetry"}),
            MessageTool("c1", "record-42"),
            MessageToolCall("c2", "read", {"id": "record-42"}),
            MessageTool("c2", "backend unavailable", "timeout"),
        ],
    )
    score = asyncio.run(scorer(state, Target(["record-42"])))
    metrics = score.metadata["metadata"]["trace_metrics"]
    assert metrics["tool_calls"] == 2
    assert metrics["successful_tool_calls"] == 1
    assert metrics["failed_tool_calls"] == 1


def test_agent_inspect_scorer_records_environment_trace_policy_violations():
    pytest.importorskip("inspect_ai")
    from inspect_ai.scorer import Target

    from llm_eval_harness.inspect_adapter import agent_task_scorer

    scorer = agent_task_scorer()
    state = SimpleNamespace(
        output=SimpleNamespace(completion="Finished."),
        sample_id="agent-policy",
        input_text="Search for a record.",
        model="agent-model",
        metadata={
            "task_success": True,
            "tool_events": [
                {"tool_name": "search", "status": "success"},
                {"tool_name": "shell", "status": "success"},
            ],
            "trace_policy": {
                "allowed_tools": ["search", "read"],
                "forbidden_tools": ["shell"],
                "required_tools": ["search"],
                "max_tool_calls": 2,
            },
        },
    )
    score = asyncio.run(scorer(state, Target(["success"])))
    policy = score.metadata["metadata"]["trace_policy_metrics"]
    assert policy["policy_compliant"] is False
    assert "forbidden_tools:shell" in policy["violations"]
    assert score.value == 0.0
    assert "policy was violated" in score.explanation
