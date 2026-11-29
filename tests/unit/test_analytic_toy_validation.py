"""Tests for the explicitly synthetic analytic feasibility-study equations."""
from __future__ import annotations

import math

import pytest

from qshield.contracts.models import ReferenceLabel
from qshield.simulation.analytic_toy import (
    binary_weissman_radius,
    label_binary_discrepancy,
    parity_error_probability,
)


def test_blueprint_parity_accumulation_counterexample():
    assert math.isclose(parity_error_probability(0.01, 50), 0.317915, abs_tol=1e-6)


def test_weissman_binary_radius_matches_blueprint_scaling():
    value = binary_weissman_radius(4096, 0.05)
    assert 0 < value < 0.05
    assert math.isclose(value, math.sqrt((math.log(2) + math.log(20)) / (2 * 4096)))


def test_finite_shot_interval_preserves_indeterminate_label():
    label, estimate, lower, upper, _ = label_binary_discrepancy(1, 20, 0.05, 0.05)
    assert label == ReferenceLabel.INDETERMINATE
    assert lower <= 0.05 < upper
    assert estimate == 0.05


def test_parity_model_rejects_invalid_parameter_domain():
    with pytest.raises(ValueError):
        parity_error_probability(0.6, 10)
    with pytest.raises(ValueError):
        parity_error_probability(0.01, 0)
