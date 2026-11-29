from datetime import datetime,timezone
import pytest
from qshield.contracts.models import CostVector,DiagnosticOutcome,ReferenceLabel
from qshield.qualification.core import ProbeEpisode,qualify_probe,joint_detection_summary
from qshield.qualification.probes import compare_structure
from qshield.contracts.models import EdgeUse,WorkloadRecord,OperationRecord


def _episodes(n=24):
    rows=[]
    for i in range(n):
        positive=i<n//2
        rows.append(ProbeEpisode(episode_id=f"e{i}",group_id=f"g{i}",workload_id=f"w{i}",
            workload_family="linear",backend_name="b",noise_domain="depolarizing",probe_family="bell_zz_xx",
            target_label=ReferenceLabel.DEGRADED if positive else ReferenceLabel.WITHIN_TOLERANCE,
            probe_outcome=DiagnosticOutcome.ANOMALY if positive else DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE,
            cost=CostVector(diagnostic_shots=200,probe_circuits=2,jobs=2),target_reference_id=f"r{i}",
            diagnostic_result_id=f"d{i}",resource_coverage_sufficient=True))
    return tuple(rows)


def test_probe_qualification_is_paired_and_qualified_only_with_support():
    result=qualify_probe(_episodes(),qualification_id="q1",minimum_sensitivity=.5,
                         minimum_specificity=.5,minimum_coverage=.5,minimum_independent_groups=20)
    assert result.status=="QUALIFIED"
    assert result.sensitivity.estimate==1
    assert result.independent_group_count==24
    assert result.total_cost.diagnostic_shots==4800
    assert result.qualification_criteria["minimum_independent_groups"] == 20
    assert result.excluded_group_count == 0


def test_final_test_episode_cannot_be_used_to_qualify():
    rows=list(_episodes()); rows[0]=rows[0].model_copy(update={"partition":"final_test"})
    with pytest.raises(ValueError,match="final_test"):
        qualify_probe(tuple(rows),qualification_id="q")


def test_joint_probe_miss_dependence_is_empirical():
    rows=((DiagnosticOutcome.ANOMALY,DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE),
          (DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE,DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE))
    result=joint_detection_summary(rows)
    assert result["joint_any_detection_rate"]==.5
    assert result["all_probe_miss_rate"]==.5


def test_structure_similarity_is_candidate_only():
    # This test exercises only the similarity calculation; it cannot mark a probe qualified.
    now=datetime.now(timezone.utc)
    from qshield.contracts.models import EvidenceProvenance,EvidenceOrigin
    provenance=EvidenceProvenance(origin=EvidenceOrigin.ENGINEERING_FIXTURE,source_system="test",collected_at=now)
    def workload(wid,qs,edges):
        return WorkloadRecord(workload_id=wid,source_circuit_ref="src",transpiled_circuit_ref="compiled",backend_name="b",
            physical_qubits=tuple(qs),edges=tuple(EdgeUse(qubit_a=a,qubit_b=b,occurrences=n) for a,b,n in edges),
            ordered_operations=tuple(OperationRecord(operation_index=i,instruction="cx",physical_qubits=(a,b)) for i,(a,b,n) in enumerate(edges)),
            depth=len(edges),two_qubit_depth=len(edges),two_qubit_gate_count=sum(n for a,b,n in edges),created_at=now,provenance=provenance)
    a=workload("a",[0,1,2],[(0,1,1),(1,2,1)])
    b=workload("b",[0,1,2],[(0,1,1),(1,2,1)])
    assert compare_structure(a,b).edge_jaccard==1
    assert compare_structure(a,b).candidate_only


def test_resource_coverage_is_not_inferred_from_in_domain():
    rows = tuple(row.model_copy(update={"resource_coverage_sufficient": None}) for row in _episodes())
    # Every row is in-domain, but the actual resource-coverage assessment is absent.
    result = qualify_probe(rows, qualification_id="q-missing-coverage", minimum_sensitivity=.5,
                           minimum_specificity=.5, minimum_coverage=.5, minimum_independent_groups=20)
    assert result.resource_coverage.estimate == 0.0
    assert result.status == "NOT_QUALIFIED"
    assert any("resource-coverage assessments are missing" in item for item in result.caveats)


def test_resource_coverage_uses_independent_groups_and_missing_is_not_covered():
    rows = list(_episodes())
    # Two rows in one group still produce one group-level coverage result.
    rows[1] = rows[1].model_copy(update={"group_id": rows[0].group_id})
    rows[1] = rows[1].model_copy(update={"resource_coverage_sufficient": None})
    result = qualify_probe(tuple(rows), qualification_id="q-group-coverage", minimum_sensitivity=.5,
                           minimum_specificity=.5, minimum_coverage=.5, minimum_independent_groups=20)
    assert result.resource_coverage.denominator == 23
    assert result.resource_coverage.numerator == 22


def test_inconclusive_rate_is_group_level_and_unknown_cost_times_stay_unknown():
    rows = list(_episodes())
    # Add a second attempt in the first group with an inconclusive outcome.
    extra = rows[0].model_copy(update={
        "episode_id": "e0-retry",
        "diagnostic_result_id": "d0-retry",
        "probe_outcome": DiagnosticOutcome.INCONCLUSIVE,
        "cost": CostVector(diagnostic_shots=50, probe_circuits=1, jobs=1),
    })
    result = qualify_probe(tuple(rows + [extra]), qualification_id="q-retry", minimum_sensitivity=.5,
                           minimum_specificity=.5, minimum_coverage=.5, minimum_independent_groups=20)
    assert result.inconclusive_rate.denominator == 24
    assert result.inconclusive_rate.numerator == 1
    assert result.total_cost.execution_seconds is None
    assert result.total_cost.queue_seconds is None
