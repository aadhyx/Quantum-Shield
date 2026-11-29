from datetime import timedelta
import json

import pytest
from pydantic import ValidationError

from qshield.contracts.models import (
    CalibrationSnapshot, EdgeUse, ExecutionTiming, MissingStatus, OperationRecord, WorkloadRecord,
)
from qshield.features.calibration import extract_calibration_features
from qshield.features.freshness import extract_freshness_features
from qshield.features.pipeline import build_feature_vector
from qshield.features.schema import FeatureValue, FeatureVector
from qshield.features.workload import extract_workload_features, workload_record_from_snapshot
from qshield.calibration.collector import normalize_calibration_payload
from qshield.simulation.noise import NoiseMechanism, make_profile
from qshield.simulation.sensitivity import run_sensitivity_sweep, verify_exact_replay
from qshield.features.sensitivity import sensitivity_result_to_features


def _workload(now, provenance):
    return WorkloadRecord(
        workload_id="w6",
        source_circuit_ref="sha256:source",
        transpiled_circuit_ref="sha256:transpiled",
        backend_name="backend-a",
        backend_version="v1",
        target_fingerprint=None,
        instruction_set=("h", "cx", "measure"),
        physical_qubits=(4, 5),
        edges=(EdgeUse(qubit_a=4, qubit_b=5, occurrences=1),),
        ordered_operations=(
            OperationRecord(operation_index=0, instruction="h", physical_qubits=(4,)),
            OperationRecord(operation_index=1, instruction="cx", physical_qubits=(4, 5)),
            OperationRecord(operation_index=2, instruction="measure", physical_qubits=(5,)),
        ),
        layout=((0, 4), (1, 5)),
        depth=3,
        two_qubit_depth=1,
        two_qubit_gate_count=1,
        measurement_map=((5, 1), (4, 0)),
        scheduled_duration_seconds=None,
        transpiler_seed=123,
        created_at=now - timedelta(minutes=1),
        provenance=provenance,
    )


def test_workload_features_derive_from_physical_operations_and_preserve_measurement_order(now, provenance):
    workload = _workload(now, provenance)
    features = {item.name: item for item in extract_workload_features(workload, now + timedelta(seconds=1))}
    assert features["workload.physical_qubits"].value == [4, 5]
    assert features["workload.physical_layout_virtual_to_physical"].value == [[0, 4], [1, 5]]
    assert features["workload.gate_count.cx"].value == 1
    assert features["workload.two_qubit_gate_fraction"].value == pytest.approx(1 / 3)
    assert features["workload.measurement_map_physical_qubit_to_classical_bit"].value == [[5, 1], [4, 0]]
    assert features["workload.parallelism"].status == "UNSUPPORTED"
    assert features["workload.scheduled_duration_seconds"].status == "MISSING"
    assert features["workload.logical_qubit_count"].status == "UNSUPPORTED"


def test_workload_features_reject_future_workload_or_availability(now, provenance):
    workload = _workload(now + timedelta(hours=1), provenance)
    with pytest.raises(ValueError, match="not fully available"):
        extract_workload_features(workload, now)


def test_workload_operation_order_must_be_valid(now, provenance):
    workload = _workload(now, provenance).model_copy(update={
        "ordered_operations": tuple(reversed(_workload(now, provenance).ordered_operations))
    })
    with pytest.raises(ValueError, match="unique increasing"):
        extract_workload_features(workload, now + timedelta(seconds=1))


def test_snapshot_adapter_maps_final_layout_and_transpiled_edge_usage(now, provenance):
    from types import SimpleNamespace

    snapshot = SimpleNamespace(
        workload_id="w-snapshot", source_circuit_sha256="src", transpiled_circuit_sha256="compiled",
        backend_name="backend-a", backend_version="v1", physical_qubits=(4, 5),
        edges=((4, 5),), edge_usage={"4-5": 1},
        ordered_operations=({"ordinal": 0, "name": "cx", "physical_qargs": [4, 5], "parameters": []},),
        depth=1, two_qubit_depth=1, operation_counts={"cx": 1}, measurement_map=((5, 0),),
        target_instructions=("cx",), transpiler_seed=9,
        layout={"initial": [[0, 4], [1, 5]], "final": [[0, 5], [1, 4]]},
        duration_seconds=None,
    )
    record = workload_record_from_snapshot(snapshot, created_at=now, provenance=provenance)
    assert record.layout == ((0, 5), (1, 4))
    assert record.ordered_operations[0].physical_qubits == (4, 5)
    assert record.edges[0].occurrences == 1


