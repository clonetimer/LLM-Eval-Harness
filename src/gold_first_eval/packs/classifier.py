"""Measured baseline: envelope-spectrum classifier.

This is deliberately a simple, inspectable signal-processing baseline, not a
learned model. It uses bearing characteristic frequencies and a resonance-band
envelope spectrum.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from gold_first_eval.contract import Item
from gold_first_eval.packs.bearing_de import characteristic_frequencies


class EnvelopeClassifier:
    name = "measured_envelope"

    def __init__(
        self,
        *,
        resonance_band_hz: tuple[float, float] = (2500.0, 4500.0),
        harmonics: int = 3,
    ):
        self.resonance_band_hz = resonance_band_hz
        self.harmonics = harmonics

    def decide(self, item: Item) -> dict[str, Any]:
        signal = np.asarray(item.observation.signal, dtype=float)
        fs = float(item.observation.sample_rate_hz or 12000.0)
        rpm = float(item.observation.context.get("rpm", 1797.0))
        freqs = characteristic_frequencies(rpm)
        envelope = self._envelope(signal, fs)
        spectrum = np.abs(np.fft.rfft(envelope - envelope.mean()))
        bins = np.fft.rfftfreq(envelope.size, d=1.0 / fs)
        band = (bins >= self.resonance_band_hz[0]) & (bins <= self.resonance_band_hz[1])
        if not np.any(band):
            return {"fault": "healthy", "confidence": 0.0, "scores": {}}
        band_energy = float(np.sum(spectrum[band])) + 1e-12
        scores: dict[str, float] = {}
        for label, fundamental in freqs.items():
            energy = 0.0
            for harmonic in range(1, self.harmonics + 1):
                target = fundamental * harmonic
                width = max(2.0, target * 0.015)
                mask = band & (np.abs(bins - target) <= width)
                if np.any(mask):
                    energy += float(np.max(spectrum[mask]))
            scores[label] = energy / band_energy
        label = max(scores, key=scores.get) if scores else "healthy"
        confidence = float(scores.get(label, 0.0))
        if confidence < 0.025:
            label = "healthy"
        return {"fault": label, "confidence": confidence, "scores": scores}

    def _envelope(self, signal: np.ndarray, fs: float) -> np.ndarray:
        n = signal.size
        spectrum = np.fft.fft(signal)
        frequencies = np.fft.fftfreq(n, d=1.0 / fs)
        lo, hi = self.resonance_band_hz
        mask = (np.abs(frequencies) >= lo) & (np.abs(frequencies) <= hi)
        bandpassed = np.fft.ifft(spectrum * mask)
        analytic = self._analytic_signal(bandpassed)
        return np.abs(analytic)

    @staticmethod
    def _analytic_signal(signal: np.ndarray) -> np.ndarray:
        n = signal.size
        spectrum = np.fft.fft(signal)
        h = np.zeros(n)
        if n % 2 == 0:
            h[0] = h[n // 2] = 1
            h[1 : n // 2] = 2
        else:
            h[0] = 1
            h[1 : (n + 1) // 2] = 2
        return np.fft.ifft(spectrum * h)


__all__ = ["EnvelopeClassifier"]
