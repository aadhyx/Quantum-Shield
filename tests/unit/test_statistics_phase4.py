from __future__ import annotations

import json

import numpy as np
import pytest

from qshield.contracts.models import ReferenceLabel
from qshield.statistics import (
    append_jsonl,
    empirical_tvd,
    estimate_tvd_interval,
    label_episode,
    make_reference_label,
    sufficient_shots_for_radius,
    weissman_radius,
)
from qshield.statistics.study import run_coverage_study, shot_feasibility_table, wilson_interval


def test_empirical_tvd_definition_and_identical_distribution():
    assert empirical_tvd([0.5, 0.5], [50, 50]) == pytest.approx(0.0)
    assert empirical_tvd([0.5, 0.5], [60, 40]) == pytest.approx(0.1)


def test_weissman_radius_matches_blueprint_formula():
    expected = ((np.log(2**4 - 2) + np.log(1 / 0.05)) / (2 * 16384)) ** 0.5
    assert weissman_radius(4, 16384, 0.05) == pytest.approx(expected)


def test_interval_is_bounded_and_contains_estimate():
    interval = estimate_tvd_interval([0.5, 0.5], [60, 40])
    assert 0 <= interval.lower <= interval.estimate <= interval.upper <= 1
    assert interval.shots == 100


def test_three_way_label_boundaries_are_strict_as_specified():
    degraded = estimate_tvd_interval([0.5, 0.5], [1000, 0])
    assert label_episode(degraded, 0.05) is ReferenceLabel.DEGRADED
    within = estimate_tvd_interval([0.5, 0.5], [500, 500])
    assert label_episode(within, 0.05) is ReferenceLabel.WITHIN_TOLERANCE
    uncertain = estimate_tvd_interval([0.5, 0.5], [55, 45])
    assert label_episode(uncertain, 0.05) is ReferenceLabel.INDETERMINATE


def test_shot_budget_is_sufficient_for_requested_radius():
    n = sufficient_shots_for_radius(16, 0.05, 0.05)
    assert weissman_radius(16, n, 0.05) <= 0.025
    assert weissman_radius(16, n - 1, 0.05) > 0.025


@pytest.mark.parametrize("ideal,counts", [
    ([0.5, 0.5], [0, 0]),
    ([0.5, 0.5], [1.5, 2.5]),
    ([0.2, 0.3, 0.5], [1, 2]),
])
def test_invalid_counts_rejected(ideal, counts):
    with pytest.raises(ValueError):
        empirical_tvd(ideal, counts)


def test_invalid_k_and_shot_budget_rejected():
    with pytest.raises(ValueError):
        weissman_radius(1, 100)
    with pytest.raises(ValueError):
        weissman_radius(2, 2.5)


def test_invalid_probability_mass_rejected():
    with pytest.raises(ValueError):
        empirical_tvd([0.2, 0.2], [1, 1])


def test_reference_label_jsonl_has_assumptions_and_source(tmp_path):
    record = make_reference_label(
        episode_id="episode-001", ideal_probabilities=[0.5, 0.5],
        counts=[50000, 50000], epsilon=0.05, source_ref="fixture://ideal-run-1",
    )
    target = tmp_path / "labels" / "reference.jsonl"
    append_jsonl(target, record)
    saved = json.loads(target.read_text().strip())
    assert saved["source_ref"] == "fixture://ideal-run-1"
    assert saved["metric"] == "full_distribution_TVD"
    assert "one stationary execution distribution" in saved["assumptions"]


def test_coverage_study_is_reproducible_and_reports_all_three_labels():
    kwargs = dict(repetitions=40, shot_budgets=(256,), alphabet_sizes=(2,), seed=7)
    first = run_coverage_study(**kwargs)
    second = run_coverage_study(**kwargs)
    assert first == second
    assert {row["profile"] for row in first} == {"dense_uniform", "sparse_support", "nonuniform"}
    assert all(0 <= row["coverage"] <= 1 for row in first)
    assert all(row["true_tvd"] == pytest.approx(0.15) for row in first if row["scenario"] == "degraded")
    assert all(0 <= row["indeterminate_rate"] <= 1 for row in first)


def test_shot_feasibility_matches_blueprint_k16_value():
    rows = shot_feasibility_table((16,), epsilon=0.05, alpha=0.05)
    assert rows[0]["sufficient_shots_for_radius_le_epsilon_over_2"] == 11269


def test_wilson_interval_contains_observed_rate():
    low, high = wilson_interval(9, 10)
    assert low <= 0.9 <= high