def test_snapshot_adapter_rejects_unrepresentable_zero_qarg_operation(now, provenance):
    from types import SimpleNamespace

    snapshot = SimpleNamespace(
        workload_id="w", source_circuit_sha256="src", transpiled_circuit_sha256="compiled",
        backend_name="b", physical_qubits=(), edges=(), edge_usage={},
        ordered_operations=({"ordinal": 0, "name": "global_phase", "physical_qargs": [], "parameters": []},),
        depth=1, two_qubit_depth=0, operation_counts={}, measurement_map=(), target_instructions=(),
        transpiler_seed=1, layout={"final": None}, duration_seconds=None,
    )
    with pytest.raises(ValueError, match="no physical qargs"):
        workload_record_from_snapshot(snapshot, created_at=now, provenance=provenance)


def _calibration(now, value=100.0, resource="qubit:4", backend="backend-a", status="OBSERVED", offset=0):
    payload = {
        "backend_name": backend,
        "snapshot_timestamp": (now - timedelta(seconds=30 + offset)).isoformat(),
        "properties": [{
            "property_name": "T1", "resource_id": resource,
            "value": value if status == "OBSERVED" else None,
            "unit": "us",
            "missing_status": status if status != "OBSERVED" else "OBSERVED",
            "property_timestamp": (now - timedelta(seconds=40 + offset)).isoformat(),
        }],
    }
    return normalize_calibration_payload(payload, retrieved_at=now - timedelta(seconds=20 + offset))


def test_calibration_features_exclude_future_wrong_backend_and_unused_resource(now, provenance):
    workload = _workload(now, provenance)
    rows = []
    rows += list(_calibration(now, 100.0))
    rows += list(_calibration(now, 200.0, resource="qubit:8"))
    rows += list(_calibration(now, 300.0, backend="backend-b"))
    future = list(_calibration(now, 400.0))
    future = [row.model_copy(update={"retrieved_at": now + timedelta(minutes=5)}) for row in future]
    rows += future
    features = extract_calibration_features(workload, rows, now + timedelta(seconds=1))
    names = {item.name for item in features}
    assert "calibration.qubit:4.T1.latest_value" in names
    assert not any("qubit:8" in name for name in names)
    assert not any("backend-b" in name for name in names)
    assert not any("excluded_future" in name for name in names)
    assert next(item for item in features if item.name.endswith("T1.latest_value")).value == 100.0


def test_calibration_missingness_not_encoded_as_zero(now, provenance):
    workload = _workload(now, provenance)
    missing = _calibration(now, resource="qubit:4", status="NOT_EXPOSED")
    features = extract_calibration_features(workload, missing, now + timedelta(seconds=1))
    latest = next(item for item in features if item.name.endswith("T1.latest_value"))
    assert latest.value is None
    assert latest.status == "MISSING"
    assert "NOT_EXPOSED" in latest.missing_reason


def test_calibration_history_variance_requires_two_observed_values(now, provenance):
    workload = _workload(now, provenance)
    rows = [*_calibration(now, 100.0, offset=20), *_calibration(now, 120.0, offset=10)]
    features = extract_calibration_features(workload, rows, now + timedelta(seconds=1))
    variance = next(item for item in features if item.name.endswith("T1.rolling_variance"))
    assert variance.status == "OBSERVED"
    assert variance.value > 0


def test_prediction_and_execution_freshness_are_not_conflated(now, provenance):
    workload = _workload(now, provenance)
    calibration = _calibration(now, 100.0)
    prediction = now + timedelta(seconds=10)
    timing = ExecutionTiming(
        job_id="job-future", backend_name="backend-a",
        submitted_at=now + timedelta(seconds=20),
        execution_started_at=now + timedelta(seconds=40),
        completed_at=now + timedelta(seconds=60), shots=1024, source_system="fixture",
    )
    features = extract_freshness_features(
        workload, calibration, prediction,
        execution_timing=timing,
        execution_timing_available_at=now + timedelta(seconds=70),
    )
    by_name = {item.name: item for item in features}
    assert by_name["freshness.delta_prediction_seconds"].value == pytest.approx(40.0)
    assert by_name["freshness.delta_execution_seconds"].status == "NOT_AVAILABLE_AT_PREDICTION"
    assert by_name["freshness.queue_latency_seconds"].value is None
    assert all(item.event_timestamp is None or item.event_timestamp <= prediction for item in features)


def test_execution_freshness_only_appears_when_record_and_events_are_available(now, provenance):
    workload = _workload(now, provenance)
    calibration = _calibration(now, 100.0)
    prediction = now + timedelta(minutes=2)
    timing = ExecutionTiming(
        job_id="job-done", backend_name="backend-a",
        submitted_at=now + timedelta(seconds=10),
        execution_started_at=now + timedelta(seconds=30),
        completed_at=now + timedelta(seconds=50), shots=1024, source_system="fixture",
    )
    features = extract_freshness_features(
        workload, calibration, prediction,
        execution_timing=timing, execution_timing_available_at=now + timedelta(seconds=55),
    )
    by_name = {item.name: item for item in features}
    snapshot_time = calibration[0].snapshot_timestamp
    assert by_name["freshness.delta_execution_seconds"].value == pytest.approx(
        (timing.execution_started_at - snapshot_time).total_seconds()
    )
    assert by_name["freshness.queue_latency_seconds"].value == pytest.approx(20.0)
    assert by_name["freshness.execution_duration_seconds"].value == pytest.approx(20.0)


