"""gold_first_eval -- a domain-agnostic gold-first evaluation kernel.

Extracted from the review of thetahealth/Health-Agent-Environment v1.6.0.
See README.md for the boundary: what was taken, what was replaced, and which
of HAEnv's defects are structurally closed here.
"""

from gold_first_eval.contract import (
    PACK_REGISTRY,
    CoreScore,
    Gold,
    Item,
    LatentState,
    Observation,
    Pack,
    build_items,
)
from gold_first_eval.kernel.board import ItemTable, aggregate_from_table, build_table
from gold_first_eval.kernel.leakage import LeakReport, run_leak_suite
from gold_first_eval.kernel.metrics import (
    AnchorKind,
    MetricReading,
    MetricRegistry,
    MetricSpec,
    MetricState,
)
from gold_first_eval.kernel.provenance import (
    Fingerprint,
    NotPublishable,
    StampedRow,
    publish_gate,
    restamp_rows,
)
from gold_first_eval.kernel.scoring import ItemScore, score_item, summarize, three_arm_report

__version__ = "0.1.0"

__all__ = [
    "PACK_REGISTRY",
    "AnchorKind",
    "CoreScore",
    "Fingerprint",
    "Gold",
    "Item",
    "ItemScore",
    "ItemTable",
    "LatentState",
    "LeakReport",
    "MetricReading",
    "MetricRegistry",
    "MetricSpec",
    "MetricState",
    "NotPublishable",
    "Observation",
    "Pack",
    "StampedRow",
    "__version__",
    "aggregate_from_table",
    "build_items",
    "build_table",
    "publish_gate",
    "restamp_rows",
    "run_leak_suite",
    "score_item",
    "summarize",
    "three_arm_report",
]
