"""Dependency-independent integration across Phase 2/3/5 contracts and Phase 6."""

from datetime import timedelta

from qshield.calibration.collector import normalize_calibration_payload
from qshield.contracts.models import EdgeUse, OperationRecord, WorkloadRecord
from qshield.features.pipeline import build_feature_vector
from qshield.features.schema import FeatureVector
from qshield.simulation.noise import NoiseMechanism, make_profile
from qshield.simulation.sensitivity import run_sensitivity_sweep


class DeterministicRunner:
    def run(self, circuit, *, profile, shots, seed_simulator):
        p = 0.0 if profile.mechanism == NoiseMechanism.NONE else float(profile.parameters["p"])
        count_00 = int(round((0.5 - p) * shots))
        return {
            "counts": {"00": count_00, "11": shots - count_00},
            "shots": shots,
            "seed_simulator": seed_simulator,
            "simulator": "phase6-integration-fixture",
        }


def test_phase2_phase3_phase5_to_phase6_end_to_end(now, provenance):
    workload = WorkloadRecord(
        workload_id="integration-w6", source_circuit_ref="sha256:src", transpiled_circuit_ref="sha256:tr",
        backend_name="backend-i", backend_version="test-v", physical_qubits=(0, 1),
        edges=(EdgeUse(qubit_a=0, qubit_b=1, occurrences=1),),
        ordered_operations=(
            OperationRecord(operation_index=0, instruction="h", physical_qubits=(0,)),
            OperationRecord(operation_index=1, instruction="cx", physical_qubits=(0, 1)),
        ),
        layout=((0, 0), (1, 1)), depth=2, two_qubit_depth=1, two_qubit_gate_count=1,
        measurement_map=((0, 0), (1, 1)), created_at=now - timedelta(minutes=2),
        provenance=provenance,
    )
    calibration = normalize_calibration_payload({
        "backend_name": "backend-i",
        "snapshot_timestamp": (now - timedelta(minutes=1)).isoformat(),
        "properties": [
            {"property_name": "T1", "resource_id": "qubit:0", "value": 90.0, "unit": "us",
             "property_timestamp": (now - timedelta(minutes=2)).isoformat()},
            {"property_name": "cx_error", "resource_id": "edge:0-1", "value": 0.02,
             "unit": "probability", "property_timestamp": (now - timedelta(minutes=2)).isoformat()},
        ],
    }, retrieved_at=now - timedelta(seconds=30))

    profile = make_profile(NoiseMechanism.DEPOLARIZING, profile_id="phase6-integration", p=0.02)
    sweep = run_sensitivity_sweep(
        runner=DeterministicRunner(), workload_id=workload.workload_id,
        target_circuit="transpiled-target", probe_circuit="matched-probe", profile=profile,
        parameter="p", deltas=(0.01, 0.02), shots=256, replicates=2, root_seed=2026,
    )
    vector = build_feature_vector(
        workload,
        prediction_time=now,
        calibration_records=calibration,
        sensitivity_evidence=((sweep, now - timedelta(seconds=1)),),
    )
    restored = FeatureVector.from_json(vector.to_json())
    families = {item.family for item in restored.features}
    assert families == {"workload", "calibration", "freshness", "sensitivity"}
    assert restored.workload_id == "integration-w6"
    assert any(item.name.endswith("T1.latest_value") and item.value == 90.0 for item in restored.features)
    assert any(item.name.startswith("sensitivity.N1_DEPOLARIZING.p") for item in restored.features)
    assert all(
        item.information_available_at is None or item.information_available_at <= restored.prediction_time
        for item in restored.features
    )
    assert all(item.event_timestamp is None or item.event_timestamp <= restored.prediction_time for item in restored.features)
