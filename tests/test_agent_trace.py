from dataclasses import dataclass

from llm_eval_harness.agent_trace import extract_inspect_tool_events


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
        {"role": "assistant", "id": "x", "function": "lookup", "arguments": "{\"id\": 4}"},
        {"role": "tool", "tool_call_id": "x", "content": "found"},
    ]
    events = extract_inspect_tool_events(messages)
    assert events[0].arguments == {"id": 4}
    assert events[0].status == "success"
