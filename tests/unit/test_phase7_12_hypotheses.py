from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
import subprocess
import sys

import pytest

from qshield.contracts.models import CostVector, DiagnosticOutcome, ReferenceLabel
from qshield.evaluation.holdouts import domain_holdout_manifest
from qshield.evaluation.hypotheses import compare_h3_paired_probe_episodes, train_h1_model_set, evaluate_h1_models
from qshield.evaluation.sentinel import audit_sample_size_for_positive_groups
from qshield.features.schema import FeatureVector, observed_feature
from qshield.models.risk import RiskExample, chronological_four_way_split
from qshield.qualification.core import ProbeEpisode


def _risk_rows(n=120):
    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = []
    for i in range(n):
        stamp = base + timedelta(days=i)
        label = i % 2
        features = (
            observed_feature("workload.two_qubit_gate_count", "workload", (i % 7) + 4 * label,
                             "integer", information_available_at=stamp),
            observed_feature("calibration.edge_error", "calibration", 0.01 + 0.02 * label,
                             "float", information_available_at=stamp),
            observed_feature("freshness.snapshot_age_seconds", "freshness", float(i % 4),
                             "float", unit="seconds", information_available_at=stamp),
            observed_feature("sensitivity.depolarizing_slope", "sensitivity", 0.1 + 0.3 * label,
                             "float", information_available_at=stamp),
        )
        vector = FeatureVector(workload_id=f"w{i}", backend_name="backend-A", prediction_time=stamp,
                               features=features)
        rows.append(RiskExample(episode_id=f"e{i}", group_id=f"g{i}", workload_family="linear", backend_version="v1",
                                timestamp=stamp, label=label, feature_vector=vector,
                                measurement_uncertainty=0.02))
    return tuple(rows)


def test_h1_feature_family_comparison_fits_and_tests_common_chronological_rows():
    split = chronological_four_way_split(_risk_rows())
    models = train_h1_model_set(split.train, split.calibration, seed=3)
    report = evaluate_h1_models(models, split.test)
    assert set(models) == {"age_only", "calibration_only", "basic_workload_aware", "full_workload_aware"}
    assert all(report[name]["n"] == len(split.test) for name in models)
    assert report["comparison_basis"].startswith("Same final-test")


def test_h3_uses_paired_final_test_records_and_empirical_outcomes():
    rows = []
    for i in range(30):
        label = ReferenceLabel.DEGRADED if i < 20 else ReferenceLabel.WITHIN_TOLERANCE
        for family, outcome in (
            ("bell_zz_xx", DiagnosticOutcome.ANOMALY if i < 10 else DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE),
            ("structure_matched_mirror", DiagnosticOutcome.ANOMALY if i < 18 else DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE),
        ):
            rows.append(ProbeEpisode(
                episode_id=f"ep-{i}", group_id=f"group-{i}", workload_id=f"w-{i}",
                workload_family="linear", backend_name="backend-A", noise_domain="depolarizing",
                probe_family=family, target_label=label, probe_outcome=outcome,
                cost=CostVector(diagnostic_shots=100, probe_circuits=1, jobs=1),
                target_reference_id=f"ref-{i}", diagnostic_result_id=f"diag-{i}-{family}",
                partition="final_test",
            ))
    result = compare_h3_paired_probe_episodes(tuple(rows), repetitions=100, seed=11)
    assert result["status"] == "PAIRED_HELD_OUT_COMPARISON"
    assert result["degraded_pair_count"] == 20
    assert result["bell_sensitivity"] == pytest.approx(0.5)
    assert result["structure_sensitivity"] == pytest.approx(0.9)
    assert result["delta_structure_minus_bell"] == pytest.approx(0.4)
    assert result["bootstrap_unit"] == "group_id"


def test_h3_rejects_qualification_rows_from_final_comparison():
    row = ProbeEpisode(
        episode_id="e", group_id="g", workload_id="w", workload_family="linear",
        backend_name="b", noise_domain="n", probe_family="bell", target_label=ReferenceLabel.DEGRADED,
        probe_outcome=DiagnosticOutcome.ANOMALY,
        cost=CostVector(diagnostic_shots=100, probe_circuits=1, jobs=1),
        target_reference_id="r", diagnostic_result_id="d", partition="qualification")
    with pytest.raises(ValueError, match="final_test"):
        compare_h3_paired_probe_episodes((row,))


def test_sentinel_positive_group_feasibility_planning_matches_blueprint_example():
    assert audit_sample_size_for_positive_groups(0.10, required_positive_groups=29) == 379


def test_domain_holdout_is_deterministic_and_keeps_test_values_separate():
    rows = [
        {"episode_id": "a", "noise": "known", "timestamp": "2026-01-01"},
        {"episode_id": "b", "noise": "held", "timestamp": "2026-01-02"},
    ]
    manifest = domain_holdout_manifest(rows, holdout_field="noise", heldout_values={"held"})
    assert [r["episode_id"] for r in manifest["train"]] == ["a"]
    assert [r["episode_id"] for r in manifest["test"]] == ["b"]


def test_phase7_12_cli_entry_points_expose_help():
    root = Path(__file__).resolve().parents[2]
    scripts = sorted((root / "experiments" / "phase7_12").glob("*.py"))
    assert len(scripts) >= 7
    for script in scripts:
        env = os.environ.copy()
        source_path = str(root / "src")
        env["PYTHONPATH"] = os.pathsep.join(
            item for item in (source_path, env.get("PYTHONPATH", "")) if item
        )
        completed = subprocess.run(
            [sys.executable, str(script), "--help"], cwd=root, env=env,
            capture_output=True, text=True, check=False,
        )
        assert completed.returncode == 0, f"{script.name}: {completed.stderr}"
