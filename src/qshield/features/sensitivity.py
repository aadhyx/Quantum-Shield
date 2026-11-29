"""Convert verified synthetic sensitivity sweeps into feature-family records."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from qshield.features.schema import FeatureValue, observed_feature, unavailable_feature


def sensitivity_result_to_features(
    result: dict[str, Any],
    *,
    prediction_time: datetime,
    information_available_at: datetime,
) -> tuple[FeatureValue, ...]:
    """Create mechanism-specific features without collapsing or relabelling mechanisms."""
    if prediction_time.tzinfo is None or prediction_time.utcoffset() is None:
        raise ValueError("prediction_time must be timezone-aware")
    if information_available_at.tzinfo is None or information_available_at.utcoffset() is None:
        raise ValueError("information_available_at must be timezone-aware")
    t = prediction_time.astimezone(timezone.utc)
    available = information_available_at.astimezone(timezone.utc)
    if available > t:
        raise ValueError("sensitivity sweep was not available at prediction_time")
    if result.get("evidence_class") != "synthetic_simulator":
        raise ValueError("Phase 5/6 sensitivity evidence must remain explicitly synthetic_simulator")

    source_refs = tuple(
        str(value) for value in (result.get("sweep_id"), result.get("config_fingerprint"), result.get("replay_fingerprint"))
        if value
    )
    mechanism = str(result.get("mechanism", "UNKNOWN"))
    parameter = str(result.get("parameter", "unknown"))
    prefix = f"sensitivity.{mechanism}.{parameter}"
    if result.get("status") != "SUPPORTED":
        return (unavailable_feature(
            f"{prefix}.mean_slope", "sensitivity", "float",
            str(result.get("reason", "sensitivity mechanism unsupported by runner")),
            status="UNSUPPORTED", source_refs=source_refs,
            information_available_at=available,
        ),)

    event_timestamp = None
    if result.get("observations"):
        # Simulator outputs have no event-time field; use no fabricated measurement time.
        event_timestamp = None
    atoms: list[FeatureValue] = []
    for point in result.get("sensitivity_curve", []):
        delta = float(point["delta"])
        suffix = f"delta_{delta:+.8g}"
        stats = (
            ("mean_slope", point.get("mean"), "float", "TVD per parameter unit"),
            ("slope_standard_deviation", point.get("standard_deviation"), "float", "TVD per parameter unit"),
            ("slope_standard_error", point.get("standard_error"), "float", "TVD per parameter unit"),
        )
        for metric, value, dtype, unit in stats:
            feature_name = f"{prefix}.{metric}.{suffix}"
            if value is None:
                atoms.append(unavailable_feature(
                    feature_name, "sensitivity", dtype,
                    "at least two repeated executions are required to estimate variability",
                    unit=unit, source_refs=source_refs, information_available_at=available,
                ))
            else:
                atoms.append(observed_feature(
                    feature_name, "sensitivity", float(value), dtype, unit=unit,
                    source_refs=source_refs, event_timestamp=event_timestamp,
                    information_available_at=available,
                ))
    return tuple(atoms)
