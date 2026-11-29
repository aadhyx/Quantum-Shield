"""Phase 6 workload-aware feature extraction and integration."""

from qshield.features.pipeline import build_feature_vector
from qshield.features.schema import FeatureValue, FeatureVector
from qshield.features.workload import extract_workload_features, workload_record_from_snapshot

__all__ = [
    "FeatureValue",
    "FeatureVector",
    "build_feature_vector",
    "extract_workload_features",
    "workload_record_from_snapshot",
]
