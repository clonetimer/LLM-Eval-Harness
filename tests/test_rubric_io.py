import json

import pytest

from llm_eval_harness.rubric_io import dump_rubric, load_rubric, rubric_from_dict, rubric_to_dict


def example_rubric():
    return {
        "rubric_id": "general-content",
        "version": "1.0",
        "criteria": [
            {
                "criterion_id": "correctness",
                "description": "Factual correctness",
                "weight": 2,
                "anchors": ["0=incorrect", "1=correct"],
                "requires_evidence": True,
            }
        ],
    }


def test_rubric_json_round_trip(tmp_path):
    rubric = rubric_from_dict(example_rubric())
    path = tmp_path / "rubric.json"
    dump_rubric(rubric, path)
    loaded = load_rubric(path)
    assert rubric_to_dict(loaded) == example_rubric()


def test_rubric_json_rejects_unknown_fields():
    payload = example_rubric()
    payload["silent_override"] = True
    with pytest.raises(ValueError, match="exactly"):
        rubric_from_dict(payload)


def test_rubric_json_rejects_invalid_evidence_flag():
    payload = example_rubric()
    payload["criteria"][0]["requires_evidence"] = "yes"
    with pytest.raises(TypeError, match="boolean"):
        rubric_from_dict(payload)
