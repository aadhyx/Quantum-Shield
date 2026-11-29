"""Chronological workload-risk estimation with separate uncertainty dimensions.

The feature transform is fitted only on the training partition. Labels are stored in
RiskExample and never inserted into Phase 6 FeatureVector objects.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
import math
from typing import Iterable, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

from qshield.contracts.models import ReferenceLabel, RiskDomainStatus
from qshield.features.schema import FeatureVector


class RiskExample(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    episode_id: str = Field(min_length=1)
    group_id: str = Field(min_length=1)
    workload_family: str = Field(min_length=1)
    backend_version: str | None = None
    timestamp: datetime
    label: Literal[0, 1]
    feature_vector: FeatureVector
    measurement_uncertainty: float | None = Field(default=None, ge=0.0)

    @model_validator(mode="after")
    def episode_time_matches_feature_prediction_time(self):
        if self.timestamp.tzinfo is None or self.timestamp.utcoffset() is None:
            raise ValueError("risk episode timestamp must be timezone-aware")
        if self.timestamp.astimezone(timezone.utc) != self.feature_vector.prediction_time:
            raise ValueError("risk episode timestamp must equal feature_vector.prediction_time")
        return self

    @classmethod
    def from_reference(cls, *, episode_id: str, group_id: str, workload_family: str,
                        feature_vector: FeatureVector, label: ReferenceLabel,
                        backend_version: str | None = None,
                        measurement_uncertainty: float | None = None) -> "RiskExample":
        if label not in (ReferenceLabel.DEGRADED, ReferenceLabel.WITHIN_TOLERANCE):
            raise ValueError("INDETERMINATE/NOT_EVALUATED references cannot be forced into binary training labels")
        return cls(episode_id=episode_id, group_id=group_id, workload_family=workload_family,
                   backend_version=backend_version, timestamp=feature_vector.prediction_time,
                   label=1 if label == ReferenceLabel.DEGRADED else 0,
                   feature_vector=feature_vector,
                   measurement_uncertainty=measurement_uncertainty)


class FourWaySplit(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True, frozen=True)
    train: tuple[RiskExample, ...]
    calibration: tuple[RiskExample, ...]
    validation: tuple[RiskExample, ...]
    test: tuple[RiskExample, ...]
    group_boundaries: dict[str, tuple[str, str]]


def chronological_four_way_split(examples: Iterable[RiskExample], *, fractions=(0.50, 0.15, 0.15, 0.20)) -> FourWaySplit:
    rows = tuple(examples)
    if len(fractions) != 4 or any(v <= 0 for v in fractions) or abs(sum(fractions) - 1.0) > 1e-9:
        raise ValueError("four positive split fractions must sum to 1")
    grouped: dict[str, list[RiskExample]] = defaultdict(list)
    for row in rows:
        grouped[row.group_id].append(row)
    intervals = []
    for group, items in grouped.items():
        times = [_utc(item.timestamp) for item in items]
        intervals.append((min(times), max(times), group))
    intervals.sort()
    if len(intervals) < 4:
        raise ValueError("at least four non-overlapping chronological groups are required")
    for left, right in zip(intervals, intervals[1:]):
        if left[1] >= right[0]:
            raise ValueError("group time windows overlap; aggregate into non-overlapping windows first")
    counts = [max(1, int(len(intervals) * f)) for f in fractions[:3]]
    while sum(counts) >= len(intervals):
        index = max(range(3), key=lambda i: counts[i])
        counts[index] -= 1
    boundaries = [0, counts[0], counts[0] + counts[1], counts[0] + counts[1] + counts[2], len(intervals)]
    group_sets = [set(item[2] for item in intervals[boundaries[i]:boundaries[i+1]]) for i in range(4)]
    if any(not part for part in group_sets):
        raise ValueError("split created an empty partition")
    parts = [tuple(row for row in rows if row.group_id in group_set) for group_set in group_sets]
    labels = ("train", "calibration", "validation", "test")
    output = {name: part for name, part in zip(labels, parts)}
    b = {name: (min(_utc(x.timestamp).isoformat() for x in part),
                max(_utc(x.timestamp).isoformat() for x in part)) for name, part in output.items()}
    ordered = [b[name] for name in labels]
    if not all(ordered[i][1] < ordered[i+1][0] for i in range(3)):
        raise ValueError("four-way chronological boundaries are not strictly ordered")
    return FourWaySplit(**output, group_boundaries=b)


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


@dataclass(frozen=True, slots=True)
class FeatureTransform:
    families: tuple[str, ...]
    feature_names: tuple[str, ...]
    medians: tuple[float, ...]
    means: tuple[float, ...]
    scales: tuple[float, ...]

    def matrix(self, vectors: Iterable[FeatureVector]) -> np.ndarray:
        vectors = tuple(vectors)
        result = np.zeros((len(vectors), len(self.feature_names) * 2), dtype=float)
        for i, vector in enumerate(vectors):
            observed = _numeric_features(vector, set(self.families))
            for j, name in enumerate(self.feature_names):
                missing = name not in observed
                value = self.medians[j] if missing else observed[name]
                result[i, j] = (value - self.means[j]) / self.scales[j]
                result[i, len(self.feature_names)+j] = float(missing)
        return result


def _numeric_features(vector: FeatureVector, families: set[str]) -> dict[str, float]:
    output = {}
    for feature in vector.features:
        if feature.family not in families or feature.status != "OBSERVED":
            continue
        if feature.data_type not in {"integer", "float", "boolean"}:
            continue
        if isinstance(feature.value, bool):
            output[feature.name] = float(feature.value)
        elif isinstance(feature.value, (int, float)) and math.isfinite(float(feature.value)):
            output[feature.name] = float(feature.value)
    return output


def fit_transform(train: tuple[RiskExample, ...], families: tuple[str, ...],
                  allowed_feature_names: tuple[str, ...] | None = None) -> FeatureTransform:
    if not train:
        raise ValueError("training partition is empty")
    allowed = set(allowed_feature_names) if allowed_feature_names is not None else None
    names = sorted({f.name for row in train for f in row.feature_vector.features
                    if f.family in families and f.data_type in {"integer", "float", "boolean"}
                    and (allowed is None or f.name in allowed)})
    supported, medians, means, scales = [], [], [], []
    values_by_row = [_numeric_features(row.feature_vector, set(families)) for row in train]
    for name in names:
        observed = [row[name] for row in values_by_row if name in row]
        if not observed:
            continue
        median = float(np.median(observed))
        col = np.asarray([row.get(name, median) for row in values_by_row], dtype=float)
        scale = float(col.std()) or 1.0
        supported.append(name); medians.append(median); means.append(float(col.mean())); scales.append(scale)
    return FeatureTransform(families, tuple(supported), tuple(medians), tuple(means), tuple(scales))


def _sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -35, 35)))


def _fit_logistic(x: np.ndarray, y: np.ndarray, *, steps: int = 1000, lr: float = 0.04, l2: float = 0.01):
    p = (y.sum() + 1.0) / (len(y) + 2.0)
    bias = float(np.log(p / (1-p)))
    w = np.zeros(x.shape[1], dtype=float)
    for _ in range(steps):
        probs = _sigmoid(x @ w + bias)
        err = probs - y
        w -= lr * ((x.T @ err) / len(y) + l2*w)
        bias -= lr * float(err.mean())
    return w, bias


def _auc(y: np.ndarray, p: np.ndarray) -> float | None:
    pos, neg = p[y == 1], p[y == 0]
    if not len(pos) or not len(neg):
        return None
    # Mann-Whitney with average credit for ties.
    return float(np.mean([(np.mean(a > neg) + 0.5*np.mean(a == neg)) for a in pos]))


def _average_precision(y: np.ndarray, p: np.ndarray) -> float | None:
    positives = int(y.sum())
    if not positives:
        return None
    order = np.argsort(-p, kind="mergesort")
    sy = y[order]
    tp = np.cumsum(sy)
    precision = tp / np.arange(1, len(y)+1)
    return float(np.sum(precision * sy) / positives)


def classification_metrics(y: Iterable[int], p: Iterable[float], *, threshold: float = 0.5) -> dict:
    y = np.asarray(tuple(y), dtype=int); p = np.asarray(tuple(p), dtype=float)
    pred = p >= threshold
    tp = int(np.sum(pred & (y == 1))); fp = int(np.sum(pred & (y == 0)))
    fn = int(np.sum(~pred & (y == 1)))
    precision = tp/(tp+fp) if tp+fp else 0.0
    recall = tp/(tp+fn) if tp+fn else None
    # Equal-frequency calibration bins are deliberately descriptive; report counts.
    bins = []
    for low, high in zip(np.linspace(0, 1, 11)[:-1], np.linspace(0, 1, 11)[1:]):
        mask = (p >= low) & ((p < high) if high < 1 else (p <= high))
        if np.any(mask):
            bins.append({"lower": float(low), "upper": float(high), "n": int(mask.sum()),
                         "mean_probability": float(p[mask].mean()), "observed_rate": float(y[mask].mean())})
    ece = float(sum(b["n"]/len(y)*abs(b["mean_probability"]-b["observed_rate"]) for b in bins)) if len(y) else None
    return {"n": int(len(y)), "positives": int(y.sum()), "brier": float(np.mean((p-y)**2)) if len(y) else None,
            "auroc": _auc(y,p), "auprc": _average_precision(y,p), "precision": precision,
            "recall": recall, "f1": 2*precision*recall/(precision+recall) if recall is not None and precision+recall else 0.0,
            "expected_calibration_error": ece, "calibration_bins": bins, "threshold": threshold}


@dataclass(frozen=True, slots=True)
class PlattCalibrator:
    slope: float
    intercept: float

    def predict(self, logits: np.ndarray) -> np.ndarray:
        return _sigmoid(self.slope * logits + self.intercept)


@dataclass(frozen=True, slots=True)
class RiskModel:
    model_version: str
    model_kind: str
    transform: FeatureTransform
    weights: tuple[float, ...]
    intercept: float
    calibrator: PlattCalibrator
    bootstrap_parameters: tuple[tuple[tuple[float, ...], float], ...]
    supported_backends: tuple[str, ...]
    supported_backend_versions: tuple[str, ...]
    supported_workload_families: tuple[str, ...]
    feature_ranges: dict[str, tuple[float, float]]
    maximum_missing_fraction: float
    calibration_status: str
    train_episode_count: int
    calibration_episode_count: int
    forest_trees: tuple[dict, ...] = ()

    def _forest_predict(self, x: np.ndarray, tree: dict) -> np.ndarray:
        left = tree["children_left"]; right = tree["children_right"]
        feature = tree["feature"]; threshold = tree["threshold"]; positive = tree["positive_rate"]
        output = np.zeros(x.shape[0], dtype=float)
        for row_index, row in enumerate(x):
            node = 0
            while left[node] != -1:
                node = left[node] if row[feature[node]] <= threshold[node] else right[node]
            output[row_index] = positive[node]
        return output

    def to_dict(self) -> dict:
        return {"model_version": self.model_version, "model_kind": self.model_kind,
                "transform": {"families": list(self.transform.families),
                              "feature_names": list(self.transform.feature_names),
                              "medians": list(self.transform.medians), "means": list(self.transform.means),
                              "scales": list(self.transform.scales)},
                "weights": list(self.weights), "intercept": self.intercept,
                "calibrator": {"slope": self.calibrator.slope, "intercept": self.calibrator.intercept},
                "bootstrap_parameters": [[list(w), b] for w,b in self.bootstrap_parameters],
                "forest_trees": list(self.forest_trees),
                "supported_backends": list(self.supported_backends),
                "supported_backend_versions": list(self.supported_backend_versions),
                "supported_workload_families": list(self.supported_workload_families),
                "feature_ranges": {k:list(v) for k,v in self.feature_ranges.items()},
                "maximum_missing_fraction": self.maximum_missing_fraction,
                "calibration_status": self.calibration_status,
                "train_episode_count": self.train_episode_count,
                "calibration_episode_count": self.calibration_episode_count}

    @classmethod
    def from_dict(cls, data: dict) -> "RiskModel":
        transform_data = data["transform"]
        transform = FeatureTransform(tuple(transform_data["families"]), tuple(transform_data["feature_names"]),
                                     tuple(transform_data["medians"]), tuple(transform_data["means"]),
                                     tuple(transform_data["scales"]))
        return cls(data["model_version"], data["model_kind"], transform, tuple(data["weights"]),
                   float(data["intercept"]), PlattCalibrator(**data["calibrator"]),
                   tuple((tuple(w),float(b)) for w,b in data["bootstrap_parameters"]),
                   tuple(data["supported_backends"]), tuple(data.get("supported_backend_versions", ())),
                   tuple(data["supported_workload_families"]),
                   {k:tuple(v) for k,v in data["feature_ranges"].items()},
                   float(data["maximum_missing_fraction"]), data["calibration_status"],
                   int(data["train_episode_count"]), int(data["calibration_episode_count"]),
                   tuple(data.get("forest_trees", ())))

    def _raw_logits(self, vectors: Iterable[FeatureVector]) -> tuple[np.ndarray, np.ndarray]:
        x = self.transform.matrix(vectors)
        if self.model_kind == "random_forest":
            tree_probs = np.stack([self._forest_predict(x, tree) for tree in self.forest_trees], axis=0)
            ensemble = np.log(np.clip(tree_probs, 1e-6, 1-1e-6) / np.clip(1-tree_probs, 1e-6, 1-1e-6))
            base_prob = tree_probs.mean(axis=0)
            base = np.log(np.clip(base_prob, 1e-6, 1-1e-6) / np.clip(1-base_prob, 1e-6, 1-1e-6))
            return base, ensemble
        base = x @ np.asarray(self.weights) + self.intercept
        ensemble = [x @ np.asarray(weights) + intercept for weights, intercept in self.bootstrap_parameters]
        return base, np.stack(ensemble, axis=0) if ensemble else base[None, :]

    def check_domain(self, vector: FeatureVector, workload_family: str,
                     backend_version: str | None = None) -> tuple[RiskDomainStatus, tuple[str, ...]]:
        reasons = []
        if vector.backend_name not in self.supported_backends:
            return RiskDomainStatus.OUT_OF_DOMAIN, ("backend_not_seen_in_training",)
        if self.supported_backend_versions:
            if backend_version is None:
                return RiskDomainStatus.OUT_OF_DOMAIN, ("backend_version_missing_at_prediction",)
            if backend_version not in self.supported_backend_versions:
                return RiskDomainStatus.OUT_OF_DOMAIN, ("backend_version_not_seen_in_training",)
        else:
            reasons.append("backend_version_not_recorded_in_training")
        if workload_family not in self.supported_workload_families:
            return RiskDomainStatus.OUT_OF_DOMAIN, ("workload_family_not_seen_in_training",)
        vals = _numeric_features(vector, set(self.transform.families))
        expected = max(len(self.transform.feature_names), 1)
        missing = 1.0 - sum(name in vals for name in self.transform.feature_names)/expected
        if missing > self.maximum_missing_fraction:
            return RiskDomainStatus.OUT_OF_DOMAIN, ("missingness_exceeds_model_support",)
        for name, value in vals.items():
            if name in self.feature_ranges:
                lo, hi = self.feature_ranges[name]
                if value < lo or value > hi:
                    reasons.append(f"feature_outside_training_range:{name}")
        return (RiskDomainStatus.LIMITED_SUPPORT, tuple(reasons)) if reasons else (RiskDomainStatus.SUPPORTED, ())

    def predict(self, vector: FeatureVector, *, workload_family: str,
                backend_version: str | None = None,
                measurement_uncertainty: float | None = None) -> dict:
        if measurement_uncertainty is not None and measurement_uncertainty < 0:
            raise ValueError("measurement_uncertainty must be non-negative when provided")
        domain, caveats = self.check_domain(vector, workload_family, backend_version)
        logits, ensemble = self._raw_logits((vector,))
        p = float(self.calibrator.predict(logits)[0])
        ensemble_p = self.calibrator.predict(ensemble[:, 0])
        model_uncertainty = float(np.std(ensemble_p, ddof=1)) if len(ensemble_p) > 1 else None
        if domain in (RiskDomainStatus.OUT_OF_DOMAIN, RiskDomainStatus.INSUFFICIENT_TRAINING_SUPPORT):
            p_out = None
        else:
            p_out = p
        return {"workload_id": vector.workload_id, "prediction_time": vector.prediction_time.isoformat(),
                "p_bad": p_out, "raw_probability": p, "backend_version": backend_version,
                "measurement_uncertainty": (float(measurement_uncertainty) if measurement_uncertainty is not None else None),
                "model_uncertainty": model_uncertainty, "domain_status": domain.value,
                "model_version": self.model_version, "caveats": list(caveats),
                "calibration_status": self.calibration_status}


def _predict_serialized_tree(x: np.ndarray, tree: dict) -> np.ndarray:
    left = tree["children_left"]; right = tree["children_right"]
    feature = tree["feature"]; threshold = tree["threshold"]; positive = tree["positive_rate"]
    output = np.zeros(x.shape[0], dtype=float)
    for row_index, row in enumerate(x):
        node = 0
        while left[node] != -1:
            node = left[node] if row[feature[node]] <= threshold[node] else right[node]
        output[row_index] = positive[node]
    return output


def train_risk_model(
    train: tuple[RiskExample, ...], calibration: tuple[RiskExample, ...], *,
    families: tuple[str, ...] = ("workload", "calibration", "freshness", "sensitivity"),
    model_kind: Literal["logistic", "random_forest"] = "logistic", seed: int = 20261129,
    bootstrap_models: int = 15, maximum_missing_fraction: float = 0.5,
    allowed_feature_names: tuple[str, ...] | None = None,
) -> RiskModel:
    if not train or not calibration:
        raise ValueError("train and calibration partitions must be non-empty")
    y = np.asarray([r.label for r in train], dtype=int)
    cy = np.asarray([r.label for r in calibration], dtype=int)
    if len(np.unique(y)) < 2:
        raise ValueError("INSUFFICIENT_TRAINING_SUPPORT: training partition must contain both classes")
    if len(np.unique(cy)) < 2:
        raise ValueError("INSUFFICIENT_CALIBRATION_SUPPORT: calibration partition must contain both classes")
    transform = fit_transform(train, families, allowed_feature_names)
    x = transform.matrix(r.feature_vector for r in train)
    cx = transform.matrix(r.feature_vector for r in calibration)
    if x.shape[1] == 0:
        raise ValueError("no supported numeric features in selected families")
    if model_kind == "logistic":
        weights, intercept = _fit_logistic(x,y)
        bootstrap = []
        rng = np.random.default_rng(seed)
        groups: dict[str, list[int]] = defaultdict(list)
        for i, row in enumerate(train): groups[row.group_id].append(i)
        group_ids = sorted(groups)
        for _ in range(max(0, bootstrap_models)):
            sampled = rng.choice(group_ids, size=len(group_ids), replace=True)
            indices = np.asarray([idx for group in sampled for idx in groups[str(group)]], dtype=int)
            if len(np.unique(y[indices])) < 2:
                continue
            bw, bi = _fit_logistic(x[indices], y[indices], steps=700)
            bootstrap.append((tuple(float(v) for v in bw), float(bi)))
        raw_cal = cx @ weights + intercept
    else:
        try:
            from sklearn.ensemble import RandomForestClassifier
        except ImportError as exc:
            raise RuntimeError("random_forest requires the optional 'science' extra") from exc
        model = RandomForestClassifier(n_estimators=80, max_depth=4, min_samples_leaf=3,
                                       random_state=seed, class_weight="balanced_subsample", n_jobs=1)
        model.fit(x,y)
        if list(model.classes_) != [0,1]:
            raise ValueError("random forest training did not contain both classes")
        weights = np.zeros(x.shape[1], dtype=float); intercept = 0.0; bootstrap = []
        forest_trees = []
        for estimator in model.estimators_:
            tree = estimator.tree_
            values = tree.value[:, 0, :]
            positive_index = list(estimator.classes_).index(1)
            rates = values[:, positive_index] / np.maximum(values.sum(axis=1), 1e-12)
            forest_trees.append({"children_left": tree.children_left.astype(int).tolist(),
                                 "children_right": tree.children_right.astype(int).tolist(),
                                 "feature": tree.feature.astype(int).tolist(),
                                 "threshold": tree.threshold.astype(float).tolist(),
                                 "positive_rate": rates.astype(float).tolist()})
        tree_probs = np.stack([_predict_serialized_tree(cx, tree) for tree in forest_trees], axis=0)
        raw_cal_prob = tree_probs.mean(axis=0)
        raw_cal = np.log(np.clip(raw_cal_prob, 1e-6, 1-1e-6) / np.clip(1-raw_cal_prob, 1e-6, 1-1e-6))
    cal_slope, cal_intercept = _fit_logistic(raw_cal.reshape(-1,1), cy, steps=800, lr=0.03, l2=0.02)
    calibrator = PlattCalibrator(float(cal_slope[0]), float(cal_intercept))
    ranges = {}
    for name in transform.feature_names:
        observed = [_numeric_features(r.feature_vector, set(families))[name]
                    for r in train if name in _numeric_features(r.feature_vector, set(families))]
        if observed: ranges[name] = (float(min(observed)), float(max(observed)))
    return RiskModel("phase7.1.0", model_kind, transform, tuple(float(v) for v in weights),
                     float(intercept), calibrator, tuple(bootstrap),
                     tuple(sorted({r.feature_vector.backend_name for r in train})),
                     tuple(sorted({r.backend_version for r in train if r.backend_version is not None})),
                     tuple(sorted({r.workload_family for r in train})), ranges,
                     maximum_missing_fraction, "PLATT_CALIBRATED_ON_CHRONOLOGICAL_CALIBRATION_SET",
                     len(train), len(calibration), tuple(forest_trees) if model_kind == "random_forest" else ())


def evaluate_risk_model(model: RiskModel, examples: tuple[RiskExample, ...], *, threshold: float = 0.5) -> dict:
    predictions = [model.predict(row.feature_vector, workload_family=row.workload_family,
                                  backend_version=row.backend_version,
                                  measurement_uncertainty=row.measurement_uncertainty) for row in examples]
    if any(row["p_bad"] is None for row in predictions):
        supported = [i for i,p in enumerate(predictions) if p["p_bad"] is not None]
    else:
        supported = list(range(len(examples)))
    if not supported:
        return {"n": len(examples), "supported_n": 0, "metrics": None, "domain_status_counts": _domain_counts(predictions)}
    y = [examples[i].label for i in supported]
    p = [predictions[i]["p_bad"] for i in supported]
    return {"n": len(examples), "supported_n": len(supported),
            "metrics": classification_metrics(y,p,threshold=threshold),
            "domain_status_counts": _domain_counts(predictions),
            "measurement_uncertainty_mean": (
                float(np.mean([predictions[i]["measurement_uncertainty"] for i in supported
                               if predictions[i]["measurement_uncertainty"] is not None]))
                if any(predictions[i]["measurement_uncertainty"] is not None for i in supported) else None),
            "model_uncertainty_mean": (
                float(np.mean([predictions[i]["model_uncertainty"] for i in supported
                               if predictions[i]["model_uncertainty"] is not None]))
                if any(predictions[i]["model_uncertainty"] is not None for i in supported) else None)}


def _domain_counts(rows):
    out = defaultdict(int)
    for r in rows: out[r["domain_status"]] += 1
    return dict(out)
