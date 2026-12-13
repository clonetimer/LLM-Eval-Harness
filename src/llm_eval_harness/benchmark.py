"""Versioned benchmark/run manifests and strict comparison compatibility."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from hashlib import sha256
from typing import Any


@dataclass(frozen=True)
class DatasetManifest:
    dataset_id: str
    version: str
    split: str
    item_ids: tuple[str, ...]
    content_sha256: str

    def __post_init__(self) -> None:
        if not self.dataset_id or not self.version or not self.split:
            raise ValueError("dataset identity, version, and split are required")
        if not self.item_ids or len(self.item_ids) != len(set(self.item_ids)):
            raise ValueError("dataset item_ids must be non-empty and unique")
        if len(self.content_sha256) != 64 or any(
            char not in "0123456789abcdef" for char in self.content_sha256.lower()
        ):
            raise ValueError("dataset content_sha256 must be a SHA-256 hex digest")


@dataclass(frozen=True)
class RunManifest:
    run_id: str
    model_id: str
    dataset: DatasetManifest
    rubric_id: str
    rubric_version: str
    scorer_version: str
    judge_config_sha256: str
    pack_fingerprint: str
    generation_config: dict[str, Any]

    def __post_init__(self) -> None:
        required = (
            self.run_id, self.model_id, self.rubric_id, self.rubric_version,
            self.scorer_version, self.pack_fingerprint,
        )
        if any(not value for value in required):
            raise ValueError("run identity and scoring provenance fields are required")
        for name, digest in (
            ("judge_config_sha256", self.judge_config_sha256),
            ("pack_fingerprint", self.pack_fingerprint),
        ):
            if len(digest) != 64 or any(
                char not in "0123456789abcdef" for char in digest.lower()
            ):
                raise ValueError(f"{name} must be a SHA-256 hex digest")


def manifest_sha256(manifest: RunManifest) -> str:
    canonical = json.dumps(asdict(manifest), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(canonical.encode("utf-8")).hexdigest()


def compatibility_mismatches(a: RunManifest, b: RunManifest) -> tuple[str, ...]:
    """Return all protocol differences that invalidate a paired comparison."""
    checks = {
        "dataset_id": (a.dataset.dataset_id, b.dataset.dataset_id),
        "dataset_version": (a.dataset.version, b.dataset.version),
        "dataset_split": (a.dataset.split, b.dataset.split),
        "dataset_content_sha256": (a.dataset.content_sha256, b.dataset.content_sha256),
        "dataset_item_ids": (a.dataset.item_ids, b.dataset.item_ids),
        "rubric_id": (a.rubric_id, b.rubric_id),
        "rubric_version": (a.rubric_version, b.rubric_version),
        "scorer_version": (a.scorer_version, b.scorer_version),
        "judge_config_sha256": (a.judge_config_sha256, b.judge_config_sha256),
        "pack_fingerprint": (a.pack_fingerprint, b.pack_fingerprint),
        "generation_config": (
            json.dumps(a.generation_config, sort_keys=True, separators=(",", ":")),
            json.dumps(b.generation_config, sort_keys=True, separators=(",", ":")),
        ),
    }
    return tuple(name for name, (left, right) in checks.items() if left != right)


def require_compatible_runs(a: RunManifest, b: RunManifest) -> None:
    mismatches = compatibility_mismatches(a, b)
    if mismatches:
        raise ValueError("incompatible evaluation runs: " + ", ".join(mismatches))


def run_manifest_from_dict(payload: dict[str, Any]) -> RunManifest:
    if not isinstance(payload, dict) or set(payload) != {
        "run_id", "model_id", "dataset", "rubric_id", "rubric_version",
        "scorer_version", "judge_config_sha256", "pack_fingerprint", "generation_config",
    }:
        raise ValueError("run manifest has missing or unknown fields")
    dataset = payload["dataset"]
    if not isinstance(dataset, dict) or set(dataset) != {
        "dataset_id", "version", "split", "item_ids", "content_sha256",
    }:
        raise ValueError("dataset manifest has missing or unknown fields")
    if not isinstance(dataset["item_ids"], list) or any(
        not isinstance(item, str) for item in dataset["item_ids"]
    ):
        raise TypeError("dataset item_ids must be an array of strings")
    if not isinstance(payload["generation_config"], dict):
        raise TypeError("generation_config must be an object")
    return RunManifest(
        run_id=str(payload["run_id"]),
        model_id=str(payload["model_id"]),
        dataset=DatasetManifest(
            dataset_id=str(dataset["dataset_id"]),
            version=str(dataset["version"]),
            split=str(dataset["split"]),
            item_ids=tuple(dataset["item_ids"]),
            content_sha256=str(dataset["content_sha256"]),
        ),
        rubric_id=str(payload["rubric_id"]),
        rubric_version=str(payload["rubric_version"]),
        scorer_version=str(payload["scorer_version"]),
        judge_config_sha256=str(payload["judge_config_sha256"]),
        pack_fingerprint=str(payload["pack_fingerprint"]),
        generation_config=payload["generation_config"],
    )



def paired_run_comparison(
    manifest_a: RunManifest,
    scores_a: dict[str, float],
    manifest_b: RunManifest,
    scores_b: dict[str, float],
    *,
    confidence: float = 0.95,
    resamples: int = 4000,
    seed: int = 0,
) -> dict[str, Any]:
    """Compare two model runs only when the frozen evaluation protocol is identical."""
    require_compatible_runs(manifest_a, manifest_b)
    expected_ids = set(manifest_a.dataset.item_ids)
    if set(scores_a) != expected_ids or set(scores_b) != expected_ids:
        raise ValueError("each model must provide exactly one score for every manifest item")
    for model_scores in (scores_a, scores_b):
        if any(
            isinstance(score, bool) or not isinstance(score, (int, float))
            or not 0.0 <= score <= 1.0
            for score in model_scores.values()
        ):
            raise ValueError("paired run scores must be finite numeric values in [0, 1]")
    from .analysis import paired_model_comparison

    return paired_model_comparison(
        scores_a, scores_b, confidence=confidence, resamples=resamples, seed=seed
    )
