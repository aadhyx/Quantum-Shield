from datetime import timedelta

import pytest
from pydantic import ValidationError

from qshield.calibration.collector import collect_snapshot, normalize_calibration_payload
from qshield.calibration.temporal import calibration_asof_join
from qshield.contracts.models import (
    EdgeUse, EvidenceOrigin, ExecutionTiming, MissingStatus, WorkloadRecord,
)
from qshield.storage.calibration import load_calibration_jsonl


def payload(now):
    return {
        "backend_name": "fixture_backend", "backend_version": "v-test",
        "backend_updated_at": (now - timedelta(minutes=2)).isoformat(),
        "snapshot_timestamp": (now - timedelta(minutes=1)).isoformat(),
        "source_system": "fixture-provider", "source_record_id": "record-17",
        "properties": [
            {"property_name": "T1", "resource_id": "qubit:4", "value": 120.0,
             "unit": "us", "property_timestamp": (now - timedelta(minutes=3)).isoformat()},
            {"property_name": "readout_error", "resource_id": "qubit:4", "value": None,
             "missing_status": "NOT_EXPOSED", "unit": "probability"},
            {"property_name": "cx_error", "resource_id": "edge:4-5", "value": 0.021,
             "unit": "probability", "property_timestamp": (now - timedelta(minutes=2)).isoformat()},
        ],
    }


def workload(now, provenance):
    return WorkloadRecord(
        workload_id="w-phase3", source_circuit_ref="sha256:src", transpiled_circuit_ref="sha256:tr",
        backend_name="fixture_backend", physical_qubits=(4, 5), edges=(EdgeUse(qubit_a=4, qubit_b=5, occurrences=1),),
        depth=2, two_qubit_depth=1, two_qubit_gate_count=1, created_at=now, provenance=provenance,
    )


def test_normalization_preserves_missingness_and_timestamp_layers(now):
    records = normalize_calibration_payload(payload(now), retrieved_at=now)
    assert len(records) == 3
    assert records[0].property_timestamp < records[0].snapshot_timestamp < records[0].retrieved_at
    assert records[0].backend_updated_at is not None
    assert records[1].value is None
    assert records[1].missing_status == MissingStatus.NOT_EXPOSED
    assert records[0].provenance.origin == EvidenceOrigin.RECORDED_EXTERNAL


def test_missing_value_without_explicit_reason_is_not_silently_zero(now):
    bad = {"backend_name": "b", "properties": [{"property_name": "T1", "resource_id": "q0"}]}
    record = normalize_calibration_payload(bad, retrieved_at=now)[0]
    assert record.value is None
    assert record.missing_status == MissingStatus.NOT_EXPOSED


def test_asof_join_excludes_future_retrieval_and_future_property(now, provenance):
    base = payload(now)
    records = list(normalize_calibration_payload(base, retrieved_at=now - timedelta(seconds=10)))
    future_retrieved = normalize_calibration_payload(base, retrieved_at=now + timedelta(seconds=10))
    future_property_payload = payload(now)
    future_property_payload["properties"] = future_property_payload["properties"][:1]
    future_property_payload["properties"][0]["property_timestamp"] = (now + timedelta(hours=1)).isoformat()
    future_property = normalize_calibration_payload(future_property_payload, retrieved_at=now)
    bundle = calibration_asof_join("fixture_backend", workload(now, provenance),
                                   [*records, *future_retrieved, *future_property], now)
    assert bundle.excluded_future_count == 4
    assert len(bundle.selected_records) == 3
    assert {r.resource_id for r in bundle.selected_records} == {"qubit:4", "edge:4-5"}


def test_asof_join_filters_other_backend(now, provenance):
    record = normalize_calibration_payload(payload(now), retrieved_at=now)
    other_payload = payload(now)
    other_payload["backend_name"] = "different_backend"
    other = normalize_calibration_payload(other_payload, retrieved_at=now)
    bundle = calibration_asof_join("fixture_backend", workload(now, provenance), [*record, *other], now)
    assert bundle.excluded_wrong_backend_count == 3
    assert len(bundle.selected_records) == 3


def test_collector_persists_raw_and_normalized_and_roundtrips(tmp_path, now):
    class Adapter:
        def fetch_calibration(self):
            return payload(now)

    records = collect_snapshot(Adapter(), raw_dir=tmp_path / "raw", normalized_dir=tmp_path / "norm",
                               retrieved_at=now)
    raw_files = list((tmp_path / "raw").glob("*.json"))
    norm_files = list((tmp_path / "norm").glob("*.jsonl"))
    assert len(raw_files) == len(norm_files) == 1
    assert all(r.provenance.raw_payload_ref == str(raw_files[0]) for r in records)
    assert load_calibration_jsonl(norm_files[0]) == records


def test_execution_lifecycle_timestamps_are_separate_and_ordered(now):
    record = ExecutionTiming(job_id="job-1", backend_name="b", submitted_at=now,
        execution_started_at=now + timedelta(seconds=4), completed_at=now + timedelta(seconds=9),
        shots=1024, source_system="fixture")
    assert record.execution_started_at - record.submitted_at == timedelta(seconds=4)
    with pytest.raises(ValidationError):
        ExecutionTiming(job_id="job-2", backend_name="b", submitted_at=now,
            execution_started_at=now - timedelta(seconds=1), shots=1, source_system="fixture")
