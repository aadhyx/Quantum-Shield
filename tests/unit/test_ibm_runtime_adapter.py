from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from qshield.backend.ibm_runtime import (
    IBMRuntimeExecutionError,
    IBMRuntimeJobHandle,
    IBMRuntimeSamplerBackend,
    IBMRuntimeSubmissionError,
    IBMRuntimeUnavailableError,
)
from qshield.backend.hardware import HardwareAuthorization, HardwareBudget, submit_authorized


class FakeBits:
    def get_counts(self):
        return {"00": 5, "11": 7}


class FakeJob:
    def __init__(self):
        self.waited = False

    def job_id(self):
        return "job-123"

    def status(self):
        return SimpleNamespace(name="DONE")

    def result(self):
        self.waited = True
        return [SimpleNamespace(data=SimpleNamespace(meas=FakeBits()))]


class FakeSampler:
    def __init__(self, *, mode):
        self.mode = mode
        self.job = FakeJob()
        self.submission = None

    def run(self, pubs, *, shots):
        self.submission = (pubs, shots)
        return self.job


class FakeRegister:
    name = "meas"


class FakeCircuit:
    cregs = [FakeRegister()]


class FakeBackend:
    name = "ibm_test_backend"
    backend_version = "1.2.3"


class FakeService:
    def __init__(self):
        self.calls = []

    def backend(self, name):
        self.calls.append(name)
        return FakeBackend()


def test_resolves_only_explicit_backend_from_injected_authenticated_service():
    service = FakeService()
    adapter = IBMRuntimeSamplerBackend.backend_from_service(
        service, "ibm_test_backend", sampler_factory=FakeSampler
    )
    assert service.calls == ["ibm_test_backend"]
    assert adapter.name == "ibm_test_backend"


def test_sampler_job_preserves_counts_and_separate_lifecycle_fields():
    backend = FakeBackend()
    adapter = IBMRuntimeSamplerBackend(backend, sampler_factory=FakeSampler)
    handle = adapter.run(FakeCircuit(), shots=12)
    result = handle.result()
    assert result.backend_name == "ibm_test_backend"
    assert result.backend_version == "1.2.3"
    assert result.job_id == "job-123"
    assert result.status == "DONE"
    assert result.shots == 12
    assert result.counts_by_register == {"meas": {"00": 5, "11": 7}}
    assert result.execution_started_at is None
    assert result.metadata()["execution_environment"] == "hardware"
    assert result.metadata()["backend_version"] == "1.2.3"
    assert result.metadata()["register_semantics"].startswith("separate_classical_registers")


def test_authorized_hardware_budget_wraps_ibm_adapter_submission():
    now = datetime.now(timezone.utc)
    authorization = HardwareAuthorization(
        authorization_id="approved-1", approved=True, approved_by="team-review",
        backend_name="ibm_test_backend", maximum_jobs=1, maximum_total_shots=100,
        expires_at=now.replace(year=now.year + 1), budget_reference="budget-approved-1",
    )
    adapter = IBMRuntimeSamplerBackend(FakeBackend(), sampler_factory=FakeSampler)
    handle = submit_authorized(adapter, FakeCircuit(), shots=50,
                               budget=HardwareBudget(authorization), now=now)
    assert handle.job_id == "job-123"


def test_unavailable_optional_runtime_sdk_has_actionable_error(monkeypatch):
    adapter = IBMRuntimeSamplerBackend(FakeBackend())
    # Ensure this test is independent of the host's installed module set.
    import builtins
    real_import = builtins.__import__

    def blocked(name, *args, **kwargs):
        if name == "qiskit_ibm_runtime":
            raise ImportError("blocked by test")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", blocked)
    with pytest.raises(IBMRuntimeUnavailableError, match="pinned optional hardware extra"):
        adapter.run(FakeCircuit(), shots=10)


def test_backend_from_service_rejects_mismatched_returned_backend():
    service = SimpleNamespace(backend=lambda name: SimpleNamespace(name="other"))
    with pytest.raises(ValueError, match="differs"):
        IBMRuntimeSamplerBackend.backend_from_service(service, "wanted")


def test_hardware_result_converts_to_unevaluated_reference_record(provenance):
    from qshield.contracts import EvidenceOrigin
    result = IBMRuntimeSamplerBackend(FakeBackend(), sampler_factory=FakeSampler).run(
        FakeCircuit(), shots=12
    ).result()
    hardware_provenance = provenance.model_copy(update={"origin": EvidenceOrigin.HARDWARE})
    record = result.to_reference_execution(
        episode_id="episode-hw-1", workload_id="workload-1",
        provenance=hardware_provenance, raw_counts_ref="raw/hw-counts.json",
    )
    assert record.execution_environment == EvidenceOrigin.HARDWARE
    assert record.backend_or_simulator_version == "1.2.3"
    assert record.label_status.value == "NOT_EVALUATED"
    assert record.empirical_distribution == (("00", 5 / 12), ("11", 7 / 12))
    assert result.to_execution_timing().source_system == "qiskit-ibm-runtime-sampler-v2"


