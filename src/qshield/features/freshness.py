"""Prediction-time freshness with strict execution-lifecycle information gating."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

from qshield.contracts.models import CalibrationSnapshot, ExecutionTiming, WorkloadRecord
from qshield.features.schema import FeatureValue, observed_feature, unavailable_feature


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("freshness timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def extract_freshness_features(
    workload: WorkloadRecord,
    calibration_records: Iterable[CalibrationSnapshot],
    prediction_time: datetime,
    *,
    execution_timing: ExecutionTiming | None = None,
    execution_timing_available_at: datetime | None = None,
) -> tuple[FeatureValue, ...]:
    """Create advance-prediction inputs and optional as-of lifecycle values.

    `delta_prediction = prediction_time - snapshot_timestamp` is always prediction-time.
    `delta_execution = execution_started_at - snapshot_timestamp` is included only when
    the execution-start event and its record were both available by prediction_time.
    """
    t = _utc(prediction_time)
    selected = [
        row for row in calibration_records
        if row.backend_name == workload.backend_name
        and row.resource_id in (
            {"backend"}
            | {f"qubit:{q}" for q in workload.physical_qubits}
            | {f"edge:{min(edge.qubit_a, edge.qubit_b)}-{max(edge.qubit_a, edge.qubit_b)}" for edge in workload.edges}
        )
        and _utc(row.retrieved_at) <= t
        and (row.property_timestamp is None or _utc(row.property_timestamp) <= t)
    ]
    atoms: list[FeatureValue] = []
    refs = tuple(sorted({row.snapshot_id for row in selected}))
    selected_by_resource: dict[str, list[CalibrationSnapshot]] = {}
    for row in selected:
        selected_by_resource.setdefault(row.resource_id, []).append(row)
    latest_snapshot_by_resource = {
        resource_id: max(rows, key=lambda row: (_utc(row.snapshot_timestamp), _utc(row.retrieved_at)))
        for resource_id, rows in selected_by_resource.items()
    }
    if selected:
        newest = max(selected, key=lambda row: (_utc(row.snapshot_timestamp), _utc(row.retrieved_at)))
        delta_prediction = (t - _utc(newest.snapshot_timestamp)).total_seconds()
        atoms.append(observed_feature(
            "freshness.delta_prediction_seconds", "freshness", delta_prediction, "float",
            unit="seconds", source_refs=refs, event_timestamp=_utc(newest.snapshot_timestamp),
            information_available_at=max(_utc(row.retrieved_at) for row in selected),
        ))
        newest_retrieval = max(selected, key=lambda row: _utc(row.retrieved_at))
        atoms.append(observed_feature(
            "freshness.retrieval_age_at_prediction_seconds", "freshness",
            (t - _utc(newest_retrieval.retrieved_at)).total_seconds(), "float", unit="seconds",
            source_refs=refs, event_timestamp=_utc(newest_retrieval.snapshot_timestamp),
            information_available_at=_utc(newest_retrieval.retrieved_at),
        ))
        for resource_id, row in sorted(latest_snapshot_by_resource.items()):
            atoms.append(observed_feature(
                f"freshness.{resource_id}.delta_prediction_seconds", "freshness",
                (t - _utc(row.snapshot_timestamp)).total_seconds(), "float", unit="seconds",
                source_refs=(row.snapshot_id,), event_timestamp=_utc(row.snapshot_timestamp),
                information_available_at=_utc(row.retrieved_at),
            ))
    else:
        atoms.append(unavailable_feature(
            "freshness.delta_prediction_seconds", "freshness", "float",
            "no relevant calibration snapshot available at prediction_time", unit="seconds",
        ))
        atoms.append(unavailable_feature(
            "freshness.retrieval_age_at_prediction_seconds", "freshness", "float",
            "no relevant calibration retrieval available at prediction_time", unit="seconds",
        ))

    if execution_timing is None:
        atoms.append(unavailable_feature(
            "freshness.delta_execution_seconds", "freshness", "float",
            "execution timing was not supplied", unit="seconds",
        ))
        for resource_id in sorted(latest_snapshot_by_resource):
            atoms.append(unavailable_feature(
                f"freshness.{resource_id}.delta_execution_seconds", "freshness", "float",
                "execution timing was not supplied", unit="seconds",
                source_refs=(latest_snapshot_by_resource[resource_id].snapshot_id,),
            ))
        for name in ("submission_age_seconds", "queue_latency_seconds", "execution_duration_seconds"):
            atoms.append(unavailable_feature(
                f"freshness.{name}", "freshness", "float", "execution timing was not supplied", unit="seconds",
            ))
        for name in ("submitted_at_utc", "execution_started_at_utc", "completed_at_utc"):
            atoms.append(unavailable_feature(
                f"freshness.{name}", "freshness", "datetime", "execution timing was not supplied",
                status="NOT_AVAILABLE_AT_PREDICTION",
            ))
        return tuple(atoms)

    if execution_timing.backend_name != workload.backend_name:
        raise ValueError("execution timing backend does not match workload backend")
    if execution_timing_available_at is None:
        available_at = None
    else:
        available_at = _utc(execution_timing_available_at)

    record_available = available_at is not None and available_at <= t
    if not record_available:
        reason = (
            "execution lifecycle record availability timestamp was not supplied"
            if available_at is None
            else "execution lifecycle record was not available at prediction_time"
        )
        for resource_id, row in sorted(latest_snapshot_by_resource.items()):
            atoms.append(unavailable_feature(
                f"freshness.{resource_id}.delta_execution_seconds", "freshness", "float", reason,
                status="NOT_AVAILABLE_AT_PREDICTION", unit="seconds", source_refs=(row.snapshot_id,),
            ))
        for name in (
            "delta_execution_seconds", "submission_age_seconds", "queue_latency_seconds",
            "execution_duration_seconds",
        ):
            atoms.append(unavailable_feature(
                f"freshness.{name}", "freshness", "float", reason,
                status="NOT_AVAILABLE_AT_PREDICTION",
            ))
        for name in ("submitted_at_utc", "execution_started_at_utc", "completed_at_utc"):
            atoms.append(unavailable_feature(
                f"freshness.{name}", "freshness", "datetime", reason,
                status="NOT_AVAILABLE_AT_PREDICTION",
            ))
        return tuple(atoms)

    lifecycle_refs = (f"execution_job:{execution_timing.job_id}",)
    snapshot_time = max((_utc(row.snapshot_timestamp) for row in selected), default=None)
    start = execution_timing.execution_started_at
    submitted = execution_timing.submitted_at
    completed = execution_timing.completed_at

    if start is not None and _utc(start) <= t and snapshot_time is not None:
        atoms.append(observed_feature(
            "freshness.delta_execution_seconds", "freshness",
            (_utc(start) - snapshot_time).total_seconds(), "float", unit="seconds",
            source_refs=(*refs, *lifecycle_refs), event_timestamp=_utc(start),
            information_available_at=available_at,
        ))
    else:
        atoms.append(unavailable_feature(
            "freshness.delta_execution_seconds", "freshness", "float",
            "execution start or relevant calibration snapshot was not yet available",
            status="NOT_AVAILABLE_AT_PREDICTION", unit="seconds", source_refs=lifecycle_refs,
            information_available_at=available_at,
        ))

    for resource_id, row in sorted(latest_snapshot_by_resource.items()):
        if start is not None and _utc(start) <= t:
            atoms.append(observed_feature(
                f"freshness.{resource_id}.delta_execution_seconds", "freshness",
                (_utc(start) - _utc(row.snapshot_timestamp)).total_seconds(), "float", unit="seconds",
                source_refs=(row.snapshot_id, *lifecycle_refs), event_timestamp=_utc(start),
                information_available_at=available_at,
            ))
        else:
            atoms.append(unavailable_feature(
                f"freshness.{resource_id}.delta_execution_seconds", "freshness", "float",
                "execution start was not known by prediction_time", status="NOT_AVAILABLE_AT_PREDICTION",
                unit="seconds", source_refs=(row.snapshot_id, *lifecycle_refs),
                information_available_at=available_at,
            ))

    if submitted is not None and _utc(submitted) <= t:
        atoms.append(observed_feature(
            "freshness.submission_age_seconds", "freshness", (t - _utc(submitted)).total_seconds(),
            "float", unit="seconds", source_refs=lifecycle_refs, event_timestamp=_utc(submitted),
            information_available_at=available_at,
        ))
    else:
        atoms.append(unavailable_feature(
            "freshness.submission_age_seconds", "freshness", "float",
            "submission timestamp was not known by prediction_time",
            status="NOT_AVAILABLE_AT_PREDICTION", unit="seconds", source_refs=lifecycle_refs,
            information_available_at=available_at,
        ))

    if submitted is not None and start is not None and _utc(start) <= t and _utc(submitted) <= t:
        atoms.append(observed_feature(
            "freshness.queue_latency_seconds", "freshness",
            (_utc(start) - _utc(submitted)).total_seconds(), "float", unit="seconds",
            source_refs=lifecycle_refs, event_timestamp=_utc(start), information_available_at=available_at,
        ))
    else:
        atoms.append(unavailable_feature(
            "freshness.queue_latency_seconds", "freshness", "float",
            "submission and execution-start events were not both known by prediction_time",
            status="NOT_AVAILABLE_AT_PREDICTION", unit="seconds", source_refs=lifecycle_refs,
            information_available_at=available_at,
        ))

    if start is not None and completed is not None and _utc(completed) <= t and _utc(start) <= t:
        atoms.append(observed_feature(
            "freshness.execution_duration_seconds", "freshness",
            (_utc(completed) - _utc(start)).total_seconds(), "float", unit="seconds",
            source_refs=lifecycle_refs, event_timestamp=_utc(completed), information_available_at=available_at,
        ))
    else:
        atoms.append(unavailable_feature(
            "freshness.execution_duration_seconds", "freshness", "float",
            "execution start/completion was not fully known by prediction_time",
            status="NOT_AVAILABLE_AT_PREDICTION", unit="seconds", source_refs=lifecycle_refs,
            information_available_at=available_at,
        ))

    for feature_name, event_time in (
        ("submitted_at_utc", submitted),
        ("execution_started_at_utc", start),
        ("completed_at_utc", completed),
    ):
        if event_time is not None and _utc(event_time) <= t:
            atoms.append(observed_feature(
                f"freshness.{feature_name}", "freshness", _utc(event_time).isoformat(),
                "datetime", source_refs=lifecycle_refs, event_timestamp=_utc(event_time),
                information_available_at=available_at,
            ))
        else:
            atoms.append(unavailable_feature(
                f"freshness.{feature_name}", "freshness", "datetime",
                "lifecycle event was not known by prediction_time",
                status="NOT_AVAILABLE_AT_PREDICTION", source_refs=lifecycle_refs,
                information_available_at=available_at,
            ))

    return tuple(atoms)
