"""Metric tri-state registry: Scored / Profile / Retired, plus `unmeasured`.

A metric that was computed is not necessarily allowed to count. Only Scored
metrics backed by a concrete anchor may enter a composite; missing readings
remain unmeasured rather than being coerced to zero.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Any


class MetricState(str, Enum):
    SCORED = "scored"
    PROFILE = "profile"
    RETIRED = "retired"


class AnchorKind(str, Enum):
    NONE = "none"
    CODE = "code"
    BLIND_HUMAN = "blind_human"
    CROSS_FAMILY_JUDGE = "cross_family_judge"


@dataclass
class MetricReading:
    metric: str
    value: float | None
    measured: bool = True
    note: str = ""

    def __post_init__(self) -> None:
        if self.measured and self.value is None:
            raise ValueError(f"metric {self.metric!r} claims measured=True but value is None")
        if not self.measured and self.value is not None:
            raise ValueError(f"metric {self.metric!r} is unmeasured but carries a value")

    @classmethod
    def unmeasured(cls, metric: str, note: str = "") -> "MetricReading":
        return cls(metric=metric, value=None, measured=False, note=note)


@dataclass
class MetricSpec:
    name: str
    state: MetricState
    anchor: AnchorKind = AnchorKind.NONE
    anchor_note: str = ""
    retired_on: date | None = None
    retired_reason: str = ""
    owner_pack: str = ""

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("metric name must be non-empty")
        if self.state is MetricState.SCORED:
            self._validate_scored()
        if self.state is MetricState.RETIRED:
            self._validate_retired()

    def _validate_scored(self) -> None:
        if self.anchor is AnchorKind.NONE:
            raise ValueError(f"metric {self.name!r} cannot be Scored with anchor=NONE")
        if not self.anchor_note.strip():
            raise ValueError(f"metric {self.name!r} is Scored but anchor_note is empty")

    def _validate_retired(self) -> None:
        if self.retired_on is None or not self.retired_reason.strip():
            raise ValueError(f"metric {self.name!r} is Retired but lacks retirement metadata")

    @property
    def counts(self) -> bool:
        return self.state is MetricState.SCORED


class MetricRegistry:
    def __init__(self) -> None:
        self._specs: dict[str, MetricSpec] = {}
        self._readings: dict[tuple[str, str, str], MetricReading] = {}

    def register(self, spec: MetricSpec) -> None:
        existing = self._specs.get(spec.name)
        if existing is not None and existing != spec:
            raise ValueError(f"metric {spec.name!r} already registered with a different spec")
        self._specs[spec.name] = spec

    def register_many(self, specs: list[MetricSpec]) -> None:
        for spec in specs:
            self.register(spec)

    def spec(self, name: str) -> MetricSpec:
        if name not in self._specs:
            raise KeyError(f"unknown metric {name!r}; register it before reading it")
        return self._specs[name]

    def names(self) -> list[str]:
        return sorted(self._specs)

    def scored_names(self) -> list[str]:
        return sorted(n for n, s in self._specs.items() if s.counts)

    def profile_names(self) -> list[str]:
        return sorted(n for n, s in self._specs.items() if s.state is MetricState.PROFILE)

    def retired_names(self) -> list[str]:
        return sorted(n for n, s in self._specs.items() if s.state is MetricState.RETIRED)

    def record(self, model: str, item_id: str, reading: MetricReading) -> None:
        spec = self.spec(reading.metric)
        if spec.state is MetricState.RETIRED:
            raise ValueError(f"cannot record a reading for retired metric {reading.metric!r}")
        self._readings[(model, item_id, reading.metric)] = reading

    def reading(self, model: str, item_id: str, metric: str) -> MetricReading:
        key = (model, item_id, metric)
        if key not in self._readings:
            return MetricReading.unmeasured(metric, note="no reading recorded")
        return self._readings[key]

    def composite_inputs(self, model: str, item_id: str) -> dict[str, float]:
        out: dict[str, float] = {}
        for name in self.scored_names():
            r = self.reading(model, item_id, name)
            if r.measured:
                out[name] = float(r.value)  # type: ignore[arg-type]
        return out

    def unmeasured_scored(self, model: str, item_id: str) -> list[str]:
        return [n for n in self.scored_names() if not self.reading(model, item_id, n).measured]

    def coverage(self, model: str, item_ids: list[str]) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for name in self.names():
            got = sum(1 for i in item_ids if self.reading(model, i, name).measured)
            out[name] = {"measured": got, "total": len(item_ids),
                         "state": self._specs[name].state.value, "counts": self._specs[name].counts}
        return out

    def inventory(self) -> list[dict[str, Any]]:
        rows = []
        for name in self.names():
            spec = self._specs[name]
            rows.append({
                "metric": name, "state": spec.state.value, "counts": spec.counts,
                "anchor": spec.anchor.value, "anchor_note": spec.anchor_note,
                "retired_on": spec.retired_on.isoformat() if spec.retired_on else None,
                "retired_reason": spec.retired_reason, "owner_pack": spec.owner_pack,
            })
        return rows

    def clear_readings(self) -> None:
        self._readings.clear()


__all__ = ["AnchorKind", "MetricReading", "MetricRegistry", "MetricSpec", "MetricState"]
