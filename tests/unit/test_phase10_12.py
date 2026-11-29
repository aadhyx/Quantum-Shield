from datetime import datetime,timezone,timedelta
from concurrent.futures import ThreadPoolExecutor
import json
import pytest
from qshield.evaluation.sentinel import SentinelCandidate,run_sentinel_audit
from qshield.backend.hardware import HardwareAuthorization,HardwareBudget
from qshield.reporting.evidence import EvidenceReport


def test_sentinel_simulation_audits_all_and_hardware_uses_declared_weights():
    rows=tuple(SentinelCandidate(episode_id=f"e{i}",group_id=f"g{i}",policy_would_escalate=i%2==0,
        policy_bypassed=i%2==1,reference_label=i%2) for i in range(80))
    sim=run_sentinel_audit(rows,mode="simulation_all")
    assert sim.audited_candidates==80
    hw=run_sentinel_audit(rows,mode="hardware_random_audit",bypassed_audit_rate=.5,escalated_audit_rate=1,seed=7)
    assert 0 < hw.audited_candidates < 80
    assert all(o.inclusion_probability in (.5,1) for o in hw.observations)
    assert "weighted_screening_recall" in hw.metrics


def test_hardware_budget_requires_explicit_approval_and_enforces_limits():
    now=datetime.now(timezone.utc)
    auth=HardwareAuthorization(authorization_id="a",approved=False,approved_by="review",backend_name="b",
        maximum_jobs=2,maximum_total_shots=100,expires_at=now+timedelta(hours=1),budget_reference="budget-1")
    budget=HardwareBudget(auth)
    with pytest.raises(PermissionError,match="explicit approval"):
        budget.authorize_submission(backend_name="b",shots=50,now=now)
    good=auth.model_copy(update={"approved":True})
    budget=HardwareBudget(good)
    budget.authorize_submission(backend_name="b",shots=80,now=now)
    with pytest.raises(PermissionError,match="shot budget"):
        budget.authorize_submission(backend_name="b",shots=30,now=now)


def test_evidence_report_json_csv_roundtrip():
    report=EvidenceReport(evidence_class="synthetic_simulation",caveats=("synthetic only",),risk_assessment={"p_bad":.4})
    restored=EvidenceReport.from_json(report.to_json())
    assert restored.evidence_class=="synthetic_simulation"
    assert "risk_assessment" in report.to_csv()


def test_hardware_budget_reservation_is_atomic_under_concurrent_calls():
    now = datetime.now(timezone.utc)
    auth = HardwareAuthorization(authorization_id="concurrent", approved=True, approved_by="review",
        backend_name="b", maximum_jobs=1, maximum_total_shots=100,
        expires_at=now + timedelta(hours=1), budget_reference="reviewed-budget")
    budget = HardwareBudget(auth)
    def reserve(_):
        try:
            budget.authorize_submission(backend_name="b", shots=100, now=now)
            return "reserved"
        except PermissionError:
            return "rejected"
    with ThreadPoolExecutor(max_workers=12) as pool:
        outcomes = list(pool.map(reserve, range(12)))
    assert outcomes.count("reserved") == 1
    assert budget.jobs_used == 1
    assert budget.shots_used == 100


def test_persistent_hardware_budget_survives_instances_and_enforces_limits(tmp_path):
    from datetime import datetime, timedelta, timezone
    import pytest
    from qshield.backend.hardware import HardwareAuthorization, HardwareBudget

    now = datetime.now(timezone.utc)
    auth = HardwareAuthorization(
        authorization_id="persistent-budget-1", approved=True, approved_by="reviewer",
        backend_name="ibm_test_backend", maximum_jobs=2, maximum_total_shots=100,
        expires_at=now + timedelta(hours=1), budget_reference="approved-ledger-ref",
    )
    ledger = tmp_path / "private" / "hardware-budget.sqlite3"
    first = HardwareBudget(auth, ledger_path=ledger)
    first.authorize_submission(backend_name=auth.backend_name, shots=40, now=now)

    # A newly created object (simulating a new process) sees the first reservation.
    second = HardwareBudget(auth, ledger_path=ledger)
    assert second.jobs_used == 1
    assert second.shots_used == 40
    second.authorize_submission(backend_name=auth.backend_name, shots=50, now=now)
    assert first.jobs_used == 2
    assert first.shots_used == 90
    with pytest.raises(PermissionError, match="job budget"):
        HardwareBudget(auth, ledger_path=ledger).authorize_submission(
            backend_name=auth.backend_name, shots=1, now=now
        )


def test_persistent_hardware_budget_rejects_reused_authorization_id_with_changed_terms(tmp_path):
    from datetime import datetime, timedelta, timezone
    import pytest
    from qshield.backend.hardware import HardwareAuthorization, HardwareBudget

    now = datetime.now(timezone.utc)
    base = dict(
        authorization_id="persistent-budget-fingerprint", approved=True, approved_by="reviewer",
        backend_name="ibm_test_backend", maximum_jobs=2, maximum_total_shots=100,
        expires_at=now + timedelta(hours=1), budget_reference="approved-ledger-ref",
    )
    ledger = tmp_path / "hardware-budget.sqlite3"
    HardwareBudget(HardwareAuthorization(**base), ledger_path=ledger)
    changed = dict(base, maximum_total_shots=1000)
    with pytest.raises(PermissionError, match="different approval terms"):
        HardwareBudget(HardwareAuthorization(**changed), ledger_path=ledger)


def test_persistent_hardware_budget_serializes_reservations_across_instances(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from datetime import datetime, timedelta, timezone
    from qshield.backend.hardware import HardwareAuthorization, HardwareBudget

    now = datetime.now(timezone.utc)
    auth = HardwareAuthorization(
        authorization_id="persistent-concurrent-budget", approved=True, approved_by="reviewer",
        backend_name="ibm_test_backend", maximum_jobs=1, maximum_total_shots=100,
        expires_at=now + timedelta(hours=1), budget_reference="approved-ledger-concurrent",
    )
    ledger = tmp_path / "hardware-budget.sqlite3"
    budgets = [HardwareBudget(auth, ledger_path=ledger) for _ in range(8)]

    def reserve(item):
        try:
            item.authorize_submission(backend_name=auth.backend_name, shots=100, now=now)
            return "reserved"
        except PermissionError:
            return "rejected"

    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(reserve, budgets))
    assert outcomes.count("reserved") == 1
    assert outcomes.count("rejected") == 7
    assert HardwareBudget(auth, ledger_path=ledger).jobs_used == 1
    assert HardwareBudget(auth, ledger_path=ledger).shots_used == 100
