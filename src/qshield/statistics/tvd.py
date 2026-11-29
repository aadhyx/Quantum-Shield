"""Finite-shot full-distribution TVD estimation and conservative confidence bounds.

The Weissman radius implemented here is the blueprint's distribution-free baseline.
Its guarantee assumes independent categorical shots from one stationary distribution
and a known, fixed outcome alphabet. It is not valid for unchecked temporal pooling.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Mapping, Sequence

import numpy as np

from qshield.contracts.models import ReferenceLabel


@dataclass(frozen=True, slots=True)
class DiscrepancyInterval:
    estimate: float
    lower: float
    upper: float
    radius: float
    confidence_level: float
    shots: int
    outcome_categories: int
    method: str = "weissman_conservative_radius"

    def to_dict(self) -> dict[str, float | int | str]:
        return asdict(self)


def _probability_vector(values: Sequence[float], *, name: str) -> np.ndarray:
    vector = np.asarray(values, dtype=np.float64)
    if vector.ndim != 1 or vector.size < 2:
        raise ValueError(f"{name} must be a one-dimensional vector with K >= 2")
    if not np.all(np.isfinite(vector)) or np.any(vector < 0.0):
        raise ValueError(f"{name} must contain finite, non-negative values")
    total = float(vector.sum())
    if not math.isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-10):
        raise ValueError(f"{name} must sum to one (got {total:.12g})")
    return vector


def _counts_vector(counts: Sequence[int] | Mapping[str, int], k: int) -> np.ndarray:
    if isinstance(counts, Mapping):
        # Mapping insertion order defines the explicit known-alphabet order.
        keys = list(counts)
        if len(keys) != k:
            raise ValueError("counts mapping must include every category in the known alphabet")
        raw = [counts[key] for key in keys]
    else:
        raw = list(counts)
    array = np.asarray(raw)
    if array.ndim != 1 or array.size != k:
        raise ValueError("counts must have exactly K entries")
    if not np.issubdtype(array.dtype, np.integer):
        if not np.all(np.isfinite(array)) or not np.all(array == np.floor(array)):
            raise ValueError("counts must be integers")
    array = array.astype(np.int64)
    if np.any(array < 0) or int(array.sum()) <= 0:
        raise ValueError("counts must be non-negative with a positive total")
    return array


def empirical_tvd(ideal: Sequence[float], counts: Sequence[int] | Mapping[str, int]) -> float:
    """Return TVD(ideal, empirical counts), with TVD = one half the L1 distance."""
    p = _probability_vector(ideal, name="ideal")
    observed = _counts_vector(counts, p.size)
    empirical = observed / observed.sum()
    return float(0.5 * np.abs(p - empirical).sum())


def weissman_radius(k: int, shots: int, alpha: float = 0.05) -> float:
    """Conservative TVD radius from the Weissman L1 inequality.

    r_N = sqrt((ln(2^K - 2) + ln(1/alpha)) / (2N)).
    The log term is evaluated stably for large K.
    """
    if isinstance(k, bool) or not isinstance(k, (int, np.integer)) or k < 2:
        raise ValueError("K must be an integer >= 2")
    if isinstance(shots, bool) or not isinstance(shots, (int, np.integer)) or shots <= 0:
        raise ValueError("shots must be a positive integer")
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be strictly between zero and one")
    log_term = k * math.log(2.0) + math.log1p(-2.0 ** (1 - k))
    return math.sqrt((log_term + math.log(1.0 / alpha)) / (2.0 * shots))


def estimate_tvd_interval(
    ideal: Sequence[float],
    counts: Sequence[int] | Mapping[str, int],
    alpha: float = 0.05,
) -> DiscrepancyInterval:
    """Estimate D*=TVD(P_ideal,P_device) and form its conservative interval."""
    p = _probability_vector(ideal, name="ideal")
    observed = _counts_vector(counts, p.size)
    n = int(observed.sum())
    estimate = empirical_tvd(p, observed)
    radius = weissman_radius(p.size, n, alpha)
    return DiscrepancyInterval(
        estimate=estimate,
        lower=max(0.0, estimate - radius),
        upper=min(1.0, estimate + radius),
        radius=radius,
        confidence_level=1.0 - alpha,
        shots=n,
        outcome_categories=int(p.size),
    )


def label_episode(interval: DiscrepancyInterval, epsilon: float) -> ReferenceLabel:
    """Apply the preregistered three-way rule; never coerce uncertainty."""
    if not 0.0 <= epsilon <= 1.0:
        raise ValueError("epsilon must be in [0, 1]")
    if interval.lower > epsilon:
        return ReferenceLabel.DEGRADED
    if interval.upper <= epsilon:
        return ReferenceLabel.WITHIN_TOLERANCE
    return ReferenceLabel.INDETERMINATE


def sufficient_shots_for_radius(
    k: int, epsilon: float, alpha: float = 0.05, *, radius_fraction: float = 0.5
) -> int:
    """Smallest integer N such that Weissman radius <= radius_fraction*epsilon.

    This is a conservative sufficient budget, not a minimum sample complexity claim.
    """
    if isinstance(k, bool) or not isinstance(k, (int, np.integer)) or k < 2:
        raise ValueError("K must be an integer >= 2")
    if not 0.0 < epsilon <= 1.0:
        raise ValueError("epsilon must be in (0, 1]")
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be strictly between zero and one")
    if not 0.0 < radius_fraction:
        raise ValueError("radius_fraction must be positive")
    log_term = k * math.log(2.0) + math.log1p(-2.0 ** (1 - k)) + math.log(1.0 / alpha)
    return math.ceil(log_term / (2.0 * (radius_fraction * epsilon) ** 2))
