#!/usr/bin/env python3
"""Run a reproducible *analytic toy-model* feasibility study for Phases 7-10.

This is deliberately NOT Qiskit/Aer, not a Bell-circuit implementation, and not hardware evidence.
It instantiates the blueprint's independent parity-error accumulation equation
q_m = [1 - (1 - 2p)^m] / 2, samples finite-shot binary outcomes, and exercises the
risk, diagnostic-qualification, policy, Sentinel and calibration-forecast pipelines.
The generated inputs, truth oracle, seeds, configurations and outputs are archived.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
import math
import platform
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np

from qshield.contracts.models import (
    CostVector, DiagnosticOutcome, EvidenceOrigin, EvidenceProvenance,
    ProvenanceEntry, ReferenceLabel, CalibrationSnapshot,
)
from qshield.evaluation.hypotheses import (
    compare_h3_paired_probe_episodes, paired_group_bootstrap_delta,
    train_h1_model_set, evaluate_h1_models,
)
from qshield.evaluation.sentinel import SentinelCandidate, run_sentinel_audit
from qshield.features.schema import FeatureVector, observed_feature
from qshield.models.forecasting import forecast_property, summarize_forecast_errors
from qshield.simulation.analytic_toy import (
    binary_weissman_radius, label_binary_discrepancy, parity_error_probability,
)
from qshield.models.risk import (
    RiskExample, chronological_four_way_split, train_risk_model, evaluate_risk_model,
)
from qshield.qualification.core import ProbeEpisode, qualify_probe
from qshield.policy.evaluation import PolicyEpisode, compare_b1_to_b5, select_threshold

SEED = 20261129
EPSILON = 0.05
ALPHA = 0.05
TARGET_SHOTS = 32768
PROBE_SHOTS = 32768
N_EPISODES = 2400
BASE_TIME = datetime(2026, 1, 1, tzinfo=timezone.utc)
BACKEND = "ANALYTIC_PARITY_TOY_BACKEND"
BACKEND_VERSION = "analytic-parity-dgp-1.0"
WORKLOAD_FAMILY = "parity_repetition_toy"
NOISE_DOMAIN = "iid_binary_parity_errors"


def build_feature_vector(i: int, prediction_time: datetime, m: int, p_hat: float,
                         age_seconds: float, readout_hat: float) -> FeatureVector:
    predicted_q = (1.0 - (1.0 - 2.0 * p_hat) ** m) / 2.0
    delta = 0.002
    q_plus = (1.0 - (1.0 - 2.0 * min(0.49, p_hat + delta)) ** m) / 2.0
    q_base = predicted_q
    finite_difference = (q_plus - q_base) / delta
    feats = (
        observed_feature("two_qubit_gate_count", "workload", int(m), "integer", unit="count",
                         source_refs=(f"toy-workload-{i:05d}",), information_available_at=prediction_time),
        observed_feature("two_qubit_depth", "workload", int(math.ceil(m / 2)), "integer", unit="layers",
                         source_refs=(f"toy-workload-{i:05d}",), information_available_at=prediction_time),
        observed_feature("physical_qubit_count", "workload", 2, "integer", unit="qubits",
                         source_refs=(f"toy-workload-{i:05d}",), information_available_at=prediction_time),
        observed_feature("edge_reuse_count", "workload", int(m), "integer", unit="uses",
                         source_refs=(f"toy-workload-{i:05d}",), information_available_at=prediction_time),
        observed_feature("two_qubit_gate_error_mean", "calibration", float(p_hat), "float", unit="probability",
                         source_refs=(f"toy-calibration-{i:05d}",), event_timestamp=prediction_time,
                         information_available_at=prediction_time),
        observed_feature("readout_error_mean", "calibration", float(readout_hat), "float", unit="probability",
                         source_refs=(f"toy-calibration-{i:05d}",), event_timestamp=prediction_time,
                         information_available_at=prediction_time),
        observed_feature("calibration_age_seconds", "freshness", float(age_seconds), "float", unit="seconds",
                         source_refs=(f"toy-calibration-{i:05d}",), event_timestamp=prediction_time-timedelta(seconds=age_seconds),
                         information_available_at=prediction_time),
        observed_feature("parity_sensitivity_derivative", "sensitivity", float(m * (1 - 2*p_hat) ** max(0, m-1)),
                         "float", unit="probability_per_unit_p", source_refs=(f"toy-model-{i:05d}",),
                         information_available_at=prediction_time),
        observed_feature("parity_finite_difference_sensitivity", "sensitivity", float(finite_difference),
                         "float", unit="probability_per_unit_p", source_refs=(f"toy-model-{i:05d}",),
                         information_available_at=prediction_time),
        observed_feature("model_conditioned_predicted_parity_discrepancy", "sensitivity", float(predicted_q),
                         "float", unit="probability", source_refs=(f"toy-model-{i:05d}",),
                         information_available_at=prediction_time),
    )
    return FeatureVector(workload_id=f"toy-workload-{i:05d}", backend_name=BACKEND,
                         prediction_time=prediction_time, features=feats,
                         extractor_version="analytic-toy-study-1.0")


def build_probe_row(*, i: int, group: str, label: ReferenceLabel, family: str,
                    outcome: DiagnosticOutcome, partition: str, cost: CostVector) -> ProbeEpisode:
    return ProbeEpisode(
        episode_id=f"toy-episode-{i:05d}", group_id=group, workload_id=f"toy-workload-{i:05d}",
        workload_family=WORKLOAD_FAMILY, backend_name=BACKEND, noise_domain=NOISE_DOMAIN,
        probe_family=family, target_label=label, probe_outcome=outcome, cost=cost,
        in_domain=True, resource_coverage_sufficient=True, partition=partition,
        target_reference_id=f"toy-target-reference-{i:05d}",
        diagnostic_result_id=f"toy-{family}-{i:05d}",
    )


def generate_calibration_forecast_data(outdir: Path, seed: int) -> dict[str, Any]:
    rng = np.random.default_rng(seed + 77)
    snapshots: list[CalibrationSnapshot] = []
    values: list[float] = []
    n = 90
    interval = 1800
    for j in range(n):
        event = BASE_TIME + timedelta(seconds=j * interval)
        # A known synthetic gradual trend plus observation noise; no backend data are used.
        val = 0.003 + j * 0.000025 + float(rng.normal(0, 0.00018))
        values.append(val)
        retrieved = event + timedelta(seconds=5)
        provenance = EvidenceProvenance(
            origin=EvidenceOrigin.SIMULATION,
            source_system="qshield_analytic_toy_calibration_generator",
            source_record_id=f"toy-cal-snapshot-{j:04d}",
            collected_at=retrieved,
            package_versions=(ProvenanceEntry(key="generator", value="analytic-toy-1.0"),),
        )
        snapshots.append(CalibrationSnapshot(
            snapshot_id=f"toy-cal-snapshot-{j:04d}", backend_name=BACKEND,
            backend_version=BACKEND_VERSION, property_name="two_qubit_gate_error",
            resource_id="coupler:0-1", value=val, unit="probability",
            property_timestamp=event, snapshot_timestamp=event + timedelta(seconds=2),
            retrieved_at=retrieved, missing_status="OBSERVED", provenance=provenance,
        ))
    path = outdir / "calibration_snapshots.jsonl"
    path.write_text("".join(x.model_dump_json() + "\n" for x in snapshots), encoding="utf-8")
    errors: dict[str, list[tuple[float, float]]] = {"persistence": [], "rolling_mean": [], "linear_trend": []}
    for target_idx in range(25, n):
        prediction_time = snapshots[target_idx - 1].retrieved_at
        target_time = snapshots[target_idx].property_timestamp
        assert target_time is not None
        horizon = (target_time - prediction_time).total_seconds()
        forecasts = forecast_property(
            snapshots, backend_name=BACKEND, resource_id="coupler:0-1",
            property_name="two_qubit_gate_error", prediction_time=prediction_time,
            horizon_seconds=horizon, rolling_window=5,
        )
        actual = values[target_idx]
        for forecast in forecasts:
            if forecast.value is not None:
                errors[forecast.method].append((actual, forecast.value))
    report = {method: summarize_forecast_errors(rows) for method, rows in errors.items()}
    report["provenance"] = "SYNTHETIC_ANALYTIC_TREND_NOT_BACKEND_CALIBRATION"
    report["future_targets_evaluated"] = n - 25
    (outdir / "calibration_forecast_metrics.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", default="artifacts/reports/validation/analytic_toy")
    parser.add_argument("--episodes", type=int, default=N_EPISODES)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--bootstrap-repetitions", type=int, default=500)
    args = parser.parse_args()
    if args.episodes < 1000:
        raise SystemExit("Use at least 1000 episodes to retain meaningful chronological partitions.")
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    package_names = ("numpy", "scipy", "pandas", "scikit-learn", "pydantic", "PyYAML",
                     "qiskit", "qiskit-aer", "streamlit")
    package_versions = {}
    for package in package_names:
        try:
            package_versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            package_versions[package] = "NOT_INSTALLED"
    environment_record = {
        "python": platform.python_version(), "platform": platform.platform(),
        "packages": package_versions,
        "qiskit_importable": importlib.util.find_spec("qiskit") is not None,
        "qiskit_aer_importable": importlib.util.find_spec("qiskit_aer") is not None,
        "streamlit_importable": importlib.util.find_spec("streamlit") is not None,
        "network_install_attempt": "Exact pinned Qiskit/Aer extras attempted in isolated venv; package index DNS resolution failed; no pin substitution.",
    }
    (outdir / "environment.json").write_text(json.dumps(environment_record, indent=2) + "\n", encoding="utf-8")
    rng = np.random.default_rng(args.seed)
    target_rad = binary_weissman_radius(TARGET_SHOTS, ALPHA)
    probe_rad = binary_weissman_radius(PROBE_SHOTS, ALPHA)
    risk_examples: list[RiskExample] = []
    truth_rows: list[dict[str, Any]] = []
    all_probe_rows: list[ProbeEpisode] = []
    raw_labels: list[ReferenceLabel] = []
    raw_timestamps: list[datetime] = []

    for i in range(args.episodes):
        timestamp = BASE_TIME + timedelta(minutes=i)
        # DGP: independent opportunity error probability and circuit opportunity count.
        p_true = float(np.exp(rng.uniform(np.log(0.0005), np.log(0.03))))
        m = int(rng.integers(1, 81))
        p_hat = float(np.clip(p_true + rng.normal(0, 0.0018), 0.00005, 0.08))
        readout_hat = float(np.clip(rng.normal(0.012, 0.002), 0.002, 0.03))
        age = float(rng.uniform(20, 7200))
        q_target = parity_error_probability(p_true, m)
        target_errors = int(rng.binomial(TARGET_SHOTS, q_target))
        label, empirical_tvd, lower, upper, _ = label_binary_discrepancy(
            target_errors, TARGET_SHOTS, EPSILON, ALPHA)
        vector = build_feature_vector(i, timestamp, m, p_hat, age, readout_hat)
        raw_labels.append(label)
        raw_timestamps.append(timestamp)
        group = f"toy-group-{i:05d}"  # one independent synthetic episode per group
        truth_rows.append({
            "episode_id": f"toy-episode-{i:05d}", "group_id": group,
            "timestamp": timestamp.isoformat(), "backend_name": BACKEND,
            "backend_version": BACKEND_VERSION, "workload_family": WORKLOAD_FAMILY,
            "noise_domain": NOISE_DOMAIN, "noise_mechanism": "iid_binary_parity_opportunity",
            "p_true_hidden": p_true, "p_calibration_estimate_feature": p_hat,
            "parity_opportunities_m": m, "underlying_discrepancy_D_star": q_target,
            "target_shots": TARGET_SHOTS, "target_error_counts": target_errors,
            "empirical_tvd_D_hat": empirical_tvd, "weissman_lower": lower,
            "weissman_upper": upper, "epsilon": EPSILON, "label": label.value,
            "measurement_interval_radius": target_rad,
            "feature_vector": json.loads(vector.to_json()),
            "evidence_class": "SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL",
        })
        if label in (ReferenceLabel.DEGRADED, ReferenceLabel.WITHIN_TOLERANCE):
            risk_examples.append(RiskExample.from_reference(
                episode_id=f"toy-episode-{i:05d}", group_id=group,
                workload_family=WORKLOAD_FAMILY, feature_vector=vector, label=label,
                backend_version=BACKEND_VERSION, measurement_uncertainty=target_rad,
            ))

        # Analytic diagnostic proxies only. Neither is a compiled quantum circuit.
        q_bell_proxy = p_true  # one local opportunity; not an actual Bell ZZ/XX probe
        q_structure_proxy = q_target  # depth-matched parity accumulation; not Qiskit transpilation
        bell_errors = int(rng.binomial(PROBE_SHOTS, q_bell_proxy))
        structure_errors = int(rng.binomial(PROBE_SHOTS, q_structure_proxy))
        bell_label = label_binary_discrepancy(bell_errors, PROBE_SHOTS, EPSILON, ALPHA)[0]
        structure_label = label_binary_discrepancy(structure_errors, PROBE_SHOTS, EPSILON, ALPHA)[0]
        bell_outcome = {
            ReferenceLabel.DEGRADED: DiagnosticOutcome.ANOMALY,
            ReferenceLabel.WITHIN_TOLERANCE: DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE,
            ReferenceLabel.INDETERMINATE: DiagnosticOutcome.INCONCLUSIVE,
        }[bell_label]
        structure_outcome = {
            ReferenceLabel.DEGRADED: DiagnosticOutcome.ANOMALY,
            ReferenceLabel.WITHIN_TOLERANCE: DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE,
            ReferenceLabel.INDETERMINATE: DiagnosticOutcome.INCONCLUSIVE,
        }[structure_label]
        partition = "qualification"  # replaced after chronological splitting below
        bell_cost = CostVector(diagnostic_shots=PROBE_SHOTS, probe_circuits=1, jobs=1,
                               execution_seconds=None, queue_seconds=None)
        structure_cost = CostVector(diagnostic_shots=PROBE_SHOTS, probe_circuits=1, jobs=1,
                                    execution_seconds=None, queue_seconds=None)
        bell_row = build_probe_row(i=i, group=group, label=label, family="bell_local_parity_proxy",
                                  outcome=bell_outcome, partition=partition, cost=bell_cost)
        structure_row = build_probe_row(i=i, group=group, label=label, family="structure_parity_proxy",
                                       outcome=structure_outcome, partition=partition, cost=structure_cost)
        all_probe_rows.extend((bell_row, structure_row))

    data_path = outdir / "analytic_parity_episodes.jsonl"
    canonical_jsonl = "".join(json.dumps(x, sort_keys=True, separators=(",", ":")) + "\n" for x in truth_rows)
    data_path.write_text(canonical_jsonl, encoding="utf-8")
    (outdir / "risk_training_examples.jsonl").write_text(
        "".join(row.model_dump_json() + "\n" for row in risk_examples), encoding="utf-8")
    (outdir / "data_generation_record.json").write_text(json.dumps({
        "study_id": "QSHIELD-ANALYTIC-TOY-PHASE7-10-001", "seed": args.seed,
        "episode_count": args.episodes, "independent_group_definition": "one episode per group_id",
        "epsilon": EPSILON, "alpha": ALPHA, "target_shots": TARGET_SHOTS,
        "probe_shots": PROBE_SHOTS, "weissman_target_radius": target_rad,
        "weissman_probe_radius": probe_rad,
        "dgp": "q_m=[1-(1-2p)^m]/2 with p log-uniform in [0.0005,0.03] and m integer uniform in [1,80]",
        "feature_note": "p_true_hidden is never included in model features; only noisy p_hat and model-conditioned derived features are exposed.",
        "label_method": "Weissman K=2 confidence interval; DEGRADED if lower>epsilon; WITHIN_TOLERANCE if upper<=epsilon; otherwise INDETERMINATE.",
        "diagnostic_proxy_warning": "bell_local_parity_proxy is a one-opportunity proxy, NOT a Bell ZZ/XX circuit; structure_parity_proxy is analytic parity-depth matching, NOT a Qiskit transpiled probe.",
        "hardware_evidence": False, "qiskit_aer_executed": False,
    }, indent=2) + "\n", encoding="utf-8")

    # Four-way chronological split is performed using only definite reference labels.
    split = chronological_four_way_split(tuple(risk_examples))
    all_splits = {"train": split.train, "calibration": split.calibration,
                  "validation": split.validation, "test": split.test}
    qualification_groups = {x.group_id for x in (*split.train, *split.calibration)}
    validation_groups = {x.group_id for x in split.validation}
    final_test_groups = {x.group_id for x in split.test}
    # Crucial: qualification uses train+calibration only. Validation is excluded from
    # probe qualification and H3. H3 consumes only the locked final-test partition.
    qualification_rows = {"bell_local_parity_proxy": [], "structure_parity_proxy": []}
    final_probe_rows: list[ProbeEpisode] = []
    for row in all_probe_rows:
        if row.group_id in qualification_groups:
            fixed = row.model_copy(update={"partition": "qualification"})
            if fixed.target_label in (ReferenceLabel.DEGRADED, ReferenceLabel.WITHIN_TOLERANCE):
                qualification_rows[fixed.probe_family].append(fixed)
        elif row.group_id in validation_groups:
            continue
        elif row.group_id in final_test_groups:
            final_probe_rows.append(row.model_copy(update={"partition": "final_test"}))
    split_manifest = {
        "method": "chronological_grouped_four_way",
        "group_ids": {k: sorted({x.group_id for x in v}) for k, v in all_splits.items()},
        "boundaries": {k: list(v) for k, v in split.group_boundaries.items()},
        "qualification_uses": ["train", "calibration"],
        "qualification_excludes": ["validation", "test"],
        "H3_uses": ["final_test_only"],
    }
    (outdir / "split_manifest.json").write_text(json.dumps(split_manifest, indent=2) + "\n", encoding="utf-8")
    (outdir / "probe_episode_records.jsonl").write_text(
        "".join(row.model_dump_json() + "\n" for row in all_probe_rows), encoding="utf-8")

    qualifications = {}
    for family, rows in qualification_rows.items():
        record = qualify_probe(tuple(rows), qualification_id=f"toy-qualification-{family}",
                               minimum_sensitivity=0.85, minimum_specificity=0.90,
                               maximum_inconclusive_rate=0.15, minimum_coverage=0.95,
                               minimum_independent_groups=50)
        qualifications[family] = record
    (outdir / "synthetic_probe_qualification.json").write_text(
        json.dumps({k: v.model_dump(mode="json") for k, v in qualifications.items()}, indent=2) + "\n", encoding="utf-8")

    # Phase 7: four H1 model families; all transforms fit on train only, calibrators on calibration only.
    models = train_h1_model_set(split.train, split.calibration, seed=args.seed, bootstrap_models=0)
    # Add a small grouped bootstrap ensemble only to the full model used for uncertainty reporting.
    models["full_workload_aware"] = train_risk_model(
        split.train, split.calibration,
        families=("workload", "calibration", "freshness", "sensitivity"),
        model_kind="logistic", seed=args.seed, bootstrap_models=3,
    )
    h1 = evaluate_h1_models(models, split.test)
    random_forest = train_risk_model(
        split.train, split.calibration,
        families=("workload", "calibration", "freshness", "sensitivity"),
        model_kind="random_forest", seed=args.seed, bootstrap_models=0,
    )
    h1["random_forest_candidate"] = evaluate_risk_model(random_forest, split.test)
    h1_deltas = {}
    for comparison in ("age_only", "calibration_only", "basic_workload_aware"):
        h1_deltas[f"full_minus_{comparison}_auprc"] = paired_group_bootstrap_delta(
            models["full_workload_aware"], models[comparison], split.test,
            metric="auprc", repetitions=args.bootstrap_repetitions, seed=args.seed + 3,
        )
    h1_report = {
        "evidence_class": "SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL",
        "partition_counts": {k: len(v) for k, v in all_splits.items()},
        "group_boundaries": {k: list(v) for k, v in split.group_boundaries.items()},
        "models": h1, "paired_group_bootstrap_deltas": h1_deltas,
        "model_cards": {**{k: {"model_version": m.model_version, "model_kind": m.model_kind,
                             "train_episode_count": m.train_episode_count,
                             "calibration_episode_count": m.calibration_episode_count,
                             "features": list(m.transform.feature_names),
                             "calibration_status": m.calibration_status,
                             "uncertainty_bootstrap_count": len(m.bootstrap_parameters)}
                         for k, m in models.items()},
                         "random_forest_candidate": {"model_version": random_forest.model_version,
                                                     "model_kind": random_forest.model_kind,
                                                     "train_episode_count": random_forest.train_episode_count,
                                                     "calibration_episode_count": random_forest.calibration_episode_count,
                                                     "features": list(random_forest.transform.feature_names),
                                                     "calibration_status": random_forest.calibration_status,
                                                     "uncertainty_tree_count": len(random_forest.forest_trees)}},
        "warning": "Metrics quantify recovery of this declared analytic DGP only; they are not QPU or Aer results.",
    }
    (outdir / "h1_synthetic_risk_model_report.json").write_text(json.dumps(h1_report, indent=2) + "\n", encoding="utf-8")
    (outdir / "risk_model_full.json").write_text(json.dumps(models["full_workload_aware"].to_dict(), indent=2) + "\n", encoding="utf-8")
    (outdir / "risk_model_random_forest.json").write_text(json.dumps(random_forest.to_dict(), indent=2) + "\n", encoding="utf-8")

    # Build H2 policy episodes using the same prequalified analytic structure proxy.
    selected_family = "structure_parity_proxy"
    selected_qualification = qualifications[selected_family]
    if selected_qualification.status != "QUALIFIED":
        raise RuntimeError(f"synthetic structure proxy did not meet qualification criteria: {selected_qualification.status}")
    probe_lookup: dict[int, dict[str, ProbeEpisode]] = {}
    for row in all_probe_rows:
        probe_lookup.setdefault(int(row.episode_id.rsplit("-", 1)[1]), {})[row.probe_family] = row
    # Predict H1 outputs for policy partitions using final trained models, but labels stay external.
    policy_by_partition: dict[str, tuple[PolicyEpisode, ...]] = {}
    for part_name in ("validation", "test"):
        policy_rows = []
        for example in all_splits[part_name]:
            idx = int(example.episode_id.rsplit("-", 1)[1])
            full_prediction = models["full_workload_aware"].predict(
                example.feature_vector, workload_family=example.workload_family,
                backend_version=example.backend_version,
                measurement_uncertainty=example.measurement_uncertainty,
            )
            calibration_prediction = models["calibration_only"].predict(
                example.feature_vector, workload_family=example.workload_family,
                backend_version=example.backend_version,
                measurement_uncertainty=example.measurement_uncertainty,
            )
            if full_prediction["p_bad"] is None or calibration_prediction["p_bad"] is None:
                raise RuntimeError("unexpected unsupported model prediction in known synthetic training domain")
            age = float(example.feature_vector.family_values("freshness")["calibration_age_seconds"])
            age_score = min(1.0, age / 7200.0)
            proxy = probe_lookup[idx][selected_family]
            policy_rows.append(PolicyEpisode(
                episode_id=example.episode_id, group_id=example.group_id,
                timestamp=example.timestamp, target_degraded=bool(example.label),
                p_bad_full=float(full_prediction["p_bad"]),
                p_bad_calibration=float(calibration_prediction["p_bad"]),
                age_score=age_score,
                diagnostic_outcomes={selected_family: proxy.probe_outcome},
                diagnostic_costs={selected_family: proxy.cost},
                diagnostic_qualification_status={selected_family: selected_qualification.status},
                diagnostic_domain_supported={selected_family: True},
            ))
        policy_by_partition[part_name] = tuple(policy_rows)

    h2 = compare_b1_to_b5(policy_by_partition["validation"], policy_by_partition["test"],
                          diagnostic_family=selected_family, target_recall=0.90, confidence_level=0.95)
    (outdir / "h2_synthetic_policy_report.json").write_text(json.dumps({
        "evidence_class": "SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL",
        "report": h2,
        "warning": "Any shot-saving result is only for the declared proxy cost model; it does not validate an executable probe portfolio.",
    }, indent=2) + "\n", encoding="utf-8")

    # H3: paired analytic proxy outcomes on final-test episodes only. This is not a real Bell/structure test.
    h3 = compare_h3_paired_probe_episodes(tuple(final_probe_rows), repetitions=args.bootstrap_repetitions,
                                          seed=args.seed + 11)
    (outdir / "h3_synthetic_probe_proxy_comparison.json").write_text(json.dumps({
        "evidence_class": "SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL",
        "comparison": h3,
        "warning": "The Bell-labelled object is a local single-opportunity parity proxy, not an actual |Phi+> ZZ/XX circuit. The structure-labelled object is an analytic depth-matched parity proxy, not a transpiled structure-matched probe. This does not satisfy the Phase 8 physical diagnostic gate or empirical H3 claim.",
    }, indent=2) + "\n", encoding="utf-8")

    # Phase 10 Sentinel: simulation_all audits every final-test episode and its independent label.
    b5_threshold = select_threshold(policy_by_partition["validation"], target_recall=0.90,
                                    diagnostic_family=selected_family, score_name="full")
    candidates = []
    for row in policy_by_partition["test"]:
        escalate = bool(b5_threshold.feasible and b5_threshold.threshold is not None and row.p_bad_full >= b5_threshold.threshold)
        candidates.append(SentinelCandidate(
            episode_id=row.episode_id, group_id=row.group_id,
            policy_would_escalate=escalate, policy_bypassed=not escalate,
            reference_label=1 if row.target_degraded else 0,
        ))
    sentinel = run_sentinel_audit(candidates, mode="simulation_all", seed=args.seed + 21)
    (outdir / "sentinel_synthetic_audit.json").write_text(json.dumps({
        "evidence_class": "SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL",
        "planned_candidates": sentinel.planned_candidates,
        "audited_candidates": sentinel.audited_candidates,
        "metrics": sentinel.metrics,
        "caveats": sentinel.caveats,
        "policy_threshold_feasible": b5_threshold.feasible,
        "policy_threshold": b5_threshold.threshold,
        "warning": "Simulation-all auditing uses generator-known toy labels; it is not independent physical audit evidence.",
    }, indent=2) + "\n", encoding="utf-8")

    # Separate OOD behavior check: unseen backend must be explicitly unsupported.
    sample_vector = split.test[0].feature_vector
    full_model = models["full_workload_aware"]
    unseen_backend = full_model.predict(
        sample_vector.model_copy(update={"backend_name": "UNSEEN_TOY_BACKEND"}),
        workload_family=WORKLOAD_FAMILY, backend_version="unseen-version")
    unseen_family = full_model.predict(
        sample_vector, workload_family="unseen_workload_family", backend_version=BACKEND_VERSION)
    changed_features = tuple(
        feature.model_copy(update={"value": 10_000}) if feature.name == "two_qubit_gate_count" else feature
        for feature in sample_vector.features
    )
    out_of_range = full_model.predict(
        sample_vector.model_copy(update={"features": changed_features}),
        workload_family=WORKLOAD_FAMILY, backend_version=BACKEND_VERSION)
    sparse_vector = sample_vector.model_copy(update={"features": sample_vector.features[:2]})
    excessive_missingness = full_model.predict(
        sparse_vector, workload_family=WORKLOAD_FAMILY, backend_version=BACKEND_VERSION)
    domain_checks = {
        "unseen_backend": {k: unseen_backend.get(k) for k in ("p_bad", "domain_status", "caveats")},
        "unseen_workload_family": {k: unseen_family.get(k) for k in ("p_bad", "domain_status", "caveats")},
        "out_of_training_feature_range": {k: out_of_range.get(k) for k in ("p_bad", "domain_status", "caveats")},
        "excessive_missingness": {k: excessive_missingness.get(k) for k in ("p_bad", "domain_status", "caveats")},
    }
    (outdir / "domain_support_checks.json").write_text(json.dumps(domain_checks, indent=2) + "\n", encoding="utf-8")

    forecast_report = generate_calibration_forecast_data(outdir, args.seed)
    label_counts = {x.value: sum(1 for y in raw_labels if y == x) for x in ReferenceLabel}
    final = {
        "study_id": "QSHIELD-ANALYTIC-TOY-PHASE7-10-001",
        "evidence_class": "SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL",
        "seed": args.seed, "episode_count": args.episodes,
        "definite_risk_examples": len(risk_examples), "reference_label_counts": label_counts,
        "epsilon": EPSILON, "alpha": ALPHA,
        "target_shots": TARGET_SHOTS, "probe_shots": PROBE_SHOTS,
        "qualification_status": {k: v.status for k,v in qualifications.items()},
        "h1": {k: v.get("metrics") for k,v in h1.items() if isinstance(v, dict)},
        "h2": {k: {"passes_target": v.get("passes_target"),
                    "observed_end_to_end_recall": v.get("observed_end_to_end_recall"),
                    "recall_lower_bound": v.get("recall_lower_bound"),
                    "shot_saving": v.get("shot_saving"),
                    "threshold": v.get("threshold")}
               for k,v in h2["baselines"].items()},
        "h3_status": h3.get("status"),
        "h3_paired_degraded_episodes": h3.get("degraded_pair_count"),
        "sentinel": sentinel.metrics,
        "domain_support_checks": domain_checks,
        "calibration_forecasting": forecast_report,
        "simulator": "analytic Bernoulli/parity Monte Carlo; not Qiskit/Aer",
        "hardware_verified": False, "qiskit_aer_executed": False,
        "split_manifest": "split_manifest.json",
        "seed_schedule": {"dgp": args.seed, "H1_bootstrap": args.seed + 3,
                           "H3_bootstrap": args.seed + 11, "Sentinel": args.seed + 21,
                           "calibration_forecast": args.seed + 77},
        "research_gate": "OPEN — synthetic feasibility only; physical probe qualification, real independent data, Aer and hardware remain outstanding",
    }
    (outdir / "SUMMARY.json").write_text(json.dumps(final, indent=2) + "\n", encoding="utf-8")
    (outdir / "SUMMARY.md").write_text(render_summary(final), encoding="utf-8")
    print(json.dumps({
        "summary": str(outdir / "SUMMARY.json"),
        "risk_examples": len(risk_examples),
        "labels": label_counts,
        "probe_qualification": final["qualification_status"],
        "h1_metrics": final["h1"],
        "h2": final["h2"],
        "h3_status": h3.get("status"),
        "sentinel_screening_recall": sentinel.metrics.get("weighted_screening_recall"),
        "ood_domain_status": unseen_backend["domain_status"],
    }, indent=2))
    return 0


def render_summary(result: dict[str, Any]) -> str:
    lines = [
        "# Q-SHIELD 2.1 — Analytic Toy Feasibility Study",
        "",
        "> **Evidence class: SYNTHETIC ANALYTIC MONTE CARLO.** This is not Qiskit/Aer, not a compiled quantum circuit, and not hardware evidence.",
        "",
        f"Study ID: `{result['study_id']}`  ",
        f"Seed: `{result['seed']}`  ",
        f"Episodes generated: `{result['episode_count']}`  ",
        f"Definite labelled episodes: `{result['definite_risk_examples']}`  ",
        "",
        "## DGP and measurement protocol",
        "",
        "The toy process uses the blueprint parity-accumulation relation `q_m = [1 - (1 - 2p)^m] / 2`, with hidden `p` log-uniform in [0.0005, 0.03] and opportunity count `m` uniform on integers 1–80. The workload model receives a noisy calibration estimate `p_hat`; hidden `p` is never a feature.",
        "",
        f"Target discrepancy threshold `epsilon={result['epsilon']}`; target/probe binary counts each use `{result['target_shots']}` shots, with a K=2 Weissman radius and alpha `{result['alpha']}`. Indeterminate references are excluded from binary model training.",
        "",
        "## Key results",
        "",
        "### H1 risk model",
        "",
        "| Feature configuration | AUROC | AUPRC | Brier |",
        "|---|---:|---:|---:|",
    ]
    for name in ("age_only", "calibration_only", "basic_workload_aware", "full_workload_aware"):
        met = result["h1"].get(name) or {}
        lines.append(f"| {name} | {fmt(met.get('auroc'))} | {fmt(met.get('auprc'))} | {fmt(met.get('brier'))} |")
    lines += ["", "All model transformations were fitted on chronological train groups; Platt calibration used the separate calibration partition. Confidence deltas are group bootstraps over the final-test groups.", "", "### H2 policy", "", "| Baseline | Recall | One-sided lower bound | Pass 90%? | Shot saving |", "|---|---:|---:|---|---:|"]
    for key, row in result["h2"].items():
        lines.append(f"| {key} | {fmt(row.get('observed_end_to_end_recall'))} | {fmt(row.get('recall_lower_bound'))} | {row.get('passes_target')} | {fmt(row.get('shot_saving'))} |")
    lines += ["", "### Probe proxy results", "", f"Qualification statuses: `{json.dumps(result['qualification_status'], sort_keys=True)}`  ", f"H3 proxy comparison status: `{result['h3_status']}` on `{result['h3_paired_degraded_episodes']}` paired degraded final-test cases.", "", "**Important:** The Bell-labelled local one-opportunity proxy is not a Bell ZZ/XX circuit. The structure-labelled depth-matched parity proxy is not a transpiled structure-matched circuit. These are mathematical stress-test abstractions only.", "", "### Sentinel and domain checks", "", f"Simulation-all audit screening recall: `{fmt(result['sentinel'].get('weighted_screening_recall'))}`. This uses generator-known labels, not independent hardware audit outcomes.", f"Domain support checks: `{json.dumps(result['domain_support_checks'], sort_keys=True)}`.", "", "### Calibration forecasting", "", "Synthetic future-snapshot forecasting MAE/RMSE is in `calibration_forecast_metrics.json`. It measures the declared synthetic trend only.", "", "## Gate decision", "", "**Research gate remains OPEN.** This study exercises the Phase 7–10 model/policy interfaces under an artificial parity-error DGP. It does not satisfy Phase 8 actual circuit qualification, Phase 10 independent project-dataset validation, Phase 11 hardware validation, or the blueprint requirement for controlled Qiskit/Aer experiments.", ""]
    return "\n".join(lines)


def fmt(value: Any) -> str:
    return "—" if value is None else f"{float(value):.4f}"


if __name__ == "__main__":
    raise SystemExit(main())
