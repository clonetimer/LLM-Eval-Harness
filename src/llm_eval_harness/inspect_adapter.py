"""Inspect AI scorer adapters; Inspect remains an optional dependency."""
from __future__ import annotations

from typing import Any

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
