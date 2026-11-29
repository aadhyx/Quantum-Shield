"""Finite-shot statistical evidence, reference labels and temporal monitoring."""

from qshield.statistics.labels import append_jsonl, make_reference_label
from qshield.statistics.stationarity import (
    MeasurementBlock,
    StationarityPlan,
    StationarityResult,
    check_stationarity,
    persist_measurement_blocks,
    run_temporal_pooling_counterexample,
)
from qshield.statistics.tvd import (
    DiscrepancyInterval,
    empirical_tvd,
    estimate_tvd_interval,
    label_episode,
    sufficient_shots_for_radius,
    weissman_radius,
)

__all__ = [
    "DiscrepancyInterval",
    "MeasurementBlock",
    "StationarityPlan",
    "StationarityResult",
    "append_jsonl",
    "check_stationarity",
    "empirical_tvd",
    "estimate_tvd_interval",
    "label_episode",
    "make_reference_label",
    "persist_measurement_blocks",
    "run_temporal_pooling_counterexample",
    "sufficient_shots_for_radius",
    "weissman_radius",
]
