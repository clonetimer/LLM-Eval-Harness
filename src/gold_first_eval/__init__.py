"""Original Gold-first evaluation kernel, migrated without algorithm rewrites."""
from gold_first_eval.contract import CoreScore, Gold, Item, LatentState, Observation, PACK_REGISTRY, Pack, build_items
from gold_first_eval.kernel.board import ItemTable, aggregate_from_table, build_table
from gold_first_eval.kernel.leakage import LeakReport, run_leak_suite
from gold_first_eval.kernel.metrics import AnchorKind, MetricReading, MetricRegistry, MetricSpec, MetricState
from gold_first_eval.kernel.provenance import Fingerprint, NotPublishable, StampedRow, publish_gate, restamp_rows
from gold_first_eval.kernel.scoring import ItemScore, score_item, summarize, three_arm_report

__version__ = "0.1.0"
