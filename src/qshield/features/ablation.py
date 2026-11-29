"""Grouped chronological feature ablations with training-only preprocessing."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from qshield.features.schema import FeatureVector


@dataclass(frozen=True, slots=True)
class EvaluationExample:
    episode_id: str
    group_id: str
    timestamp: datetime
    label: int
    feature_vector: FeatureVector

    def __post_init__(self) -> None:
        if not self.episode_id or not self.group_id:
            raise ValueError("episode_id and group_id must be non-empty")
        if self.timestamp.tzinfo is None or self.timestamp.utcoffset() is None:
            raise ValueError("evaluation timestamp must be timezone-aware")
        if self.label not in (0, 1) or isinstance(self.label, bool):
            raise ValueError("evaluation label must be integer 0 or 1")
        if self.feature_vector.prediction_time > self.timestamp.astimezone(timezone.utc):
            raise ValueError("feature vector prediction_time cannot follow the evaluation episode timestamp")


def load_evaluation_jsonl(path: str | Path) -> tuple[EvaluationExample, ...]:
    """Load separated labels and feature vectors; labels never enter FeatureVector."""
    examples = []
    with Path(path).open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                vector = FeatureVector.model_validate(row["feature_vector"])
                timestamp = datetime.fromisoformat(str(row["timestamp"]).replace("Z", "+00:00"))
                label = row["label"]
                if isinstance(label, bool) or not isinstance(label, int) or label not in (0, 1):
                    raise ValueError("label must be an integer 0 or 1, not a boolean or coercible string")
                examples.append(EvaluationExample(
                    episode_id=str(row["episode_id"]),
                    group_id=str(row["group_id"]),
                    timestamp=timestamp,
                    label=label,
                    feature_vector=vector,
                ))
            except Exception as exc:
                raise ValueError(f"invalid ablation row at {path}:{line_number}: {exc}") from exc
    if not examples:
        raise ValueError("ablation dataset contains no examples")
    return tuple(examples)


def chronological_group_split(
    examples: Iterable[EvaluationExample], *, train_fraction: float = 0.60, validation_fraction: float = 0.20
) -> dict[str, tuple[EvaluationExample, ...]]:
    """Split contiguous chronological groups; a group is never divided across partitions."""
    rows = tuple(examples)
    if not 0.0 < train_fraction < 1.0 or not 0.0 < validation_fraction < 1.0:
        raise ValueError("split fractions must be in (0,1)")
    if train_fraction + validation_fraction >= 1.0:
        raise ValueError("train_fraction + validation_fraction must be < 1")
    grouped: dict[str, list[EvaluationExample]] = defaultdict(list)
    for row in rows:
        grouped[row.group_id].append(row)
    if len(grouped) < 3:
        raise ValueError("at least three chronological groups are required")

    intervals = []
    for group_id, group_rows in grouped.items():
        times = [row.timestamp.astimezone(timezone.utc) for row in group_rows]
        intervals.append((min(times), max(times), group_id))
    intervals.sort(key=lambda item: (item[0], item[1], item[2]))
    for previous, current in zip(intervals, intervals[1:]):
        if previous[1] >= current[0]:
            raise ValueError(
                "group time intervals overlap; aggregate into predeclared chronological windows "
                "before ablation rather than splitting correlated episodes"
            )

    group_count = len(intervals)
    train_n = max(1, int(math.floor(group_count * train_fraction)))
    validation_n = max(1, int(math.floor(group_count * validation_fraction)))
    if train_n + validation_n >= group_count:
        train_n = group_count - 2
        validation_n = 1
    train_ids = {row[2] for row in intervals[:train_n]}
    validation_ids = {row[2] for row in intervals[train_n:train_n + validation_n]}
    test_ids = {row[2] for row in intervals[train_n + validation_n:]}
    if not train_ids or not validation_ids or not test_ids:
        raise ValueError("chronological split yielded an empty partition")

    split = {
        "train": tuple(row for row in rows if row.group_id in train_ids),
        "validation": tuple(row for row in rows if row.group_id in validation_ids),
        "test": tuple(row for row in rows if row.group_id in test_ids),
    }
    boundaries = {
        key: (min(row.timestamp for row in values), max(row.timestamp for row in values))
        for key, values in split.items()
    }
    if not (
        boundaries["train"][1] < boundaries["validation"][0]
        and boundaries["validation"][1] < boundaries["test"][0]
    ):
        raise ValueError("chronological boundaries are not strictly ordered")
    return split


def _numeric_features(vector: FeatureVector, families: set[str]) -> dict[str, float]:
    result: dict[str, float] = {}
    for feature in vector.features:
        if feature.family not in families or feature.status != "OBSERVED":
            continue
        if feature.data_type not in {"integer", "float", "boolean"}:
            continue
        if isinstance(feature.value, bool):
            result[feature.name] = float(feature.value)
        elif isinstance(feature.value, (int, float)) and math.isfinite(float(feature.value)):
            result[feature.name] = float(feature.value)
    return result


@dataclass(frozen=True, slots=True)
class TrainingTransform:
    feature_names: tuple[str, ...]
    medians: tuple[float, ...]
    means: tuple[float, ...]
    scales: tuple[float, ...]
    dropped_no_training_support: tuple[str, ...]

    def transform(self, examples: tuple[EvaluationExample, ...], families: set[str]) -> np.ndarray:
        matrix = np.zeros((len(examples), len(self.feature_names) * 2), dtype=np.float64)
        for row_index, example in enumerate(examples):
            values = _numeric_features(example.feature_vector, families)
            for col_index, name in enumerate(self.feature_names):
                is_missing = name not in values
                raw = self.medians[col_index] if is_missing else values[name]
                matrix[row_index, col_index] = (raw - self.means[col_index]) / self.scales[col_index]
                matrix[row_index, len(self.feature_names) + col_index] = 1.0 if is_missing else 0.0
        return matrix


def fit_training_transform(
    train: tuple[EvaluationExample, ...], families: set[str]
) -> TrainingTransform:
    """Fit column selection, median imputation and scaling using training rows only."""
    train_values = [_numeric_features(row.feature_vector, families) for row in train]
    candidates = sorted({
        feature.name
        for row in train
        for feature in row.feature_vector.features
        if feature.family in families and feature.data_type in {"integer", "float", "boolean"}
    })
    supported: list[str] = []
    dropped: list[str] = []
    medians: list[float] = []
    means: list[float] = []
    scales: list[float] = []
    for name in candidates:
        observed = [values[name] for values in train_values if name in values]
        if not observed:
            dropped.append(name)
            continue
        median = float(np.median(np.asarray(observed, dtype=np.float64)))
        imputed = np.asarray([values.get(name, median) for values in train_values], dtype=np.float64)
        mean_value = float(imputed.mean())
        scale = float(imputed.std())
        if scale == 0.0 or not math.isfinite(scale):
            scale = 1.0
        supported.append(name)
        medians.append(median)
        means.append(mean_value)
        scales.append(scale)
    return TrainingTransform(
        feature_names=tuple(supported),
        medians=tuple(medians),
        means=tuple(means),
        scales=tuple(scales),
        dropped_no_training_support=tuple(dropped),
    )


def _sigmoid(values: np.ndarray) -> np.ndarray:
    values = np.clip(values, -35.0, 35.0)
    return 1.0 / (1.0 + np.exp(-values))


def _fit_logistic(x: np.ndarray, y: np.ndarray, *, iterations: int = 500, learning_rate: float = 0.1, l2: float = 1e-3) -> tuple[np.ndarray, float]:
    prevalence = (float(y.sum()) + 1.0) / (len(y) + 2.0)
    intercept = math.log(prevalence / (1.0 - prevalence))
    weights = np.zeros(x.shape[1], dtype=np.float64)
    if len(set(y.tolist())) < 2:
        return weights, intercept
    for _ in range(iterations):
        probabilities = _sigmoid(x @ weights + intercept)
        error = probabilities - y
        grad_w = (x.T @ error) / len(y) + l2 * weights
        grad_b = float(error.mean())
        weights -= learning_rate * grad_w
        intercept -= learning_rate * grad_b
    return weights, intercept


def _rank_metrics(y_true: np.ndarray, probabilities: np.ndarray) -> dict[str, float | int | None]:
    positives = int(y_true.sum())
    negatives = int(len(y_true) - positives)
    order = np.argsort(-probabilities, kind="mergesort")
    sorted_y = y_true[order]
    cumulative_tp = np.cumsum(sorted_y)
    cumulative_fp = np.cumsum(1 - sorted_y)
    precision = cumulative_tp / np.maximum(cumulative_tp + cumulative_fp, 1)
    recall = cumulative_tp / positives if positives else np.zeros_like(precision, dtype=float)
    auprc = float(np.sum((recall - np.concatenate(([0.0], recall[:-1]))) * precision)) if positives else None

    if positives and negatives:
        # Pairwise AUROC is transparent and handles ties with half credit.
        pos_scores = probabilities[y_true == 1]
        neg_scores = probabilities[y_true == 0]
        auc = float(sum((p > n) + 0.5 * (p == n) for p in pos_scores for n in neg_scores) / (positives * negatives))
    else:
        auc = None
    predicted = probabilities >= 0.5
    tp = int(np.sum(predicted & (y_true == 1)))
    fp = int(np.sum(predicted & (y_true == 0)))
    fn = int(np.sum((~predicted) & (y_true == 1)))
    return {
        "n": int(len(y_true)),
        "positives": positives,
        "negatives": negatives,
        "auprc_average_precision": auprc,
        "auroc": auc,
        "brier_score": float(np.mean((probabilities - y_true) ** 2)),
        "precision_at_0_5": float(tp / (tp + fp)) if tp + fp else None,
        "recall_at_0_5": float(tp / (tp + fn)) if tp + fn else None,
        "threshold": 0.5,
    }


def _run_one_ablation(
    split: dict[str, tuple[EvaluationExample, ...]], families: set[str], *, iterations: int = 500
) -> dict[str, Any]:
    transform = fit_training_transform(split["train"], families)
    train_x = transform.transform(split["train"], families)
    validation_x = transform.transform(split["validation"], families)
    test_x = transform.transform(split["test"], families)
    train_y = np.asarray([row.label for row in split["train"]], dtype=np.float64)
    weights, intercept = _fit_logistic(train_x, train_y, iterations=iterations)

    def metrics(partition: str, matrix: np.ndarray) -> dict[str, Any]:
        examples = split[partition]
        y = np.asarray([row.label for row in examples], dtype=np.int64)
        probabilities = _sigmoid(matrix @ weights + intercept)
        return _rank_metrics(y, probabilities)

    return {
        "feature_families": sorted(families),
        "numeric_features_used": list(transform.feature_names),
        "missingness_indicator_count": len(transform.feature_names),
        "features_dropped_no_training_support": list(transform.dropped_no_training_support),
        "preprocessing_fit_partition": "train_only",
        "train_normalization_mean": list(transform.means),
        "train_normalization_scale": list(transform.scales),
        "train_medians": list(transform.medians),
        "metrics": {
            "train": metrics("train", train_x),
            "validation": metrics("validation", validation_x),
            "test": metrics("test", test_x),
        },
        "model": "fixed_l2_logistic_regression_gradient_descent",
        "model_hyperparameters": {"iterations": iterations, "learning_rate": 0.1, "l2": 1e-3, "threshold": 0.5},
    }


def run_feature_ablations(
    examples: Iterable[EvaluationExample], *, iterations: int = 500
) -> dict[str, Any]:
    """Execute predeclared family ablations on an immutable grouped chronological split."""
    rows = tuple(examples)
    split = chronological_group_split(rows)
    train_times = [row.timestamp.astimezone(timezone.utc).isoformat() for row in split["train"]]
    validation_times = [row.timestamp.astimezone(timezone.utc).isoformat() for row in split["validation"]]
    test_times = [row.timestamp.astimezone(timezone.utc).isoformat() for row in split["test"]]
    plans = {
        "workload_only": {"workload"},
        "calibration_only": {"calibration"},
        "temporal_only": {"freshness"},
        "sensitivity_only": {"sensitivity"},
        "workload_plus_calibration": {"workload", "calibration"},
        "workload_calibration_freshness": {"workload", "calibration", "freshness"},
        "full": {"workload", "calibration", "freshness", "sensitivity"},
    }
    return {
        "schema_version": "1.0.0",
        "evaluation_protocol": "grouped_chronological_60_20_20_by_group_interval",
        "split_counts": {key: len(value) for key, value in split.items()},
        "split_group_ids": {
            key: sorted({row.group_id for row in value}) for key, value in split.items()
        },
        "split_timestamp_ranges": {
            "train": [min(train_times), max(train_times)],
            "validation": [min(validation_times), max(validation_times)],
            "test": [min(test_times), max(test_times)],
        },
        "label_policy": "label is used only by the ablation evaluator and is not part of FeatureVector",
        "ablations": {
            name: _run_one_ablation(split, families, iterations=iterations)
            for name, families in plans.items()
        },
        "caveats": [
            "A fixed, lightweight logistic baseline is used; this is not evidence that a complex model is justified.",
            "Only numeric and boolean scalar features are included; categorical encoding is not implemented.",
            "The 0.5 threshold is fixed and not tuned on the test partition.",
            "AUPRC/AUROC are null where the evaluated partition lacks required classes.",
            "Small group counts make all metrics exploratory; confidence intervals are not estimated here.",
        ],
    }
