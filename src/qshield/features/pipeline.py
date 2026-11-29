"""Unified Phase 6 feature-generation pipeline."""

from __future__ import annotations

from datetime import datetime
from typing import Iterable

from qshield.contracts.models import CalibrationSnapshot, ExecutionTiming, WorkloadRecord
from qshield.features.calibration import extract_calibration_features
from qshield.features.freshness import extract_freshness_features
from qshield.features.schema import FeatureVector
from qshield.features.sensitivity import sensitivity_result_to_features
from qshield.features.workload import extract_workload_features


def build_feature_vector(
    workload: WorkloadRecord,
    *,
    prediction_time: datetime,
    calibration_records: Iterable[CalibrationSnapshot] = (),
    execution_timing: ExecutionTiming | None = None,
    execution_timing_available_at: datetime | None = None,
    sensitivity_evidence: Iterable[tuple[dict, datetime]] = (),
    rolling_window: int = 5,
) -> FeatureVector:
    """Build x(W,t)=[phi(W), psi(H_t), Delta, S(W)] with prediction-time gating.

    ReferenceExecution labels and evaluation outcomes are intentionally not accepted as
    inputs. Any sensitivity sweep must have been generated and available by prediction_time.
    """
    materialized_calibration = tuple(calibration_records)
    features = [*extract_workload_features(workload, prediction_time)]
    features.extend(extract_calibration_features(
        workload, materialized_calibration, prediction_time, rolling_window=rolling_window
    ))
    features.extend(extract_freshness_features(
        workload, materialized_calibration, prediction_time,
        execution_timing=execution_timing,
        execution_timing_available_at=execution_timing_available_at,
    ))
    for result, available_at in sensitivity_evidence:
        features.extend(sensitivity_result_to_features(
            result, prediction_time=prediction_time, information_available_at=available_at
        ))
    return FeatureVector(
        workload_id=workload.workload_id,
        backend_name=workload.backend_name,
        prediction_time=prediction_time,
        features=tuple(features),
    )
