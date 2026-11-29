"""Analytic binary-parity toy model utilities; not a quantum-circuit simulator.

This module implements the parity-accumulation counterexample used in the Q-SHIELD
2.1 blueprint and finite-shot labels for a two-outcome Bernoulli observable.
"""
from __future__ import annotations

import math

from qshield.contracts.models import ReferenceLabel


def parity_error_probability(p: float, opportunities: int) -> float:
    """Return q_m=[1-(1-2p)^m]/2 for m independent binary error opportunities."""
    if not math.isfinite(p) or not 0.0 <= p <= 0.5:
        raise ValueError("p must be finite and lie in [0, 0.5]")
    if opportunities < 1:
        raise ValueError("opportunities must be >= 1")
    return (1.0 - (1.0 - 2.0 * p) ** opportunities) / 2.0


def binary_weissman_radius(shots: int, alpha: float = 0.05) -> float:
    """Conservative K=2 Weissman TVD radius under iid stationary binary shots."""
    if shots <= 0 or not 0.0 < alpha < 1.0:
        raise ValueError("shots must be positive and alpha must lie in (0, 1)")
    return math.sqrt((math.log(2.0) + math.log(1.0 / alpha)) / (2.0 * shots))


def label_binary_discrepancy(
    error_count: int, shots: int, epsilon: float, alpha: float = 0.05,
) -> tuple[ReferenceLabel, float, float, float, float]:
    """Label Bernoulli empirical TVD using a Weissman interval.

    Returns (label, estimate, lower, upper, radius). The INDETERMINATE state is
    retained whenever the interval straddles epsilon.
    """
    if shots <= 0 or not 0 <= error_count <= shots:
        raise ValueError("error_count must be in [0, shots] and shots must be positive")
    if not 0.0 <= epsilon <= 1.0:
        raise ValueError("epsilon must lie in [0, 1]")
    estimate = error_count / shots
    rad = binary_weissman_radius(shots, alpha)
    lower = max(0.0, estimate - rad)
    upper = min(1.0, estimate + rad)
    if lower > epsilon:
        label = ReferenceLabel.DEGRADED
    elif upper <= epsilon:
        label = ReferenceLabel.WITHIN_TOLERANCE
    else:
        label = ReferenceLabel.INDETERMINATE
    return label, estimate, lower, upper, rad
