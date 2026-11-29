"""Resource-aware, prediction-time calibration feature integration."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Iterable

from qshield.calibration.temporal import calibration_asof_join
from qshield.contracts.models import CalibrationSnapshot, WorkloadRecord, MissingStatus
from qshield.features.schema import FeatureValue, observed_feature, unavailable_feature


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("calibration feature timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def extract_calibration_features(
    workload: WorkloadRecord,
    records: Iterable[CalibrationSnapshot],
    prediction_time: datetime,
    *,
    rolling_window: int = 5,
) -> tuple[FeatureValue, ...]:
    """Use Phase 3's backend/resource-scoped temporal as-of join, retaining lineage."""
    if rolling_window < 1:
        raise ValueError("rolling_window must be >= 1")
    prediction_time = _utc(prediction_time)
    materialized = tuple(records)
    bundle = calibration_asof_join(
        workload.backend_name, workload, materialized, prediction_time, rolling_window=rolling_window
    )
    atoms: list[FeatureValue] = []
    selected = bundle.selected_records
    all_refs = tuple(sorted({
        ref
        for record in selected
        for ref in (record.snapshot_id, record.provenance.source_record_id, record.provenance.raw_payload_ref)
        if ref
    }))

    atoms.append(observed_feature(
        "calibration.selected_record_count", "calibration", len(selected), "integer",
        unit="records", source_refs=all_refs, event_timestamp=(
            max((_utc(r.property_timestamp or r.snapshot_timestamp) for r in selected), default=None)
        ), information_available_at=(max((_utc(r.retrieved_at) for r in selected), default=prediction_time)),
    ))
    by_key: dict[tuple[str, str], list[CalibrationSnapshot]] = defaultdict(list)
    for record in selected:
        by_key[(record.resource_id, record.property_name)].append(record)

    for history in bundle.features:
        key = (history.resource_id, history.property_name)
        recent_by_availability = sorted(by_key[key], key=lambda row: _utc(row.retrieved_at))[-rolling_window:]
        rows = sorted(
            recent_by_availability,
            key=lambda row: (_utc(row.property_timestamp or row.snapshot_timestamp), _utc(row.retrieved_at), row.snapshot_id),
        )
        observed_rows = [row for row in rows if row.missing_status == MissingStatus.OBSERVED and row.value is not None]
        latest_observed = observed_rows[-1] if observed_rows else None
        latest_record = rows[-1]
        feature_prefix = f"calibration.{history.resource_id}.{history.property_name}"
        refs = tuple(sorted({
            ref for row in rows
            for ref in (row.snapshot_id, row.provenance.source_record_id, row.provenance.raw_payload_ref)
            if ref
        }))
        latest_event = _utc(latest_observed.property_timestamp or latest_observed.snapshot_timestamp) if latest_observed else None
        latest_available = _utc(latest_observed.retrieved_at) if latest_observed else None
        record_event = _utc(latest_record.property_timestamp or latest_record.snapshot_timestamp)
        record_available = _utc(latest_record.retrieved_at)
        units = {row.unit for row in observed_rows if row.unit is not None}
        mixed_units = len(units) > 1 or (bool(units) and any(row.unit is None for row in observed_rows))
        latest_unit = latest_observed.unit if latest_observed else latest_record.unit
        base_metadata = {
            "source_refs": refs,
            "event_timestamp": latest_event,
            # Every selected history row, including explicit missing records, can affect
            # counts/status; use the latest retrieval time in the included window.
            "information_available_at": record_available,
        }

        if latest_observed is not None:
            atoms.append(observed_feature(
                f"{feature_prefix}.latest_value", "calibration", float(latest_observed.value),
                "float", unit=latest_unit, **base_metadata,
            ))
            atoms.append(observed_feature(
                f"{feature_prefix}.age_seconds", "calibration", float(history.age_seconds),
                "float", unit="seconds", **base_metadata,
            ))
        else:
            reason = f"no observed property value in the as-of history; latest status={latest_record.missing_status.value}"
            atoms.append(unavailable_feature(
                f"{feature_prefix}.latest_value", "calibration", "float", reason,
                unit=latest_unit, source_refs=refs, event_timestamp=record_event,
                information_available_at=record_available,
            ))
            atoms.append(unavailable_feature(
                f"{feature_prefix}.age_seconds", "calibration", "float", reason,
                unit="seconds", source_refs=refs, event_timestamp=record_event,
                information_available_at=record_available,
            ))

        atoms.append(observed_feature(
            f"{feature_prefix}.observed_count", "calibration", history.observed_count,
            "integer", unit="observations", source_refs=refs, event_timestamp=record_event,
            information_available_at=record_available,
        ))
        atoms.append(observed_feature(
            f"{feature_prefix}.missing_count", "calibration", history.missing_count,
            "integer", unit="observations", source_refs=refs, event_timestamp=record_event,
            information_available_at=record_available,
        ))
        atoms.append(observed_feature(
            f"{feature_prefix}.latest_record_missing", "calibration",
            latest_record.missing_status != MissingStatus.OBSERVED, "boolean",
            source_refs=refs, event_timestamp=record_event, information_available_at=record_available,
        ))

        if history.rolling_mean is not None and not mixed_units:
            atoms.append(observed_feature(
                f"{feature_prefix}.rolling_mean", "calibration", history.rolling_mean,
                "float", unit=latest_unit, **base_metadata,
            ))
        else:
            atoms.append(unavailable_feature(
                f"{feature_prefix}.rolling_mean", "calibration", "float",
                "no observed values" if not observed_rows else "mixed units in calibration history",
                unit=latest_unit, source_refs=refs, event_timestamp=latest_event,
                information_available_at=latest_available,
            ))

        # A singleton does not estimate dispersion. Phase 3's internal zero sentinel is
        # conservatively represented as missing here rather than as a measured zero variance.
        if history.observed_count >= 2 and not mixed_units and history.rolling_variance is not None:
            variance_unit = f"{latest_unit}^2" if latest_unit else None
            atoms.append(observed_feature(
                f"{feature_prefix}.rolling_variance", "calibration", history.rolling_variance,
                "float", unit=variance_unit, **base_metadata,
            ))
        else:
            reason = "at least two observed values with consistent units are required for variance"
            atoms.append(unavailable_feature(
                f"{feature_prefix}.rolling_variance", "calibration", "float", reason,
                source_refs=refs, event_timestamp=latest_event, information_available_at=latest_available,
            ))

        for suffix, value, unit in (
            ("absolute_change", history.absolute_change, latest_unit),
            ("relative_change", history.relative_change, "ratio"),
            ("trend_per_hour", history.trend_per_hour, f"{latest_unit}/hour" if latest_unit else None),
        ):
            if value is not None and not mixed_units:
                atoms.append(observed_feature(
                    f"{feature_prefix}.{suffix}", "calibration", value, "float", unit=unit,
                    **base_metadata,
                ))
            else:
                atoms.append(unavailable_feature(
                    f"{feature_prefix}.{suffix}", "calibration", "float",
                    "insufficient history" if history.observed_count < 2 else "mixed units in calibration history",
                    unit=unit, source_refs=refs, event_timestamp=latest_event,
                    information_available_at=latest_available,
                ))

    return tuple(atoms)
