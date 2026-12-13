"""A PHM pack: single-channel drive-end vibration with injected bearing faults."""
from __future__ import annotations

from typing import Any

import numpy as np

from gold_first_eval.contract import CoreScore, Gold, Item, LatentState, Observation

_N_BALLS = 9
_BALL_DIAMETER_MM = 7.94
_PITCH_DIAMETER_MM = 39.04
_CONTACT_ANGLE_DEG = 0.0
FAULT_CLASSES = ("healthy", "inner_race", "outer_race", "ball")
_DEFAULT_RPM = 1797.0
_SAMPLE_RATE_HZ = 12_000.0


def characteristic_frequencies(rpm: float) -> dict[str, float]:
    fr = rpm / 60.0
    ratio = (_BALL_DIAMETER_MM / _PITCH_DIAMETER_MM) * np.cos(np.deg2rad(_CONTACT_ANGLE_DEG))
    bpfo = (_N_BALLS / 2.0) * fr * (1.0 - ratio)
    bpfi = (_N_BALLS / 2.0) * fr * (1.0 + ratio)
    bsf = (_PITCH_DIAMETER_MM / (2.0 * _BALL_DIAMETER_MM)) * fr * (1.0 - ratio**2)
    return {"outer_race": float(bpfo), "inner_race": float(bpfi), "ball": float(bsf)}


class BearingFaultPack:
    pack_id = "phm_bearing_de"
    window = 4096

    def __init__(self, *, sample_rate_hz: float = _SAMPLE_RATE_HZ, rpm: float = _DEFAULT_RPM):
        self.sample_rate_hz = sample_rate_hz
        self.rpm = rpm

    def latents(self, rng: np.random.Generator, n: int) -> list[LatentState]:
        out: list[LatentState] = []
        for i in range(n):
            fault = FAULT_CLASSES[int(rng.integers(0, len(FAULT_CLASSES)))]
            severity = float(rng.uniform(0.3, 1.0))
            snr_db = float(rng.uniform(0.0, 20.0))
            out.append(LatentState(
                item_id=f"phm-{i:04d}", pack_id=self.pack_id,
                seed=int(rng.integers(0, 2**31 - 1)),
                values={"fault": fault, "severity": severity, "snr_db": snr_db, "rpm": self.rpm},
            ))
        return out

    def render(self, latent: LatentState) -> Observation:
        fault = latent.get("fault")
        severity = float(latent.get("severity"))
        snr_db = float(latent.get("snr_db"))
        rpm = float(latent.get("rpm"))
        rng = np.random.default_rng(latent.seed)
        signal = self._synthesize(fault, severity, rpm, rng)
        signal = self._add_noise(signal, snr_db, rng)
        context = {"device": "drive_end_bearing", "rpm": round(rpm, 1), "load_hp": 0.0,
                   "channel": "DE_accel", "bearing": "6205-2RS"}
        return Observation(item_id=latent.item_id, signal=signal, cutoff=self.window,
                           context=context, sample_rate_hz=self.sample_rate_hz)

    def _synthesize(self, fault: str, severity: float, rpm: float, rng: np.random.Generator) -> np.ndarray:
        n = self.window
        t = np.arange(n) / self.sample_rate_hz
        resonance = 3200.0
        base = 0.05 * np.sin(2 * np.pi * (rpm / 60.0) * t)
        if fault == "healthy":
            return base
        f_defect = characteristic_frequencies(rpm)[fault]
        period = 1.0 / f_defect
        decay = 800.0
        impulse = np.zeros(n)
        first = rng.uniform(0.0, period)
        times = np.arange(first, n / self.sample_rate_hz, period)
        amp0 = 0.6 * severity
        for tk in times:
            idx = int(tk * self.sample_rate_hz)
            if idx >= n:
                break
            amp = amp0 * float(rng.uniform(0.85, 1.15))
            length = min(n - idx, int(0.01 * self.sample_rate_hz))
            tt = np.arange(length) / self.sample_rate_hz
            impulse[idx:idx + length] += amp * np.exp(-decay * tt) * np.sin(2 * np.pi * resonance * tt)
        return base + impulse

    def _add_noise(self, signal: np.ndarray, snr_db: float, rng: np.random.Generator) -> np.ndarray:
        sig_power = float(np.mean(signal**2))
        if sig_power <= 0:
            sig_power = 1e-12
        noise_power = sig_power / (10.0 ** (snr_db / 10.0))
        return signal + rng.normal(0.0, np.sqrt(noise_power), size=signal.shape)

    def derive_gold(self, latent: LatentState) -> Gold:
        fault = latent.get("fault")
        if fault not in FAULT_CLASSES:
            raise ValueError(f"unknown fault {fault!r}")
        return Gold(item_id=latent.item_id, label=fault,
                    provenance={"source_keys": ["fault"], "rule": "gold.label == latent.values['fault']",
                                "injected_severity": latent.get("severity"),
                                "injected_snr_db": latent.get("snr_db")},
                    hard_gate_keys=("missed_critical_fault",))

    def score_core(self, item: Item, decision: Any) -> CoreScore:
        if not isinstance(decision, dict) or "fault" not in decision:
            raise ValueError("decision must be a dict containing 'fault'")
        predicted = decision["fault"]
        truth = item.gold.label
        if truth != "healthy" and predicted == "healthy":
            return CoreScore(gate=0, d=0.0, gate_reasons=("missed_critical_fault",))
        return CoreScore(gate=1, d=1.0 if predicted == truth else 0.0)

    def hard_gate_rules(self) -> dict[str, str]:
        return {"missed_critical_fault": "Predicted 'healthy' on an item where a fault was injected. Zeroes the item; no other dimension can offset it."}


__all__ = ["FAULT_CLASSES", "BearingFaultPack", "characteristic_frequencies"]
