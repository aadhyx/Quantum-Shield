import pytest
from pydantic import ValidationError

from qshield.contracts import (
    CalibrationSnapshot, CostVector, DecisionReport, DiagnosticQualification,
    DiagnosticResult, MetricInterval, OutcomeCount, ReferenceExecution,
    RiskAssessment, WorkloadRecord,
)
from qshield.contracts.models import (
    DiagnosticOutcome, EvidenceOrigin, MissingStatus, PostDiagnosticStatus,
    QualificationStatus, ReferenceLabel, RiskDomainStatus,
)


def test_calibration_snapshot_valid_and_immutable(now, provenance):
    record = CalibrationSnapshot(
        snapshot_id="snap-001", backend_name="simulator", backend_version="0.18.4",
        property_name="readout_error", resource_id="qubit:0", value=0.012,
        unit="probability", property_timestamp=now, snapshot_timestamp=now,
        retrieved_at=now, provenance=provenance,
    )
    assert record.schema_version == "1.0.0"
    with pytest.raises(ValidationError):
        record.value = 0.1


def test_missing_calibration_is_not_encoded_as_zero(now, provenance):
    with pytest.raises(ValidationError):
        CalibrationSnapshot(
            snapshot_id="snap-002", backend_name="sim", property_name="T1",
            resource_id="qubit:0", value=0.0, snapshot_timestamp=now,
            retrieved_at=now, missing_status=MissingStatus.NOT_EXPOSED,
            provenance=provenance,
        )
    record = CalibrationSnapshot(
        snapshot_id="snap-003", backend_name="sim", property_name="T1",
        resource_id="qubit:0", value=None, snapshot_timestamp=now,
        retrieved_at=now, missing_status=MissingStatus.NOT_EXPOSED,
        provenance=provenance,
    )
    assert record.value is None


def test_naive_timestamps_rejected(now, provenance):
    from datetime import datetime
    with pytest.raises(ValidationError):
        CalibrationSnapshot(
            snapshot_id="snap-naive", backend_name="sim", property_name="T1",
            resource_id="q0", snapshot_timestamp=datetime(2026, 11, 28),
            retrieved_at=now, missing_status=MissingStatus.NOT_EXPOSED,
            provenance=provenance,
        )


def test_workload_record_accepts_tuple_graph_and_ops(now, provenance):
    from qshield.contracts.models import EdgeUse, OperationRecord
    workload = WorkloadRecord(
        workload_id="W001", source_circuit_ref="sha256:source",
        transpiled_circuit_ref="sha256:compiled", backend_name="fake_backend",
        physical_qubits=(4, 5, 6), edges=(EdgeUse(qubit_a=4, qubit_b=5, occurrences=2),),
        ordered_operations=(OperationRecord(operation_index=0, instruction="cx", physical_qubits=(4, 5)),),
        depth=3, two_qubit_depth=1, two_qubit_gate_count=2,
        created_at=now, provenance=provenance,
    )
    assert workload.edges[0].occurrences == 2


def test_workload_rejects_two_qubit_count_without_edge_evidence(now, provenance):
    with pytest.raises(ValidationError):
        WorkloadRecord(
            workload_id="Wbad", source_circuit_ref="s", transpiled_circuit_ref="t",
            backend_name="b", depth=2, two_qubit_depth=1, two_qubit_gate_count=1,
            created_at=now, provenance=provenance,
        )


def test_metric_interval_rejects_inverted_bounds():
    with pytest.raises(ValidationError):
        MetricInterval(lower=0.8, upper=0.2, method="fixture")


def test_reference_execution_counts_match_shots(now, provenance):
    sim_provenance = provenance.model_copy(update={"origin": EvidenceOrigin.SIMULATION})
    record = ReferenceExecution(
        episode_id="E1", workload_id="W1", execution_environment=EvidenceOrigin.SIMULATION,
        backend_or_simulator="AerSimulator", shots=100,
        counts=(OutcomeCount(outcome="00", count=52), OutcomeCount(outcome="11", count=48)),
        label_status=ReferenceLabel.NOT_EVALUATED, provenance=sim_provenance,
    )
    assert record.shots == 100
    with pytest.raises(ValidationError):
        ReferenceExecution(
            episode_id="E2", workload_id="W1", execution_environment=EvidenceOrigin.SIMULATION,
            backend_or_simulator="AerSimulator", shots=100,
            counts=(OutcomeCount(outcome="00", count=51),), provenance=sim_provenance,
        )


def test_synthetic_ground_truth_cannot_be_attached_to_hardware(now, provenance):
    hardware_provenance = provenance.model_copy(update={"origin": EvidenceOrigin.HARDWARE})
    with pytest.raises(ValidationError):
        ReferenceExecution(
            episode_id="E3", workload_id="W1", execution_environment=EvidenceOrigin.HARDWARE,
            backend_or_simulator="ibm_backend", shots=0,
            synthetic_ground_truth_tvd=0.1, provenance=hardware_provenance,
        )


