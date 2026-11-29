"""Reproducible Monte Carlo coverage and false-alarm studies for TVD intervals."""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np

from qshield.statistics.tvd import estimate_tvd_interval, label_episode, sufficient_shots_for_radius


def wilson_interval(successes: int, trials: int, confidence_z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion (normal 95% by default)."""
    if trials <= 0 or not 0 <= successes <= trials:
        raise ValueError("require trials > 0 and 0 <= successes <= trials")
    p = successes / trials
    z2 = confidence_z * confidence_z
    denom = 1.0 + z2 / trials
    center = (p + z2 / (2.0 * trials)) / denom
    half = confidence_z * math.sqrt(p * (1.0 - p) / trials + z2 / (4.0 * trials**2)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def _profiles(k: int) -> dict[str, np.ndarray]:
    dense = np.full(k, 1.0 / k)
    sparse = np.zeros(k)
    sparse[: min(2, k)] = 1.0 / min(2, k)
    weights = 1.0 / np.arange(1, k + 1, dtype=np.float64)
    nonuniform = weights / weights.sum()
    return {"dense_uniform": dense, "sparse_support": sparse, "nonuniform": nonuniform}


def _shift_distribution(p: np.ndarray, target_tvd: float) -> np.ndarray:
    """Move exactly target_tvd mass from multiple donors into one receiver."""
    q = p.copy()
    receiver = int(np.argmin(q))
    remaining = float(target_tvd)
    donors = [i for i in np.argsort(q)[::-1] if int(i) != receiver]
    for donor in donors:
        moved = min(float(q[donor]), remaining)
        q[donor] -= moved
        q[receiver] += moved
        remaining -= moved
        if remaining <= 1e-14:
            break
    if remaining > 1e-12:
        raise ValueError("requested TVD exceeds the mass available outside the receiver")
    return q


def run_coverage_study(
    *,
    repetitions: int = 2000,
    shot_budgets: Iterable[int] = (1024, 4096, 16384),
    alphabet_sizes: Iterable[int] = (2, 4, 8, 16),
    epsilon: float = 0.05,
    alpha: float = 0.05,
    degraded_tvd: float = 0.15,
    seed: int = 20261129,
) -> list[dict[str, int | float | str]]:
    """Evaluate interval coverage and label yield for null and degraded scenarios.

    The Monte Carlo output is a simulation diagnostic, not hardware evidence or a
    replacement for the mathematical guarantee under its stated assumptions.
    """
    if repetitions <= 0:
        raise ValueError("repetitions must be positive")
    if not 0.0 <= epsilon < degraded_tvd <= 1.0:
        raise ValueError("require 0 <= epsilon < degraded_tvd <= 1")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    shot_budgets = tuple(shot_budgets)
    alphabet_sizes = tuple(alphabet_sizes)
    if not shot_budgets or any(isinstance(n, bool) or not isinstance(n, int) or n <= 0 for n in shot_budgets):
        raise ValueError("shot_budgets must contain positive integers")
    if not alphabet_sizes or any(isinstance(k, bool) or not isinstance(k, int) or k < 2 for k in alphabet_sizes):
        raise ValueError("alphabet_sizes must contain integers >= 2")
    rng = np.random.default_rng(seed)
    rows: list[dict[str, int | float | str]] = []
    for k in alphabet_sizes:
        for profile_name, ideal in _profiles(int(k)).items():
            achievable_shift = min(degraded_tvd, 1.0 - float(np.min(ideal)))
            if achievable_shift <= epsilon:
                raise ValueError(
                    f"cannot construct degraded profile above epsilon={epsilon} for K={k}; "
                    "the chosen ideal distribution has insufficient mass outside its receiver"
                )
            for scenario, true_distribution in (
                ("null", ideal),
                ("degraded", _shift_distribution(ideal, achievable_shift)),
            ):
                true_tvd = float(0.5 * np.abs(ideal - true_distribution).sum())
                for shots in shot_budgets:
                    covered = degraded = within = indeterminate = 0
                    widths: list[float] = []
                    for _ in range(repetitions):
                        counts = rng.multinomial(int(shots), true_distribution)
                        interval = estimate_tvd_interval(ideal, counts, alpha)
                        covered += int(interval.lower <= true_tvd <= interval.upper)
                        widths.append(interval.upper - interval.lower)
                        label = label_episode(interval, epsilon)
                        degraded += int(label.value == "DEGRADED")
                        within += int(label.value == "WITHIN_TOLERANCE")
                        indeterminate += int(label.value == "INDETERMINATE")
                    lo, hi = wilson_interval(covered, repetitions)
                    false_alarm_lo, false_alarm_hi = wilson_interval(degraded, repetitions)
                    rows.append({
                        "profile": profile_name,
                        "scenario": scenario,
                        "K": int(k),
                        "shots": int(shots),
                        "true_tvd": true_tvd,
                        "repetitions": repetitions,
                        "coverage": covered / repetitions,
                        "coverage_wilson95_low": lo,
                        "coverage_wilson95_high": hi,
                        "degraded_rate": degraded / repetitions,
                        "false_alarm_rate": degraded / repetitions if scenario == "null" else None,
                        "degraded_detection_rate": degraded / repetitions if scenario == "degraded" else None,
                        "degraded_rate_wilson95_low": false_alarm_lo,
                        "degraded_rate_wilson95_high": false_alarm_hi,
                        "within_rate": within / repetitions,
                        "indeterminate_rate": indeterminate / repetitions,
                        "mean_interval_width": float(np.mean(widths)),
                        "seed": seed,
                        "alpha": alpha,
                        "epsilon": epsilon,
                    })
    return rows


def shot_feasibility_table(
    alphabet_sizes: Iterable[int], *, epsilon: float = 0.05, alpha: float = 0.05,
    reference_shots: int = 100_000,
) -> list[dict[str, int | float]]:
    """Produce conservative sufficient shot budgets and radius at a reference budget."""
    from qshield.statistics.tvd import weissman_radius

    if isinstance(reference_shots, bool) or not isinstance(reference_shots, int) or reference_shots <= 0:
        raise ValueError("reference_shots must be a positive integer")
    return [
        {
            "K": int(k),
            "sufficient_shots_for_radius_le_epsilon_over_2": sufficient_shots_for_radius(
                int(k), epsilon, alpha, radius_fraction=0.5
            ),
            "radius_at_reference_shots": weissman_radius(int(k), reference_shots, alpha),
            "reference_shots": reference_shots,
            "epsilon": epsilon,
            "alpha": alpha,
        }
        for k in alphabet_sizes
    ]
