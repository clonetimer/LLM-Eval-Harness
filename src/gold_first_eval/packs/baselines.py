"""Chance, natural and oracle baselines for the bearing PHM pack."""
from __future__ import annotations
from typing import Any
import numpy as np
from gold_first_eval.contract import Item
from gold_first_eval.packs.bearing_de import FAULT_CLASSES

class ChanceBaseline:
    def __init__(self, labels: tuple[str, ...] = FAULT_CLASSES, seed: int = 0):
        self.labels = labels
        self.rng = np.random.default_rng(seed)
        self.name = "chance_uniform"
    def decide(self, item: Item) -> dict[str, Any]:
        return {"fault": self.labels[int(self.rng.integers(0, len(self.labels)))]}

class MajorityNaturalBaseline:
    name = "natural_majority"
    def __init__(self, items: list[Item]):
        counts: dict[str, int] = {}
        for item in items:
            counts[str(item.gold.label)] = counts.get(str(item.gold.label), 0) + 1
        self.label = max(counts, key=counts.get)
    def decide(self, item: Item) -> dict[str, Any]:
        return {"fault": self.label}

class HealthyNaturalBaseline:
    name = "natural_healthy"
    def decide(self, item: Item) -> dict[str, Any]:
        return {"fault": "healthy"}

class OracleBaseline:
    name = "oracle"
    def decide(self, item: Item) -> dict[str, Any]:
        return {"fault": str(item.gold.label)}

__all__ = ["ChanceBaseline", "HealthyNaturalBaseline", "MajorityNaturalBaseline", "OracleBaseline"]
