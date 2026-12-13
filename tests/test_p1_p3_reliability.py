from llm_eval_harness.agent_trace import (
    AgentTrace,
    ToolEvent,
    TracePolicy,
    evaluate_trace_policy,
    extract_inspect_tool_events,
)
from llm_eval_harness.judges import PairwiseOutcome, crossover_decision


def test_nested_tool_calls_use_call_id_not_message_id():
    events = extract_inspect_tool_events([
        {"role": "assistant", "tool_calls": [
            {"id": "c1", "function": "read", "arguments": {"key": "x"}},
        ]},
        {"role": "tool", "id": "message-1", "tool_call_id": "c1", "content": "ok"},
    ])
    assert len(events) == 1
    assert events[0].status == "success"


def test_unknown_outcome_blocks_strict_policy():
    trace = AgentTrace("x", (ToolEvent(0, "read", {}, "unknown"),), "done")
    assert not evaluate_trace_policy(
        trace, TracePolicy(require_all_calls_successful=True)
    )["policy_compliant"]


def test_crossover_detects_position_preference():
    a = PairwiseOutcome("p", "a", "b", "left")
    b = PairwiseOutcome("p", "b", "a", "left")
    assert crossover_decision(a, b) == "disagreement"
    assert crossover_decision(a, PairwiseOutcome("p", "b", "a", "right")) == "a"
