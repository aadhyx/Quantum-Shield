"""Simple, auditable calibration-property forecasting baselines (Phase 7)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from math import sqrt
from typing import Iterable

import numpy as np

from qshield.contracts.models import CalibrationSnapshot, MissingStatus


@dataclass(frozen=True, slots=True)
class Forecast:
    backend_name: str
    resource_id: str
    property_name: str
    prediction_time: datetime
    target_time: datetime
    method: str
    value: float | None
    support_count: int
    evidence_ids: tuple[str, ...]
    status: str
    caveat: str | None = None


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("forecast timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def forecast_property(
    records: Iterable[CalibrationSnapshot],
    *,
    backend_name: str,
    resource_id: str,
    property_name: str,
    prediction_time: datetime,
    horizon_seconds: float,
    rolling_window: int = 5,
) -> tuple[Forecast, ...]:
    """Forecast one resource/property using persistence, rolling mean and linear trend.

    Both event time and information-availability time are gated. Records from other
    backends/resources/properties are never pooled. Missing records are not imputed.
    """
    t = _utc(prediction_time)
    if horizon_seconds < 0 or rolling_window < 1:
        raise ValueError("horizon_seconds must be non-negative and rolling_window >= 1")
    eligible = []
    for row in records:
        if (row.backend_name, row.resource_id, row.property_name) != (backend_name, resource_id, property_name):
            continue
        if _utc(row.retrieved_at) > t or _utc(row.snapshot_timestamp) > t:
            continue
        if row.property_timestamp is None or _utc(row.property_timestamp) > t:
            continue
        if row.missing_status == MissingStatus.OBSERVED and row.value is not None:
            eligible.append(row)
    eligible.sort(key=lambda r: (_utc(r.property_timestamp), _utc(r.retrieved_at), r.snapshot_id))
    ids = tuple(row.snapshot_id for row in eligible)
    target = t.timestamp() + horizon_seconds
    target_time = datetime.fromtimestamp(target, tz=timezone.utc)
    if not eligible:
        return tuple(Forecast(backend_name, resource_id, property_name, t, target_time, method,
                              None, 0, (), "INSUFFICIENT_HISTORY", "No observed as-of property values.")
                     for method in ("persistence", "rolling_mean", "linear_trend"))
    values = np.asarray([float(row.value) for row in eligible], dtype=float)
    latest = float(values[-1])
    forecasts: list[Forecast] = [
        Forecast(backend_name, resource_id, property_name, t, target_time, "persistence",
                 latest, len(values), ids, "AVAILABLE")
    ]
    rolling = float(np.mean(values[-rolling_window:]))
    forecasts.append(Forecast(backend_name, resource_id, property_name, t, target_time,
                              "rolling_mean", rolling, min(len(values), rolling_window),
                              ids[-rolling_window:], "AVAILABLE"))
    if len(values) < 2 or len({row.property_timestamp for row in eligible}) < 2:
        forecasts.append(Forecast(backend_name, resource_id, property_name, t, target_time,
                                  "linear_trend", None, len(values), ids, "INSUFFICIENT_HISTORY",
                                  "At least two distinct property timestamps are required."))
    else:
        x = np.asarray([_utc(row.property_timestamp).timestamp() for row in eligible], dtype=float)
        x = x - x.mean()
        slope = float(np.dot(x, values - values.mean()) / np.dot(x, x))
        # Extrapolate from the latest observed property timestamp; slope unit is value/second.
        prediction = latest + slope * (target - _utc(eligible[-1].property_timestamp).timestamp())
        forecasts.append(Forecast(backend_name, resource_id, property_name, t, target_time,
                                  "linear_trend", prediction, len(values), ids, "AVAILABLE",
                                  "Linear extrapolation is a baseline, not a calibrated predictive interval."))
    return tuple(forecasts)


def forecast_error(actual: float, predicted: float) -> dict[str, float]:
    """Single-observation absolute and squared error; aggregate across future snapshots."""
    error = float(predicted) - float(actual)
    return {"absolute_error": abs(error), "squared_error": error * error}


def summarize_forecast_errors(rows: Iterable[tuple[float, float]]) -> dict[str, float | int | None]:
    pairs = tuple((float(actual), float(predicted)) for actual, predicted in rows)
    if not pairs:
        return {"n": 0, "mae": None, "rmse": None}
    errors = np.asarray([pred - actual for actual, pred in pairs], dtype=float)
    return {"n": len(pairs), "mae": float(np.mean(np.abs(errors))),
            "rmse": sqrt(float(np.mean(errors ** 2)))}