def test_risk_assessment_probability_is_bounded(now, provenance):
    with pytest.raises(ValidationError):
        RiskAssessment(
            assessment_id="A1", workload_id="W1", prediction_time=now, p_bad=1.2,
            measurement_uncertainty=0.1, model_uncertainty=0.1,
            domain_status=RiskDomainStatus.SUPPORTED, model_version="baseline-0",
            input_evidence_ids=("snap-1",), provenance=provenance,
        )


def test_qualified_diagnostic_requires_operating_characteristics(now, provenance):
    with pytest.raises(ValidationError):
        DiagnosticQualification(
            qualification_id="Q1", probe_family="bell_pair", supported_workload_domain=("bell",),
            exact_transpiled_probe_ref="sha256:probe", resource_coverage=1.0,
            cost_vector=CostVector(diagnostic_shots=8192, probe_circuits=2, jobs=2),
            validation_episode_count=30, status=QualificationStatus.QUALIFIED,
            provenance=provenance,
        )


def test_qualified_diagnostic_valid_when_metrics_present(now, provenance):
    qualified = DiagnosticQualification(
        qualification_id="Q2", probe_family="bell_pair", supported_workload_domain=("bell",),
        exact_transpiled_probe_ref="sha256:probe", resource_coverage=1.0,
        sensitivity=0.9, specificity=0.95, inconclusive_rate=0.02,
        cost_vector=CostVector(diagnostic_shots=8192, probe_circuits=2, jobs=2),
        validation_episode_count=50, status=QualificationStatus.QUALIFIED,
        validated_at=now, provenance=provenance,
    )
    assert qualified.status == QualificationStatus.QUALIFIED


def test_diagnostic_result_count_integrity(now, provenance):
    with pytest.raises(ValidationError):
        DiagnosticResult(
            probe_id="P1", episode_id="E1", transpiled_circuit_ref="sha256:x",
            shots=10, counts=(OutcomeCount(outcome="00", count=9),),
            outcome_status=DiagnosticOutcome.INCONCLUSIVE, evidence_scope=("pair",),
            provenance=provenance,
        )


def test_decision_report_cannot_claim_evidence_if_not_run(now, provenance):
    with pytest.raises(ValidationError):
        DecisionReport(
            report_id="D1", assessment_id="A1", selected_action="proceed",
            action_reason="fixture", diagnostic_result_ids=("R1",),
            cost_vector=CostVector(diagnostic_shots=0, probe_circuits=0, jobs=0),
            post_test_status=PostDiagnosticStatus.NOT_RUN, policy_version="policy-0",
            decided_at=now, provenance=provenance,
        )


def test_risk_assessment_valid_round_trip(now, provenance):
    record = RiskAssessment(
        assessment_id="A-valid", workload_id="W1", prediction_time=now,
        p_bad=0.23, measurement_uncertainty=0.04, model_uncertainty=0.08,
        domain_status=RiskDomainStatus.SUPPORTED, model_version="logreg-0.1",
        input_evidence_ids=("snap-1", "workload-1"), provenance=provenance,
    )
    restored = RiskAssessment.model_validate_json(record.model_dump_json())
    assert restored == record


def test_diagnostic_result_valid_round_trip(now, provenance):
    record = DiagnosticResult(
        probe_id="P-valid", episode_id="E1", qualification_id="Q1",
        physical_operands=(4, 5), transpiled_circuit_ref="sha256:probe",
        measurement_bases=("ZZ", "XX"), shots=20,
        counts=(OutcomeCount(outcome="00", count=10), OutcomeCount(outcome="11", count=10)),
        outcome_status=DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE,
        evidence_scope=("physical_pair:4-5",), provenance=provenance,
    )
    restored = DiagnosticResult.model_validate_json(record.model_dump_json())
    assert restored == record


def test_decision_report_valid_not_run_state(now, provenance):
    report = DecisionReport(
        report_id="D-valid", assessment_id="A1", selected_action="PROCEED_WITHOUT_PROBE",
        action_reason="No qualified diagnostic selected by this fixture decision.",
        qualification_ids_considered=("Q1",), diagnostic_result_ids=(), evidence_ids=("A1",),
        cost_vector=CostVector(diagnostic_shots=0, probe_circuits=0, jobs=0),
        post_test_status=PostDiagnosticStatus.NOT_RUN, policy_version="policy-0.1",
        decided_at=now, provenance=provenance,
    )
    assert report.post_test_status == PostDiagnosticStatus.NOT_RUN
