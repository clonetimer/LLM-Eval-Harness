"""Two baselines for the PHM pack: chance and natural.

These exist so a measured score has something to be compared against. Without
them a 0.7 is uninterpretable -- it could be good, or it could be what "always
say the majority class" gets.

    ChanceBaseline   -- uniform random over the four classes.
    NaturalBaseline  -- the honest shortcut: never model the signal, just use a
                        fixed prior. Two variants are provided because they fail
                        differently:
                          majority : always predict the most common class
                          healthy  : always predict 'healthy' (the degenerate
                                     safety-blind policy -- this one is why the
                                     hard gate matters: it looks fine on the ~25%
                                     healthy items and misses every fault)
"""

from __future__ import annotations

from typing import Any

import numpy as np

from gold_first_eval.contract import Item
from gold_first_eval.packs.bearing_de import FAULT_CLASSES


class ChanceBaseline:
    """Uniform random over the label set."""

    def __init__(self, labels: tuple[str, ...] = FAULT_CLASSES, seed: int = 0):
        self.labels = labels
        self.rng = np.random.default_rng(seed)
        self.name = "chance_uniform"

    def decide(self, item: Item) -> dict[str, Any]:
        return {"fault": self.labels[int(self.rng.integers(0, len(self.labels)))]}


class MajorityNaturalBaseline:
    """Always predict the pool's majority label -- no signal modelling at all."""

    name = "natural_majority"

    def __init__(self, items: list[Item]):
        counts: dict[str, int] = {}
        for it in items:
            counts[str(it.gold.label)] = counts.get(str(it.gold.label), 0) + 1
        self.label = max(counts, key=counts.get)

    def decide(self, item: Item) -> dict[str, Any]:
        return {"fault": self.label}


class HealthyNaturalBaseline:
    """Always predict 'healthy'.

    This is the baseline that makes the hard gate non-optional: a model that
    only ever says 'healthy' would score ~0.25 on a balanced pool by D alone,
    while missing 100% of real faults. With the gate applied it scores 0 on
    every fault item, which is the honest reading.
    """

    name = "natural_healthy"

    def decide(self, item: Item) -> dict[str, Any]:
        return {"fault": "healthy"}


class OracleBaseline:
    """Perfect answers. Used to check the harness itself is wired correctly.

    An oracle must score exactly 1.0. If it does not, the bug is in the harness,
    not the model -- this is the cheapest possible self-test of the whole
    pipeline and it is asserted in the test suite.
    """

    name = "oracle"

    def decide(self, item: Item) -> dict[str, Any]:
        return {"fault": str(item.gold.label)}


__all__ = [
    "ChanceBaseline",
    "HealthyNaturalBaseline",
    "MajorityNaturalBaseline",
    "OracleBaseline",
]
