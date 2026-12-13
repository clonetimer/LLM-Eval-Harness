import asyncio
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
    )
    score = asyncio.run(scorer(state, Target(["Paris"])))

    assert score.value == 1.0
    assert score.metadata["case_id"] == "capital-fr"
    assert score.metadata["metadata"]["judge_kind"] == "deterministic_gold"
    assert score.metadata["output_sha256"]