def test_pipeline_roundtrip_and_label_separation(now, provenance):
    workload = _workload(now, provenance)
    vector = build_feature_vector(workload, prediction_time=now + timedelta(seconds=1))
    restored = FeatureVector.from_json(vector.to_json())
    assert restored == vector
    assert restored.fingerprint == vector.fingerprint
    with pytest.raises(ValidationError):
        FeatureVector.model_validate({**vector.model_dump(), "reference_label": "DEGRADED"})


def test_feature_schema_rejects_future_information_and_bad_missingness(now):
    with pytest.raises(ValidationError, match="unavailable at prediction_time"):
        FeatureVector(
            workload_id="w", backend_name="b", prediction_time=now,
            features=(FeatureValue(
                name="workload.depth", family="workload", value=2, data_type="integer",
                information_available_at=now + timedelta(seconds=1),
            ),),
        )
    with pytest.raises(ValidationError, match="non-observed features must not carry a value"):
        FeatureValue(
            name="calibration.T1", family="calibration", value=0.0, data_type="float",
            status="MISSING", missing_reason="not observed",
        )


class DeterministicNoiseRunner:
    def run(self, circuit, *, profile, shots, seed_simulator):
        if profile.mechanism == NoiseMechanism.NONE:
            p = 0.0
        elif profile.mechanism == NoiseMechanism.DEPOLARIZING:
            p = float(profile.parameters["p"])
        elif profile.mechanism == NoiseMechanism.READOUT:
            p = float(profile.parameters["readout_p01"])
        else:
            raise NotImplementedError(f"test runner does not implement {profile.mechanism.value}")
        n1 = int(round((0.5 - min(0.49, p)) * shots))
        return {"counts": {"00": n1, "11": shots - n1}, "shots": shots,
                "seed_simulator": seed_simulator, "simulator": "deterministic-test-runner"}


def test_sensitivity_sweep_is_paired_reproducible_and_retains_response_curve():
    profile = make_profile(NoiseMechanism.DEPOLARIZING, profile_id="sens", p=0.02)
    kwargs = dict(
        workload_id="w-sens", target_circuit="target", probe_circuit="probe",
        profile=profile, parameter="p", deltas=(0.01, 0.02), shots=1000, replicates=3, root_seed=19,
    )
    first = run_sensitivity_sweep(runner=DeterministicNoiseRunner(), **kwargs)
    second = run_sensitivity_sweep(runner=DeterministicNoiseRunner(), **kwargs)
    assert first["status"] == "SUPPORTED"
    assert len(first["response_curve"]) == 3
    assert len(first["observations"]) == 9
    assert first["sensitivity_curve"][0]["mean"] == pytest.approx(1.0)
    assert verify_exact_replay(first, second)
    assert all(item["paired_episode"]["paired_noise_instance"] for item in first["observations"])
    assert all(item["paired_episode"]["evidence_class"] == "synthetic_simulator" for item in first["observations"])


def test_sensitivity_mechanisms_remain_separate():
    runner = DeterministicNoiseRunner()
    depol = make_profile(NoiseMechanism.DEPOLARIZING, profile_id="d", p=0.02)
    readout = make_profile(NoiseMechanism.READOUT, profile_id="r", readout_p01=0.02, readout_p10=0.03)
    common = dict(workload_id="w", target_circuit="t", probe_circuit="p", shots=100, replicates=2, root_seed=2)
    depol_result = run_sensitivity_sweep(runner=runner, profile=depol, parameter="p", deltas=[0.01], **common)
    readout_result = run_sensitivity_sweep(runner=runner, profile=readout, parameter="readout_p01", deltas=[0.01], **common)
    assert depol_result["mechanism"] != readout_result["mechanism"]
    assert depol_result["sweep_id"] != readout_result["sweep_id"]


def test_sensitivity_features_require_sweep_available_before_prediction(now):
    result = {
        "status": "SUPPORTED", "evidence_class": "synthetic_simulator", "sweep_id": "s1",
        "mechanism": "N1_DEPOLARIZING", "parameter": "p", "config_fingerprint": "cfg",
        "replay_fingerprint": "rp", "sensitivity_curve": [{"delta": 0.1, "mean": 0.3,
          "standard_deviation": 0.1, "standard_error": 0.05}], "observations": [],
    }
    with pytest.raises(ValueError, match="not available"):
        sensitivity_result_to_features(result, prediction_time=now, information_available_at=now + timedelta(seconds=1))
    features = sensitivity_result_to_features(result, prediction_time=now, information_available_at=now)
    assert features[0].family == "sensitivity"
    assert features[0].name.startswith("sensitivity.N1_DEPOLARIZING.p")
