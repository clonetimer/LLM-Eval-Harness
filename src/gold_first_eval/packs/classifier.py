"""Signal-driven envelope-spectrum bearing classifier."""
from __future__ import annotations
from typing import Any
import numpy as np
from gold_first_eval.contract import Item
from gold_first_eval.packs.bearing_de import characteristic_frequencies

class EnvelopeClassifier:
    name = "measured_envelope"
    def __init__(self, *, resonance_hz: float = 3200.0, bandwidth_hz: float = 1200.0):
        self.resonance_hz = resonance_hz
        self.bandwidth_hz = bandwidth_hz
    def decide(self, item: Item) -> dict[str, Any]:
        obs = item.observation
        fs = obs.sample_rate_hz or 12_000.0
        rpm = float(obs.context.get("rpm", 1797.0))
        freq = characteristic_frequencies(rpm)
        env = self._envelope(obs.signal, fs)
        spec = np.abs(np.fft.rfft(env - env.mean()))
        freqs = np.fft.rfftfreq(env.size, d=1.0 / fs)
        scores = {cls: self._match_score(spec, freqs, f0) for cls, f0 in freq.items()}
        best = max(scores, key=scores.get)
        if scores[best] < 0.06:
            best = "healthy"
        return {"fault": best, "confidence": float(scores.get(best, 0.0)), "scores": scores}
    def _envelope(self, signal: np.ndarray, fs: float) -> np.ndarray:
        n = signal.size
        spec = np.fft.fft(signal)
        freqs = np.fft.fftfreq(n, d=1.0 / fs)
        lo, hi = self.resonance_hz - self.bandwidth_hz / 2.0, self.resonance_hz + self.bandwidth_hz / 2.0
        mask = (np.abs(freqs) >= lo) & (np.abs(freqs) <= hi)
        filtered = np.fft.ifft(spec * mask)
        analytic_spec = np.fft.fft(filtered)
        h = np.zeros(n)
        if n % 2 == 0:
            h[0] = h[n // 2] = 1.0
            h[1:n // 2] = 2.0
        else:
            h[0] = 1.0
            h[1:(n + 1) // 2] = 2.0
        return np.abs(np.fft.ifft(analytic_spec * h))
    def _match_score(self, spec: np.ndarray, freqs: np.ndarray, f0: float) -> float:
        total = spec.sum()
        if total <= 0:
            return 0.0
        best = 0.0
        for harmonic in (1, 2):
            target = f0 * harmonic
            if target >= freqs[-1]:
                continue
            width = max(target * 0.03, 2.0 * (freqs[1] - freqs[0]))
            idx = np.where((freqs >= target - width) & (freqs <= target + width))[0]
            if idx.size:
                best = max(best, float(spec[idx].max()) / total)
        return best

__all__ = ["EnvelopeClassifier"]
