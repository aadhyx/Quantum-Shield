from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from qshield.calibration.ibm_runtime import IBMBackendCalibrationAdapter
from qshield.calibration.collector import normalize_calibration_payload
from qshield.contracts import EvidenceOrigin, MissingStatus


class FakeCouplingMap:
    def get_edges(self):
        return [(0, 1), (1, 2)]


class FakeBackendProperties:
    last_update_date = datetime(2026, 11, 29, 10, 0, tzinfo=timezone.utc)
    qubits = [
        [SimpleNamespace(name="T1", value=120e-6, unit="s", date=last_update_date)],
        [SimpleNamespace(name="T2", value=90e-6, unit="s", date=last_update_date)],
    ]
    gates = [SimpleNamespace(
        gate="cx", name="cx0_1", qubits=[0, 1],
        parameters=[SimpleNamespace(name="gate_error", value=0.012, unit="", date=last_update_date),
                    SimpleNamespace(name="gate_length", value=350, unit="ns", date=None)],
    )]
    general = [SimpleNamespace(name="backend_metric", value=0.7, unit="score", date=last_update_date)]


class FakeBackend:
    name = "ibm_fake"
    backend_version = "1.2.3"
    num_qubits = 3
    operation_names = {"cx", "ecr", "rz", "sx"}
    coupling_map = FakeCouplingMap()

    def __init__(self):
        self.refresh_calls = []

    def properties(self, *, refresh):
        self.refresh_calls.append(refresh)
        return FakeBackendProperties()


def test_ibm_properties_adapter_preserves_resource_ids_units_and_timestamps():
    backend = FakeBackend()
    payload = IBMBackendCalibrationAdapter(backend, refresh=True).fetch_calibration()
    assert backend.refresh_calls == [True]
    assert payload["backend_name"] == "ibm_fake"
    assert payload["backend_version"] == "1.2.3"
    assert payload["backend_metadata"]["coupling_edges"] == [[0, 1], [1, 2]]
    assert any(p["resource_id"] == "qubit:0" and p["property_name"] == "T1" for p in payload["properties"])
    cx = [p for p in payload["properties"] if p["property_name"] == "gate_error:cx"][0]
    assert cx["resource_id"] == "edge:0-1"
    assert cx["value"] == 0.012
    assert cx["property_timestamp"] == "2026-11-29T10:00:00+00:00"


def test_ibm_adapter_output_normalizes_to_hardware_calibration_records():
    payload = IBMBackendCalibrationAdapter(FakeBackend()).fetch_calibration()
    records = normalize_calibration_payload(payload, origin=EvidenceOrigin.HARDWARE)
    assert records
    assert all(record.provenance.origin == EvidenceOrigin.HARDWARE for record in records)
    assert all(record.backend_name == "ibm_fake" for record in records)
    assert next(r for r in records if r.property_name == "gate_error:cx").resource_id == "edge:0-1"


def test_ibm_adapter_keeps_provider_missing_value_missing():
    class MissingProperties:
        last_update_date = datetime(2026, 11, 29, 10, 0, tzinfo=timezone.utc)
        qubits = [[SimpleNamespace(name="readout_error", value=None, unit="", date=None)]]
        gates = []
        general = []

    class MissingBackend(FakeBackend):
        def properties(self, *, refresh):
            return MissingProperties()

    payload = IBMBackendCalibrationAdapter(MissingBackend()).fetch_calibration()
    record = normalize_calibration_payload(payload, origin=EvidenceOrigin.HARDWARE)[0]
    assert record.value is None
    assert record.missing_status == MissingStatus.NOT_EXPOSED


def test_naive_provider_timestamp_is_rejected():
    class NaiveProperties:
        last_update_date = datetime(2026, 11, 29, 10, 0)
        qubits = []
        gates = []
        general = []

    class NaiveBackend(FakeBackend):
        def properties(self, *, refresh):
            return NaiveProperties()

    with pytest.raises(ValueError, match="timezone-aware"):
        IBMBackendCalibrationAdapter(NaiveBackend()).fetch_calibration()


def test_ibm_calibration_resource_keys_join_to_actual_workload_edges(now, provenance):
    from qshield.calibration.temporal import calibration_asof_join
    from qshield.contracts import EdgeUse, WorkloadRecord

    workload = WorkloadRecord(
        workload_id="w-ibm", source_circuit_ref="source", transpiled_circuit_ref="compiled",
        backend_name="ibm_fake", physical_qubits=(0, 1),
        edges=(EdgeUse(qubit_a=0, qubit_b=1, occurrences=1),),
        depth=2, two_qubit_depth=1, two_qubit_gate_count=1,
        created_at=now, provenance=provenance,
    )
    payload = IBMBackendCalibrationAdapter(FakeBackend()).fetch_calibration()
    prediction_time = datetime(2026, 11, 29, 11, 0, tzinfo=timezone.utc)
    records = normalize_calibration_payload(
        payload, retrieved_at=prediction_time, origin=EvidenceOrigin.HARDWARE
    )
    joined = calibration_asof_join("ibm_fake", workload, records, prediction_time)
    selected = {(item.property_name, item.resource_id) for item in joined.selected_records}
    assert ("T1", "qubit:0") in selected
    assert ("gate_error:cx", "edge:0-1") in selected
    assert all(item.backend_name == "ibm_fake" for item in joined.selected_records)
