"""Leakage-resistant calibration as-of joins and descriptive temporal features."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from statistics import mean
from typing import Iterable

from qshield.contracts.models import CalibrationSnapshot, MissingStatus, WorkloadRecord


@dataclass(frozen=True)
class PropertyHistoryFeatures:
    backend_name: str
    resource_id: str
    property_name: str
    latest_value: float | None
    age_seconds: float | None
    rolling_mean: float | None
    rolling_variance: float | None
    absolute_change: float | None
    relative_change: float | None
    trend_per_hour: float | None
    observed_count: int
    missing_count: int


@dataclass(frozen=True)
class CalibrationEvidenceBundle:
    backend_name: str
    prediction_time: datetime
    selected_records: tuple[CalibrationSnapshot, ...]
    features: tuple[PropertyHistoryFeatures, ...]
    excluded_future_count: int
    excluded_wrong_backend_count: int


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("prediction and evidence timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def _available_by(record: CalibrationSnapshot, prediction_time: datetime) -> bool:
    # retrieved_at is the conservative knowledge/availability time; property_timestamp
    # additionally prevents a provider-labelled future property entering the feature set.
    if _utc(record.retrieved_at) > prediction_time:
        return False
    return record.property_timestamp is None or _utc(record.property_timestamp) <= prediction_time


def _features(records: list[CalibrationSnapshot], prediction_time: datetime) -> PropertyHistoryFeatures:
    ordered = sorted(records, key=lambda r: (
        _utc(r.property_timestamp or r.snapshot_timestamp), _utc(r.retrieved_at), r.snapshot_id
    ))
    observed = [r for r in ordered if r.missing_status == MissingStatus.OBSERVED and r.value is not None]
    missing_count = len(ordered) - len(observed)
    if not observed:
        last = ordered[-1]
        return PropertyHistoryFeatures(last.backend_name, last.resource_id, last.property_name,
            None, None, None, None, None, None, None, 0, missing_count)
    values = [float(r.value) for r in observed]
    latest = observed[-1]
    latest_time = _utc(latest.property_timestamp or latest.snapshot_timestamp)
    age = max(0.0, (prediction_time - latest_time).total_seconds())
    avg = mean(values)
    variance = mean((x - avg) ** 2 for x in values) if len(values) > 1 else 0.0
    absolute = values[-1] - values[-2] if len(values) > 1 else None
    relative = (absolute / abs(values[-2])) if absolute is not None and values[-2] != 0 else None
    # OLS slope against elapsed hours; zero/one point histories do not imply a trend.
    slope = None
    if len(values) > 1:
        xs = [(_utc(r.property_timestamp or r.snapshot_timestamp) -
               _utc(observed[0].property_timestamp or observed[0].snapshot_timestamp)).total_seconds() / 3600
              for r in observed]
        xbar, ybar = mean(xs), mean(values)
        denom = sum((x - xbar) ** 2 for x in xs)
        slope = sum((x - xbar) * (y - ybar) for x, y in zip(xs, values)) / denom if denom else None
    return PropertyHistoryFeatures(latest.backend_name, latest.resource_id, latest.property_name,
        values[-1], age, avg, variance, absolute, relative, slope, len(observed), missing_count)


def calibration_asof_join(
    backend_name: str, workload: WorkloadRecord, records: Iterable[CalibrationSnapshot],
    prediction_time: datetime, *, rolling_window: int = 5,
) -> CalibrationEvidenceBundle:
    """Join only records known by prediction_time for resources touched by workload.

    Backend-scoped properties use resource_id='backend'. Qubit/gate properties should use
    stable resource IDs (e.g. 'qubit:12', 'gate:cx:12-13'); this function does not infer them.
    """
    t = _utc(prediction_time)
    if workload.backend_name != backend_name:
        raise ValueError("workload backend does not match requested calibration backend")
    resource_ids = {"backend"}
    resource_ids.update(f"qubit:{q}" for q in workload.physical_qubits)
    resource_ids.update(f"edge:{min(e.qubit_a,e.qubit_b)}-{max(e.qubit_a,e.qubit_b)}" for e in workload.edges)
    selected: list[CalibrationSnapshot] = []
    future_count = wrong_backend = 0
    for record in records:
        if record.backend_name != backend_name:
            wrong_backend += 1
            continue
        if not _available_by(record, t):
            future_count += 1
            continue
        if record.resource_id in resource_ids:
            selected.append(record)
    grouped: dict[tuple[str, str], list[CalibrationSnapshot]] = defaultdict(list)
    for record in selected:
        grouped[(record.resource_id, record.property_name)].append(record)
    features = tuple(_features(sorted(group, key=lambda r: _utc(r.retrieved_at))[-rolling_window:], t)
                     for _, group in sorted(grouped.items()))
    return CalibrationEvidenceBundle(backend_name, t,
        tuple(sorted(selected, key=lambda r: (_utc(r.retrieved_at), r.resource_id, r.property_name))),
        features, future_count, wrong_backend)
