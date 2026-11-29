from datetime import datetime, timedelta, timezone

import pytest

from qshield.features.ablation import (
    EvaluationExample, chronological_group_split, fit_training_transform, load_evaluation_jsonl,
    run_feature_ablations,
)
from qshield.features.schema import FeatureValue, FeatureVector


def _example(index: int, *, depth: float, label: int, include_test_only: bool = False) -> EvaluationExample:
    timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(days=index)
    features = [
        FeatureValue(name="workload.depth", family="workload", value=depth, data_type="float"),
        FeatureValue(name="calibration.T1.mean", family="calibration", value=100.0 + index, data_type="float"),
        FeatureValue(name="freshness.delta_prediction", family="freshness", value=float(index), data_type="float"),
        FeatureValue(name="sensitivity.N1.p.slope", family="sensitivity", value=0.1 * index, data_type="float"),
    ]
    if include_test_only:
        features.append(FeatureValue(name="workload.test_only_feature", family="workload", value=1e9, data_type="float"))
    vector = FeatureVector(
        workload_id=f"w{index}", backend_name="b", prediction_time=timestamp - timedelta(seconds=1),
        features=tuple(features),
    )
    return EvaluationExample(
        episode_id=f"e{index}", group_id=f"g{index}", timestamp=timestamp, label=label,
        feature_vector=vector,
    )


def test_chronological_group_split_disjoint_and_ordered():
    rows = tuple(_example(i, depth=float(i), label=i % 2) for i in range(10))
    split = chronological_group_split(rows)
    assert set(row.group_id for row in split["train"]).isdisjoint(row.group_id for row in split["validation"])
    assert set(row.group_id for row in split["validation"]).isdisjoint(row.group_id for row in split["test"])
    assert max(row.timestamp for row in split["train"]) < min(row.timestamp for row in split["validation"])
    assert max(row.timestamp for row in split["validation"]) < min(row.timestamp for row in split["test"])


def test_chronological_group_split_rejects_overlapping_group_intervals():
    first = _example(0, depth=1.0, label=0)
    spanning = _example(2, depth=2.0, label=1)
    spanning = EvaluationExample(
        episode_id=spanning.episode_id, group_id="g0", timestamp=spanning.timestamp,
        label=spanning.label, feature_vector=spanning.feature_vector,
    )
    middle = _example(1, depth=1.5, label=0)
    later = _example(3, depth=3.0, label=1)
    with pytest.raises(ValueError, match="overlap"):
        chronological_group_split((first, spanning, middle, later))


def test_training_transform_ignores_test_values_and_test_only_columns():
    rows = tuple(_example(i, depth=float(i + 1), label=i % 2, include_test_only=(i == 4)) for i in range(5))
    split = chronological_group_split(rows)
    transform = fit_training_transform(split["train"], {"workload"})
    assert "workload.test_only_feature" not in transform.feature_names
    assert transform.means[transform.feature_names.index("workload.depth")] == pytest.approx(2.0)
    assert transform.medians[transform.feature_names.index("workload.depth")] == pytest.approx(2.0)


def test_ablation_execution_runs_all_required_feature_combinations():
    rows = tuple(_example(i, depth=float(i + 1), label=i % 2) for i in range(10))
    result = run_feature_ablations(rows, iterations=40)
    assert set(result["ablations"]) == {
        "workload_only", "calibration_only", "temporal_only", "sensitivity_only",
        "workload_plus_calibration", "workload_calibration_freshness", "full",
    }
    assert result["evaluation_protocol"].startswith("grouped_chronological")
    assert all(item["preprocessing_fit_partition"] == "train_only" for item in result["ablations"].values())
    assert "test" in result["ablations"]["full"]["metrics"]


def test_ablation_loader_rejects_boolean_label(tmp_path):
    import json

    vector = FeatureVector(
        workload_id="w-bool", backend_name="b",
        prediction_time=datetime(2026, 1, 1, tzinfo=timezone.utc), features=(),
    )
    path = tmp_path / "invalid.jsonl"
    path.write_text(json.dumps({
        "episode_id": "e", "group_id": "g", "timestamp": "2026-01-01T00:00:01+00:00",
        "label": True, "feature_vector": json.loads(vector.to_json()),
    }) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="integer 0 or 1"):
        load_evaluation_jsonl(path)
