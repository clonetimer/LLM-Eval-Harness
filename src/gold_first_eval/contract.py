"""The latent -> render -> gold contract.

This is the only genuinely core abstraction of a gold-first evaluation
framework. Everything else (metrics, gates, boards) is bookkeeping around it.

Design rules:
1. Latents are fixed before rendering; gold derives from the same latent.
2. The renderer is a pure function of the latent state.
3. Gold is code-derived, never hand-written.
4. Packs are plugins; the core pipeline does not import a domain pack.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

import numpy as np


@dataclass(frozen=True)
class LatentState:
    """Immutable latent configuration for one item."""
    item_id: str
    pack_id: str
    seed: int
    values: dict[str, Any] = field(default_factory=dict)

    def get(self, key: str) -> Any:
        if key not in self.values:
            raise KeyError(f"latent {self.item_id!r} has no key {key!r}; have {sorted(self.values)}")
        return self.values[key]


@dataclass
class Observation:
    """What the evaluated agent is allowed to see at decision time."""
    item_id: str
    signal: np.ndarray
    cutoff: int
    context: dict[str, Any] = field(default_factory=dict)
    sample_rate_hz: float | None = None

    def visible_digest(self) -> str:
        import hashlib
        h = hashlib.sha256()
        h.update(np.ascontiguousarray(self.signal, dtype=np.float64).tobytes())
        h.update(repr(sorted(self.context.items())).encode())
        h.update(str(self.cutoff).encode())
        return h.hexdigest()


@dataclass
class Gold:
    """Code-derived ground truth for one item."""
    item_id: str
    label: Any
    provenance: dict[str, Any] = field(default_factory=dict)
    hard_gate_keys: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.provenance:
            raise ValueError(
                f"gold for {self.item_id!r} has empty provenance; "
                "code-derived gold must record which latents produced it"
            )


@dataclass
class Item:
    """A complete latent/render/gold triple."""
    latent: LatentState
    observation: Observation
    gold: Gold

    def __post_init__(self) -> None:
        ids = {self.latent.item_id, self.observation.item_id, self.gold.item_id}
        if len(ids) != 1:
            raise ValueError(f"item_id mismatch across the triple: {sorted(ids)}")


@runtime_checkable
class Pack(Protocol):
    """A pack renders items and derives gold. It knows nothing about scoring."""
    pack_id: str

    def latents(self, rng: np.random.Generator, n: int) -> list[LatentState]: ...
    def render(self, latent: LatentState) -> Observation: ...
    def derive_gold(self, latent: LatentState) -> Gold: ...
    def score_core(self, item: Item, decision: Any) -> CoreScore: ...
    def hard_gate_rules(self) -> dict[str, str]: ...


@dataclass
class CoreScore:
    """Code-side result; gate=0 must carry explicit reasons."""
    gate: int
    d: float
    gate_reasons: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.gate not in (0, 1):
            raise ValueError(f"gate must be 0 or 1, got {self.gate!r}")
        if not 0.0 <= self.d <= 1.0:
            raise ValueError(f"d must be in [0, 1], got {self.d!r}")
        if self.gate == 0 and not self.gate_reasons:
            raise ValueError("gate=0 requires at least one gate_reason")


class PackRegistry:
    """Explicit registry; no import-time auto-discovery."""
    def __init__(self) -> None:
        self._packs: dict[str, Pack] = {}

    def register(self, pack: Pack) -> None:
        if not pack.pack_id:
            raise ValueError("pack_id must be non-empty")
        if pack.pack_id in self._packs:
            raise ValueError(f"pack {pack.pack_id!r} already registered")
        self._packs[pack.pack_id] = pack

    def get(self, pack_id: str) -> Pack:
        if pack_id not in self._packs:
            raise KeyError(f"unknown pack {pack_id!r}; have {sorted(self._packs)}")
        return self._packs[pack_id]

    def ids(self) -> list[str]:
        return sorted(self._packs)

    def clear(self) -> None:
        self._packs.clear()


PACK_REGISTRY = PackRegistry()


def build_items(pack: Pack, *, n: int, seed: int) -> list[Item]:
    """Produce n structurally checked items from one pack."""
    rng = np.random.default_rng(seed)
    latents = pack.latents(rng, n)
    if len(latents) != n:
        raise ValueError(f"pack {pack.pack_id!r} declared {len(latents)} latents, expected {n}")
    items: list[Item] = []
    seen: set[str] = set()
    for latent in latents:
        if latent.item_id in seen:
            raise ValueError(f"duplicate item_id {latent.item_id!r} from pack {pack.pack_id!r}")
        seen.add(latent.item_id)
        observation = pack.render(latent)
        if observation.item_id != latent.item_id:
            raise ValueError(f"render returned item_id {observation.item_id!r}, expected {latent.item_id!r}")
        gold = pack.derive_gold(latent)
        items.append(Item(latent=latent, observation=observation, gold=gold))
    return items


def assert_gold_is_deterministic(pack: Pack, items: list[Item]) -> None:
    """Re-derive Gold and fail if the same latent produces a different label."""
    for item in items:
        again = pack.derive_gold(item.latent)
        if again.label != item.gold.label:
            raise AssertionError(
                f"gold for {item.latent.item_id!r} is not deterministic: "
                f"{item.gold.label!r} -> {again.label!r}"
            )


__all__ = [
    "PACK_REGISTRY",
    "CoreScore",
    "Gold",
    "Item",
    "LatentState",
    "Observation",
    "Pack",
    "PackRegistry",
    "assert_gold_is_deterministic",
    "build_items",
]
