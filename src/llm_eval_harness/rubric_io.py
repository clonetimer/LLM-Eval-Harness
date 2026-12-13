"""Stable JSON serialization for versioned evaluation rubrics."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .rubric import Criterion, Rubric


def rubric_from_dict(payload: dict[str, Any]) -> Rubric:
    if not isinstance(payload, dict):
        raise TypeError("rubric payload must be an object")
    if set(payload) != {"rubric_id", "version", "criteria"}:
        raise ValueError("rubric object must contain exactly rubric_id, version, criteria")
    criteria_payload = payload["criteria"]
    if not isinstance(criteria_payload, list):
        raise TypeError("rubric criteria must be an array")
    criteria = []
    for index, item in enumerate(criteria_payload):
        if not isinstance(item, dict):
            raise TypeError(f"criterion {index} must be an object")
        allowed = {
            "criterion_id", "description", "weight", "anchors", "requires_evidence"
        }
        if set(item) - allowed or not {"criterion_id", "description", "weight"} <= set(item):
            raise ValueError(f"criterion {index} has missing or unknown fields")
        anchors = item.get("anchors", [])
        if not isinstance(anchors, list) or any(not isinstance(anchor, str) for anchor in anchors):
            raise TypeError(f"criterion {index} anchors must be an array of strings")
        requires_evidence = item.get("requires_evidence", False)
        if not isinstance(requires_evidence, bool):
            raise TypeError(f"criterion {index} requires_evidence must be boolean")
        criteria.append(Criterion(
            criterion_id=str(item["criterion_id"]),
            description=str(item["description"]),
            weight=float(item["weight"]),
            anchors=tuple(anchors),
            requires_evidence=requires_evidence,
        ))
    return Rubric(
        rubric_id=str(payload["rubric_id"]),
        version=str(payload["version"]),
        criteria=tuple(criteria),
    )


def rubric_to_dict(rubric: Rubric) -> dict[str, Any]:
    return {
        "rubric_id": rubric.rubric_id,
        "version": rubric.version,
        "criteria": [
            {
                "criterion_id": criterion.criterion_id,
                "description": criterion.description,
                "weight": criterion.weight,
                "anchors": list(criterion.anchors),
                "requires_evidence": criterion.requires_evidence,
            }
            for criterion in rubric.criteria
        ],
    }


def load_rubric(path: str | Path) -> Rubric:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid rubric JSON: {exc}") from exc
    return rubric_from_dict(payload)


def dump_rubric(rubric: Rubric, path: str | Path) -> None:
    Path(path).write_text(
        json.dumps(rubric_to_dict(rubric), ensure_ascii=False, indent=2) + "\\n",
        encoding="utf-8",
    )
