"""Framework-neutral normalization and deterministic checks for Agent tool traces."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ToolEvent:
    index: int
    tool_name: str
    arguments: dict[str, Any]
    status: str
    result: str | None = None

    def __post_init__(self) -> None:
        if self.index < 0 or not self.tool_name:
            raise ValueError("tool event requires a non-negative index and tool_name")
        if self.status not in {"success", "error", "rejected", "unknown"}:
            raise ValueError(f"unsupported tool status: {self.status}")


@dataclass(frozen=True)
class AgentTrace:
    task_id: str
    events: tuple[ToolEvent, ...]
    final_answer: str
    task_success: bool | None = None

    def __post_init__(self) -> None:
        if not self.task_id:
            raise ValueError("task_id is required")
        indices = [event.index for event in self.events]
        if indices != sorted(indices) or len(indices) != len(set(indices)):
            raise ValueError("tool events must have unique, increasing indices")


def normalize_tool_events(events: Iterable[dict[str, Any]]) -> tuple[ToolEvent, ...]:
    normalized = []
    for index, event in enumerate(events):
        normalized.append(
            ToolEvent(
                index=int(event.get("index", index)),
                tool_name=str(event.get("tool_name", "")),
                arguments=dict(event.get("arguments") or {}),
                status=str(event.get("status", "unknown")),
                result=None if event.get("result") is None else str(event["result"]),
            )
        )
    return tuple(normalized)


def score_trace(trace: AgentTrace) -> dict[str, Any]:
    total = len(trace.events)
    successful = sum(event.status == "success" for event in trace.events)
    failed = sum(event.status in {"error", "rejected"} for event in trace.events)
    return {
        "task_success": trace.task_success,
        "tool_calls": total,
        "successful_tool_calls": successful,
        "failed_tool_calls": failed,
        "tool_success_rate": successful / total if total else None,
        "has_final_answer": bool(trace.final_answer.strip()),
        "status": "scored" if trace.task_success is not None else "profile_only",
    }


def _field(value: Any, name: str, default: Any = None) -> Any:
    if isinstance(value, dict):
        return value.get(name, default)
    return getattr(value, name, default)


def extract_inspect_tool_events(messages: Iterable[Any]) -> tuple[ToolEvent, ...]:
    """Extract ordered tool calls and outcomes from Inspect-style message objects.

    A tool call is successful only when a matching tool-result message exists and
    does not carry an error. Calls without a result remain 'unknown'.
    """
    calls: list[dict[str, Any]] = []
    results: dict[str, Any] = {}
    for message in messages:
        message_type = type(message).__name__.lower()
        role = str(_field(message, "role", "")).lower()
        function = _field(message, "function")
        call_id = _field(message, "id") or _field(message, "call_id")

        is_tool_call = "toolcall" in message_type or (
            role == "assistant" and function is not None
        )
        is_tool_result = "tool" in message_type or role == "tool"

        if is_tool_call:
            arguments = _field(message, "arguments", {}) or {}
            if isinstance(arguments, str):
                import json
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError:
                    arguments = {"_raw": arguments}
            calls.append({
                "id": str(call_id or len(calls)),
                "tool_name": str(function or _field(message, "name", "unknown")),
                "arguments": dict(arguments) if isinstance(arguments, dict) else {"_raw": arguments},
            })
        elif is_tool_result:
            result_id = str(call_id or _field(message, "tool_call_id", ""))
            if result_id:
                results[result_id] = message

    events: list[ToolEvent] = []
    for index, call in enumerate(calls):
        result = results.get(call["id"])
        if result is None:
            status = "unknown"
            result_text = None
        else:
            error = _field(result, "error")
            status = "error" if error else "success"
            raw_result = _field(result, "content", _field(result, "result", ""))
            result_text = str(error or raw_result)
        events.append(ToolEvent(
            index=index,
            tool_name=call["tool_name"],
            arguments=call["arguments"],
            status=status,
            result=result_text,
        ))
    return tuple(events)
