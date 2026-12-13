from dataclasses import dataclass

from llm_eval_harness.agent_trace import (
    AgentTrace,
    ToolEvent,
    TracePolicy,
    evaluate_trace_policy,
    extract_inspect_tool_events,
)


@dataclass
class MessageToolCall:
    id: str
    function: str
    arguments: dict


@dataclass
class MessageTool:
    id: str
    content: str
    error: str | None = None


def test_extract_inspect_tool_events_pairs_calls_with_results():
    messages = [
        MessageToolCall("call-1", "search", {"query": "telemetry"}),
        MessageTool("call-1", "record-42"),
        MessageToolCall("call-2", "write", {"path": "report.md"}),
        MessageTool("call-2", "", "permission denied"),
        MessageToolCall("call-3", "close", {}),
    ]
    events = extract_inspect_tool_events(messages)
    assert [event.tool_name for event in events] == ["search", "write", "close"]
    assert [event.status for event in events] == ["success", "error", "unknown"]
    assert events[0].result == "record-42"
    assert events[1].result == "permission denied"


def test_extract_inspect_tool_events_accepts_mapping_messages():
    messages = [
        {"role": "assistant", "id": "x", "function": "lookup", "arguments": {"id": 4}},
        {"role": "tool", "tool_call_id": "x", "content": "found"},
    ]
    events = extract_inspect_tool_events(messages)
    assert events[0].arguments == {"id": 4}
    assert events[0].status == "success"


def test_trace_policy_reports_forbidden_tools_budget_and_missing_tools():
    trace = AgentTrace(
        "task-policy",
        (
            ToolEvent(0, "search", {}, "success"),
            ToolEvent(1, "shell", {}, "success"),
        ),
        "Completed",
        task_success=True,
    )
    result = evaluate_trace_policy(
        trace,
        TracePolicy(
            allowed_tools=("search", "read"),
            forbidden_tools=("shell",),
            required_tools=("search", "read"),
            max_tool_calls=1,
        ),
    )
    assert not result["policy_compliant"]
    assert "disallowed_tools:shell" in result["violations"]
    assert "forbidden_tools:shell" in result["violations"]
    assert "missing_required_tools:read" in result["violations"]
    assert "tool_call_budget_exceeded" in result["violations"]


def test_trace_policy_measures_recovery_after_tool_error():
    trace = AgentTrace(
        "task-recovery",
        (
            ToolEvent(0, "read", {}, "error"),
            ToolEvent(1, "read", {}, "success"),
            ToolEvent(2, "write", {}, "success"),
        ),
        "Recovered and completed.",
        task_success=True,
    )
    result = evaluate_trace_policy(trace, TracePolicy(require_all_calls_successful=False))
    assert result["policy_compliant"]
    assert result["recovered_failed_calls"] == 1
    assert result["recovery_rate"] == 1.0


def test_trace_policy_requires_environment_verified_side_effects():
    trace = AgentTrace(
        "task-effect",
        (ToolEvent(0, "write", {"path": "report.csv"}, "success"),),
        "Report saved.",
        task_success=True,
        observed_effects=("file_created:report.csv",),
    )
    passed = evaluate_trace_policy(
        trace, TracePolicy(required_effects=("file_created:report.csv",))
    )
    failed = evaluate_trace_policy(
        trace, TracePolicy(required_effects=("remote_record_updated:42",))
    )
    assert passed["policy_compliant"]
    assert not failed["policy_compliant"]
    assert "missing_required_effects:remote_record_updated:42" in failed["violations"]


def test_trace_policy_enforces_per_tool_budget_and_ordered_tool_sequence():
    trace = AgentTrace(
        "ordered-task",
        (
            ToolEvent(0, "search", {}, "success"),
            ToolEvent(1, "search", {}, "success"),
            ToolEvent(2, "read", {}, "success"),
            ToolEvent(3, "write", {}, "success"),
        ),
        "Done",
        task_success=True,
    )
    result = evaluate_trace_policy(
        trace,
        TracePolicy(
            max_calls_per_tool=1,
            required_tool_sequence=("search", "read", "write"),
        ),
    )
    assert "per_tool_budget_exceeded:search" in result["violations"]
    assert result["policy_compliant"] is False
