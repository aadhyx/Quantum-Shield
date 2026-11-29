"""Research-only workload replay helper; the supplied shot budget is not auto-increased."""
from __future__ import annotations
from typing import Any, Protocol

from qshield.simulation.noise import NoiseProfile
from qshield.statistics.tvd import estimate_tvd_interval, empirical_tvd, label_episode


class ReplayRunner(Protocol):
    def run(self, circuit: Any, *, profile: NoiseProfile, shots: int, seed_simulator: int) -> dict[str, Any]: ...


def run_workload_replay(*, runner: ReplayRunner, circuit: Any, noise_profile: NoiseProfile,
                        ideal_distribution: dict[str, float], shots: int, seed: int,
                        epsilon: float, alpha: float = 0.05) -> dict:
    if shots < 1:
        raise ValueError("shots must be positive")
    output = runner.run(circuit, profile=noise_profile, shots=shots, seed_simulator=seed)
    counts = output.get("counts")
    if not isinstance(counts, dict) or sum(int(v) for v in counts.values()) != shots:
        raise ValueError("runner must return a counts mapping summing exactly to shots")
    outcomes = sorted(set(ideal_distribution) | set(counts))
    ideal = [float(ideal_distribution.get(k, 0.0)) for k in outcomes]
    interval = estimate_tvd_interval(ideal, [int(counts.get(k, 0)) for k in outcomes], alpha=alpha)
    return {"evidence_class": "synthetic_simulator" if getattr(noise_profile, "mechanism", None) else "runner_defined",
            "shots": shots, "seed": seed, "counts": counts,
            "empirical_tvd": empirical_tvd(ideal, [int(counts.get(k, 0)) for k in outcomes]),
            "interval": {"lower": interval.lower, "upper": interval.upper,
                         "confidence_level": 1-alpha, "method": interval.method},
            "label": label_episode(interval, epsilon).value,
            "note": "Replay result applies only to this compiled workload, shot budget, noise/run context and ideal reference."}
