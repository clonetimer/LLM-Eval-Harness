"""Inspect AI scorer adapters; Inspect remains an optional dependency."""
from __future__ import annotations

from typing import Any

from .agent_trace import (
    AgentTrace,
    TracePolicy,
    evaluate_trace_policy,
    extract_inspect_tool_events,
    normalize_tool_events,
    score_trace,
)
from .audit import ItemAudit, content_hash


def gold_exact_scorer():
    """Create a deterministic exact-match Inspect scorer against Target.text."""
    try:
        from inspect_ai.scorer import Score, mean, scorer, stderr
    except ImportError as exc:  # pragma: no cover - exercised in minimal installs
        raise RuntimeError("Install the 'inspect' extra to use Inspect AI adapters") from exc

    @scorer(metrics=[mean(), stderr()])
    def gold_exact():
        async def score(state: Any, target: Any) -> Score:
            output = state.output.completion
            expected = target.text
            matched = output.strip() == expected.strip()
            case_id = str(getattr(state, "sample_id", "unknown"))
            audit = ItemAudit(
                case_id=case_id,
                model=str(getattr(state, "model", "inspect-model")),
                output=output,
                input_text=str(getattr(state, "input_text", "")),
                rubric_version="gold-exact/1",
                scorer_version="gold-exact/1",
                status="scored",
                score=1.0 if matched else 0.0,
                evidence=(expected,) if matched else (),
                rationale="Exact normalized comparison against the declared Gold target.",
                metadata={"expected_sha256": content_hash(expected), "judge_kind": "deterministic_gold"},
            )
            return Score(
                value=audit.score,
                answer=output,
                explanation=audit.rationale,
                metadata=audit.to_dict(),
            )
        return score

    return gold_exact()


def agent_task_scorer():
    """Create an Inspect scorer for environment-verified Agent task outcomes.

    Sample metadata must contain:
      - tool_events: ordered tool events with tool_name/status/arguments/result
      - task_success: environment-verified boolean, not the agent's self-report
    """
    try:
        from inspect_ai.scorer import Score, mean, scorer, stderr
    except ImportError as exc:  # pragma: no cover - exercised in minimal installs
        raise RuntimeError("Install the 'inspect' extra to use Inspect AI adapters") from exc

    @scorer(metrics=[mean(), stderr()])
    def agent_task():
        async def score(state: Any, target: Any) -> Score:
            metadata = getattr(state, "metadata", {}) or {}
            task_success = metadata.get("task_success")
            if not isinstance(task_success, bool):
                return Score.unscored(
                    reason="missing_environment_task_outcome",
                    explanation="Agent task scoring requires an environment-verified task_success boolean.",
                )

            events = (
                normalize_tool_events(metadata["tool_events"])
                if "tool_events" in metadata
                else extract_inspect_tool_events(getattr(state, "messages", []))
            )
            trace = AgentTrace(
                task_id=str(getattr(state, "sample_id", "unknown")),
                events=events,
                final_answer=state.output.completion,
                task_success=task_success,
                observed_effects=tuple(metadata.get("observed_effects", [])),
            )
            trace_metrics = score_trace(trace)
            policy_data = metadata.get("trace_policy")
            policy_metrics = None
            if policy_data is not None:
                if not isinstance(policy_data, dict):
                    raise TypeError("trace_policy metadata must be an object")
                policy_metrics = evaluate_trace_policy(trace, TracePolicy(**policy_data))
            policy_pass = policy_metrics is None or policy_metrics["policy_compliant"]
            final_score = 1.0 if task_success and policy_pass else 0.0
            rationale = (
                "Environment task outcome and declared trace policy both passed."
                if task_success and policy_pass
                else "Environment task outcome failed."
                if not task_success
                else "Environment task succeeded, but the declared tool-use policy was violated."
            )
            audit = ItemAudit(
                case_id=str(getattr(state, "sample_id", "unknown")),
                model=str(getattr(state, "model", "inspect-model")),
                input_text=str(getattr(state, "input_text", "")),
                output=state.output.completion,
                rubric_version="agent-task/1",
                scorer_version="inspect-agent-task/1",
                status="scored",
                score=final_score,
                rationale=rationale,
                metadata={
                    "trace_metrics": trace_metrics,
                    "trace_policy_metrics": policy_metrics,
                    "tool_events": metadata.get("tool_events", []),
                },
            )
            return Score(
                value=audit.score,
                answer=state.output.completion,
                explanation=audit.rationale,
                metadata=audit.to_dict(),
            )
        return score

    return agent_task()
