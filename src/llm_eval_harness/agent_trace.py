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
