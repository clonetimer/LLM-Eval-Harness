import json

import pytest

from llm_eval_harness.cli import load_audit_jsonl


def test_load_audit_jsonl_round_trips_audit_record(tmp_path):
    path = tmp_path / "items.jsonl"
    path.write_text(json.dumps({
        "case_id": "c1", "model": "m1", "input_text": "question",
        "output": "answer", "rubric_version": "r1", "scorer_version": "s1",
        "status": "scored", "score": 1.0, "evidence": ["answer"],
        "rationale": "exact match", "metadata": {},
    }) + "\n", encoding="utf-8")
    records = load_audit_jsonl(path)
    assert records[0].case_id == "c1"
    assert records[0].input_text == "question"


def test_load_audit_jsonl_reports_bad_line(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text('{"model":"missing-case-id"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="line 1"):
        load_audit_jsonl(path)
