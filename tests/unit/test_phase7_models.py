from datetime import datetime, timedelta, timezone

import pytest

from qshield.features.schema import FeatureVector, observed_feature
from qshield.models.risk import (RiskExample, chronological_four_way_split, evaluate_risk_model,
                                 train_risk_model)


def _examples(n=80):
    rows=[]
    base=datetime(2026,1,1,tzinfo=timezone.utc)
    for i in range(n):
        t=base+timedelta(days=i)
        label=i%2
        vector=FeatureVector(workload_id=f"w{i}",backend_name="backend-a",prediction_time=t,
            features=(observed_feature("workload.two_qubit_gate_count","workload",i%7+label*5,"integer",
                                       information_available_at=t),
                      observed_feature("freshness.delta_prediction_seconds","freshness",float(i%3),"float",
                                       unit="seconds",information_available_at=t)))
        rows.append(RiskExample(episode_id=f"e{i}",group_id=f"g{i}",workload_family="linear",backend_version="v1",
                                timestamp=t,label=label,feature_vector=vector,measurement_uncertainty=.02))
    return tuple(rows)


def test_four_way_split_is_chronological_grouped_and_nonoverlapping():
    split=chronological_four_way_split(_examples())
    assert split.train[-1].timestamp < split.calibration[0].timestamp
    assert split.calibration[-1].timestamp < split.validation[0].timestamp
    assert split.validation[-1].timestamp < split.test[0].timestamp
    sets=[{r.group_id for r in getattr(split,k)} for k in ("train","calibration","validation","test")]
    assert all(not (sets[i]&sets[j]) for i in range(4) for j in range(i+1,4))


def test_training_requires_both_classes_and_dedicated_calibration_support():
    rows=_examples(80); split=chronological_four_way_split(rows)
    with pytest.raises(ValueError,match="INSUFFICIENT_TRAINING_SUPPORT"):
        train_risk_model(tuple(r.model_copy(update={"label":0}) for r in split.train),split.calibration)
    with pytest.raises(ValueError,match="INSUFFICIENT_CALIBRATION_SUPPORT"):
        train_risk_model(split.train,tuple(r.model_copy(update={"label":0}) for r in split.calibration))


def test_logistic_model_calibration_domain_and_roundtrip():
    split=chronological_four_way_split(_examples())
    model=train_risk_model(split.train,split.calibration,bootstrap_models=8)
    result=model.predict(split.test[0].feature_vector,workload_family="linear",backend_version="v1",measurement_uncertainty=.01)
    assert 0 <= result["p_bad"] <= 1
    assert result["model_uncertainty"] >= 0
    assert result["measurement_uncertainty"] == .01
    assert result["domain_status"] == "SUPPORTED"
    restored=type(model).from_dict(model.to_dict())
    result2=restored.predict(split.test[0].feature_vector,workload_family="linear",backend_version="v1",measurement_uncertainty=.01)
    assert result2["p_bad"] == pytest.approx(result["p_bad"])
    unsupported=restored.predict(split.test[0].feature_vector.model_copy(update={"backend_name":"other"}),
                                 workload_family="linear")
    assert unsupported["p_bad"] is None
    assert unsupported["domain_status"] == "OUT_OF_DOMAIN"


def test_risk_metrics_report_brier_and_calibration_bins():
    split=chronological_four_way_split(_examples())
    model=train_risk_model(split.train,split.calibration,bootstrap_models=2)
    metrics=evaluate_risk_model(model,split.test)["metrics"]
    assert metrics["brier"] is not None
    assert metrics["auroc"] is not None
    assert "calibration_bins" in metrics


def test_random_forest_serialized_model_when_science_extra_is_available():
    pytest.importorskip("sklearn")
    split=chronological_four_way_split(_examples())
    model=train_risk_model(split.train,split.calibration,model_kind="random_forest",bootstrap_models=0)
    restored=type(model).from_dict(model.to_dict())
    p=restored.predict(split.test[0].feature_vector,workload_family="linear",backend_version="v1")["p_bad"]
    assert 0 <= p <= 1


def test_risk_example_rejects_episode_timestamp_that_disagrees_with_prediction_time():
    rows = _examples(40)
    row = rows[0]
    with pytest.raises(ValueError, match="must equal feature_vector.prediction_time"):
        RiskExample(episode_id="bad", group_id="bad", workload_family=row.workload_family,
                    timestamp=row.timestamp + timedelta(days=1), label=row.label,
                    feature_vector=row.feature_vector)


def test_missing_measurement_uncertainty_is_not_silently_zero():
    split = chronological_four_way_split(_examples(80))
    model = train_risk_model(split.train, split.calibration, bootstrap_models=2)
    result = model.predict(split.test[0].feature_vector, workload_family="linear", backend_version="v1")
    assert result["measurement_uncertainty"] is None


def test_backend_version_is_part_of_domain_support():
    split = chronological_four_way_split(_examples(80))
    model = train_risk_model(split.train, split.calibration, bootstrap_models=2)
    changed = model.predict(split.test[0].feature_vector, workload_family="linear", backend_version="v2")
    assert changed["p_bad"] is None
    assert changed["domain_status"] == "OUT_OF_DOMAIN"
    missing = model.predict(split.test[0].feature_vector, workload_family="linear")
    assert missing["p_bad"] is None
    assert missing["domain_status"] == "OUT_OF_DOMAIN"