def test_reference_conversion_rejects_engineering_provenance(provenance):
    result = IBMRuntimeSamplerBackend(FakeBackend(), sampler_factory=FakeSampler).run(
        FakeCircuit(), shots=12
    ).result()
    with pytest.raises(ValueError, match="HARDWARE provenance"):
        result.to_reference_execution(
            episode_id="episode", workload_id="workload", provenance=provenance
        )


def test_reference_conversion_rejects_multi_register_flattening(provenance):
    from qshield.contracts import EvidenceOrigin
    now = datetime.now(timezone.utc)
    result = IBMRuntimeSamplerBackend(FakeBackend(), sampler_factory=FakeSampler).run(
        FakeCircuit(), shots=12
    ).result()
    multi = result.__class__(
        backend_name=result.backend_name, backend_version=result.backend_version,
        job_id=result.job_id, status=result.status,
        shots=result.shots, submitted_at=result.submitted_at, completed_at=result.completed_at,
        execution_started_at=None,
        counts_by_register={"meas": {"00": 12}, "anc": {"0": 12}}, raw_result=result.raw_result,
    )
    hw_provenance = provenance.model_copy(update={"origin": EvidenceOrigin.HARDWARE, "collected_at": now})
    with pytest.raises(ValueError, match="exactly one classical register"):
        multi.to_reference_execution(episode_id="e", workload_id="w", provenance=hw_provenance)


class FakeFailedJob:
    def job_id(self):
        return "job-failed-9"

    def status(self):
        return SimpleNamespace(name="ERROR")

    def result(self):
        raise RuntimeError("provider execution failed")


def test_failed_runtime_job_preserves_failure_record_and_never_returns_counts():
    handle = IBMRuntimeJobHandle(
        FakeFailedJob(), FakeCircuit(), "ibm_test_backend", 64,
        submitted_at=datetime(2026, 11, 29, 10, 0, tzinfo=timezone.utc),
        backend_version="1.2.3",
    )
    with pytest.raises(IBMRuntimeExecutionError) as raised:
        handle.result()

    failure = raised.value.failure
    record = failure.metadata()
    assert record["outcome_status"] == "EXECUTION_FAILED"
    assert record["job_id"] == "job-failed-9"
    assert record["status"] == "ERROR"
    assert record["backend_version"] == "1.2.3"
    assert record["shots"] == 64
    assert "counts" not in record
    assert failure.error_type == "RuntimeError"
    assert failure.observed_at >= failure.submitted_at


class FakeSubmissionFailureSampler:
    def __init__(self, *, mode):
        self.mode = mode

    def run(self, pubs, *, shots):
        raise TimeoutError("submission response timed out")


def test_unconfirmed_submission_is_recorded_and_not_automatically_retried():
    adapter = IBMRuntimeSamplerBackend(
        FakeBackend(), sampler_factory=FakeSubmissionFailureSampler
    )
    with pytest.raises(IBMRuntimeSubmissionError) as raised:
        adapter.run(FakeCircuit(), shots=256)

    record = raised.value.failure.metadata()
    assert record["outcome_status"] == "SUBMISSION_UNCONFIRMED"
    assert record["backend_name"] == "ibm_test_backend"
    assert record["backend_version"] == "1.2.3"
    assert record["shots"] == 256
    assert record["retry_guidance"].startswith("Reconcile provider jobs")


def test_uncertain_submission_consumes_reserved_budget_and_requires_reconciliation():
    now = datetime.now(timezone.utc)
    authorization = HardwareAuthorization(
        authorization_id="approved-uncertain-1", approved=True, approved_by="team-review",
        backend_name="ibm_test_backend", maximum_jobs=1, maximum_total_shots=256,
        expires_at=now.replace(year=now.year + 1), budget_reference="budget-uncertain-1",
    )
    budget = HardwareBudget(authorization)
    adapter = IBMRuntimeSamplerBackend(
        FakeBackend(), sampler_factory=FakeSubmissionFailureSampler
    )
    with pytest.raises(IBMRuntimeSubmissionError, match="response is unconfirmed"):
        submit_authorized(adapter, FakeCircuit(), shots=256, budget=budget, now=now)
    assert budget.jobs_used == 1
    assert budget.shots_used == 256
