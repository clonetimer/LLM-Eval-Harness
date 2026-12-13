"""Baseline agents for the bearing pack."""
from __future__ import annotations

from typing import Any

import numpy as np

from gold_first_eval.contract import Item
from gold_first_eval.packs.bearing_de import FAULT_CLASSES


class ChanceBaseline:
    name = "chance_uniform"

    def __init__(self, *, seed: int = 0):
        self.rng = np.random.default_rng(seed)

    def decide(self, item: Item) -> dict[str, Any]:
        return {"fault": str(self.rng.choice(FAULT_CLASSES))}


class HealthyNaturalBaseline:
    name = "natural_healthy"

    def decide(self, item: Item) -> dict[str, Any]:
        return {"fault": "healthy"}


class OracleBaseline:
    name = "oracle"

    def decide(self, item: Item) -> dict[str, Any]:
        return {"fault": item.gold.label}


__all__ = ["ChanceBaseline", "HealthyNaturalBaseline", "OracleBaseline"]
