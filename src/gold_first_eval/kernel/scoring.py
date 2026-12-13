"""Composite scoring with a hard-gate multiplier."""
from __future__ import annotations

from dataclasses import dataclass, field
from statistics import mean
from typing import Any

from gold_first_eval.contract import CoreScore, Item
from gold_first_eval.kernel.metrics import MetricRegistry, MetricState


@dataclass
class ItemScore:
    model: str
    item_id: str
    g: int
    d: float
    q: float | None
    q_counted: bool
    gate_reasons: tuple[str, ...] = ()
    notes: dict[str, Any] = field(default_factory=dict)

    @property
    def s(self) -> float:
        if self.g == 0:
            return 0.0
        if self.q_counted and self.q is not None:
            return self.g * self.d * (1.0 + self.q) / 2.0
        return self.g * self.d

    @property
    def q_status(self) -> str:
        if self.q is None:
            return "absent"
        return "counted" if self.q_counted else "profile_only"


def score_item(item: Item, core: CoreScore, *, model: str, q: float | None,
               q_has_anchor: bool) -> ItemScore:
    if q is not None and not 0.0 <= q <= 1.0:
        raise ValueError(f"Q must be in [0, 1] or None, got {q!r}")
    q_counted = q is not None and q_has_anchor
    return ItemScore(model=model, item_id=item.latent.item_id, g=core.gate, d=core.d,
                     q=q, q_counted=q_counted, gate_reasons=core.gate_reasons,
                     notes={"q_anchor": q_has_anchor})


def q_anchor_from_registry(registry: MetricRegistry, metric: str = "Q") -> bool:
    try:
        spec = registry.spec(metric)
    except KeyError:
        return False
    return spec.state is MetricState.SCORED and spec.anchor.value != "none"


@dataclass
class ArmSummary:
    model: str
    n: int
    mean_s: float
    gate_zero_rate: float
    q_counted_rate: float
    mean_d: float


def summarize(scores: list[ItemScore]) -> ArmSummary:
    if not scores:
        raise ValueError("cannot summarize an empty score list")
    model = scores[0].model
    if any(s.model != model for s in scores):
        raise ValueError("summarize() received scores from more than one model")
    n = len(scores)
    return ArmSummary(model=model, n=n, mean_s=mean(s.s for s in scores),
                      gate_zero_rate=sum(1 for s in scores if s.g == 0) / n,
                      q_counted_rate=sum(1 for s in scores if s.q_counted) / n,
                      mean_d=mean(s.d for s in scores))


def three_arm_report(measured: list[ItemScore], *, chance: list[ItemScore],
                     natural: list[ItemScore]) -> dict[str, Any]:
    m, c, nat = summarize(measured), summarize(chance), summarize(natural)
    return {"arms": {"chance": c, "natural": nat, "measured": m},
            "excess_over_chance": m.mean_s - c.mean_s,
            "excess_over_natural": m.mean_s - nat.mean_s,
            "verdict": _verdict(m, c, nat)}


def _verdict(m: ArmSummary, c: ArmSummary, nat: ArmSummary) -> str:
    if m.mean_s <= c.mean_s:
        return "at_or_below_chance -- task or model is not working"
    if m.mean_s <= nat.mean_s:
        return "at_or_below_natural_baseline -- model may be using a shortcut"
    return "above_both_baselines"


__all__ = ["ArmSummary", "ItemScore", "q_anchor_from_registry", "score_item", "summarize", "three_arm_report"]
