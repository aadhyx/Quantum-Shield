"""Optional IBM Quantum Compute adapter for the pinned Runtime 0.49 API.

This module has no import-time SDK/network/credential side effects. Callers must first
obtain an authenticated service and pass it to ``backend_from_service``. Submission is
still gated by ``HardwareAuthorization`` and ``HardwareBudget`` in ``hardware.py``.

The adapter uses SamplerV2(job mode) and deliberately preserves classical-register
counts separately. It does not synthesize a combined multi-register bitstring because
that can silently change bit-order semantics.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable

from qshield.contracts import (
    EvidenceOrigin,
    EvidenceProvenance,
    ExecutionTiming,
    OutcomeCount,
    ReferenceExecution,
)


class IBMRuntimeUnavailableError(ImportError):
    """Raised when the optional IBM Runtime SDK is not installed."""


@dataclass(frozen=True, slots=True)
class IBMRuntimeResult:
    backend_name: str
    backend_version: str | None
    job_id: str | None
    status: str | None
    shots: int
    submitted_at: datetime
    completed_at: datetime
    execution_started_at: datetime | None
    counts_by_register: dict[str, dict[str, int]]
    raw_result: Any

    def to_execution_timing(self) -> ExecutionTiming:
        """Convert known lifecycle fields to the shared Phase 1 execution contract."""
        if not self.job_id:
            raise ValueError("provider did not expose a job ID; cannot create ExecutionTiming")
        return ExecutionTiming(
            job_id=self.job_id,
            backend_name=self.backend_name,
            submitted_at=self.submitted_at,
            execution_started_at=self.execution_started_at,
            completed_at=self.completed_at,
            shots=self.shots,
            source_system="qiskit-ibm-runtime-sampler-v2",
        )

    def to_reference_execution(
        self,
        *,
        episode_id: str,
        workload_id: str,
        provenance: EvidenceProvenance,
        raw_counts_ref: str | None = None,
    ) -> ReferenceExecution:
        """Create an unevaluated hardware reference record for a single classical register.

        Multi-register results are intentionally rejected: flattening them requires an
        explicit project measurement-order contract and must not be guessed by this adapter.
        """
        if provenance.origin != EvidenceOrigin.HARDWARE:
            raise ValueError("hardware sampler results require HARDWARE provenance")
        if len(self.counts_by_register) != 1:
            raise ValueError(
                "reference conversion requires exactly one classical register; "
                "preserve multi-register output and define an explicit mapping first"
            )
        counts_map = next(iter(self.counts_by_register.values()))
        total = sum(counts_map.values())
        if total != self.shots:
            raise ValueError(f"provider counts sum to {total}, expected {self.shots} shots")
        counts = tuple(OutcomeCount(outcome=key, count=value)
                       for key, value in sorted(counts_map.items()) if value > 0)
        empirical = tuple((item.outcome, item.count / total) for item in counts) if total else ()
        return ReferenceExecution(
            episode_id=episode_id,
            workload_id=workload_id,
            execution_environment=EvidenceOrigin.HARDWARE,
            backend_or_simulator=self.backend_name,
            backend_or_simulator_version=self.backend_version,
            job_id=self.job_id,
            submitted_at=self.submitted_at,
            execution_started_at=self.execution_started_at,
            completed_at=self.completed_at,
            shots=self.shots,
            raw_counts_ref=raw_counts_ref,
            counts=counts,
            empirical_distribution=empirical,
            uncertainty_method=None,
            provenance=provenance,
        )

    def metadata(self) -> dict[str, Any]:
        """Return JSON-compatible lifecycle metadata, excluding opaque raw SDK results."""
        return {
            "execution_environment": "hardware",
            "provider": "ibm_quantum_compute",
            "backend_name": self.backend_name,
            "backend_version": self.backend_version,
            "job_id": self.job_id,
            "status": self.status,
            "shots": self.shots,
            "submitted_at": self.submitted_at.isoformat(),
            "execution_started_at": (
                self.execution_started_at.isoformat() if self.execution_started_at else None
            ),
            "completed_at": self.completed_at.isoformat(),
            "counts_by_register": self.counts_by_register,
            "register_semantics": "separate_classical_registers; no combined ordering inferred",
        }


@dataclass(frozen=True, slots=True)
class IBMRuntimeFailure:
    """A failed/cancelled/unsuccessful result wait; never interpreted as a pass."""

    backend_name: str
    backend_version: str | None
    job_id: str | None
    status: str | None
    shots: int
    submitted_at: datetime
    observed_at: datetime
    error_type: str
    error_message: str

    def metadata(self) -> dict[str, Any]:
        return {
            "execution_environment": "hardware",
            "provider": "ibm_quantum_compute",
            "backend_name": self.backend_name,
            "backend_version": self.backend_version,
            "job_id": self.job_id,
            "status": self.status,
            "shots": self.shots,
            "submitted_at": self.submitted_at.isoformat(),
            "observed_at": self.observed_at.isoformat(),
            "outcome_status": "EXECUTION_FAILED",
            "error_type": self.error_type,
            "error_message": self.error_message,
        }


class IBMRuntimeExecutionError(RuntimeError):
    """Raised when a Runtime job fails; carries a serializable failure record."""

    def __init__(self, failure: IBMRuntimeFailure) -> None:
        self.failure = failure
        super().__init__(
            f"IBM Runtime job {failure.job_id or '<unknown>'} finished unsuccessfully: "
            f"{failure.error_type}: {failure.error_message}"
        )


@dataclass(frozen=True, slots=True)
class IBMRuntimeSubmissionFailure:
    """Submission response was not confirmed; reconcile provider state before retrying."""

    backend_name: str
    backend_version: str | None
    shots: int
    attempted_at: datetime
    error_type: str
    error_message: str

    def metadata(self) -> dict[str, Any]:
        return {
            "execution_environment": "hardware",
            "provider": "ibm_quantum_compute",
            "backend_name": self.backend_name,
            "backend_version": self.backend_version,
            "shots": self.shots,
            "attempted_at": self.attempted_at.isoformat(),
            "outcome_status": "SUBMISSION_UNCONFIRMED",
            "error_type": self.error_type,
            "error_message": self.error_message,
            "retry_guidance": "Reconcile provider jobs before retrying; submission may have been accepted.",
        }


class IBMRuntimeSubmissionError(RuntimeError):
    """Raised when the submission response is uncertain and includes an audit record."""

    def __init__(self, failure: IBMRuntimeSubmissionFailure) -> None:
        self.failure = failure
        super().__init__(
            f"IBM Runtime submission response is unconfirmed for {failure.backend_name}: "
            f"{failure.error_type}: {failure.error_message}"
        )


class IBMRuntimeJobHandle:
    """Client-side handle around a RuntimeJobV2 returned by SamplerV2.run."""

    def __init__(self, job: Any, circuit: Any, backend_name: str, shots: int,
                 submitted_at: datetime | None = None, backend_version: str | None = None) -> None:
        self._job = job
        self._circuit = circuit
        self._backend_name = backend_name
        self._backend_version = backend_version
        self._shots = shots
        self._submitted_at = submitted_at or datetime.now(timezone.utc)
        if self._submitted_at.tzinfo is None or self._submitted_at.utcoffset() is None:
            raise ValueError("submitted_at must be timezone-aware")

    @staticmethod
    def _value_or_call(obj: Any, name: str) -> Any:
        value = getattr(obj, name, None)
        return value() if callable(value) else value

    @property
    def job_id(self) -> str | None:
        value = self._value_or_call(self._job, "job_id")
        return None if value is None else str(value)

    @property
    def status(self) -> str | None:
        value = self._value_or_call(self._job, "status")
        if value is None:
            return None
        return str(getattr(value, "name", value))

    def result(self) -> IBMRuntimeResult:
        """Wait for a result and preserve per-register counts plus lifecycle metadata.

        Runtime's public primitive result exposes classical memory via ``data`` fields.
        Execution-start time is not uniformly exposed by all supported job objects, so it
        remains null unless the provider object explicitly exposes it.
        """
        try:
            raw = self._job.result()
        except Exception as exc:
            failure = IBMRuntimeFailure(
                backend_name=self._backend_name,
                backend_version=self._backend_version,
                job_id=self.job_id,
                status=self.status,
                shots=self._shots,
                submitted_at=self._submitted_at,
                observed_at=datetime.now(timezone.utc),
                error_type=type(exc).__name__,
                error_message=str(exc),
            )
            raise IBMRuntimeExecutionError(failure) from exc
        completed = datetime.now(timezone.utc)
        counts_by_register: dict[str, dict[str, int]] = {}
        try:
            publication = raw[0]
            data = publication.data
        except (IndexError, KeyError, TypeError, AttributeError) as exc:
            raise ValueError("Runtime Sampler result did not contain the expected first publication") from exc

        for register in getattr(self._circuit, "cregs", ()):
            bit_array = getattr(data, register.name, None)
            if bit_array is None:
                continue
            get_counts = getattr(bit_array, "get_counts", None)
            if not callable(get_counts):
                continue
            counts = get_counts()
            counts_by_register[register.name] = {
                str(outcome): int(count) for outcome, count in dict(counts).items()
            }

        started = self._value_or_call(self._job, "execution_started_at")
        if isinstance(started, str):
            started = datetime.fromisoformat(started.replace("Z", "+00:00"))
        if started is not None and not isinstance(started, datetime):
            raise TypeError("provider execution_started_at must be a datetime, ISO timestamp, or None")
        if started is not None and (started.tzinfo is None or started.utcoffset() is None):
            started = None
        if started is not None:
            started = started.astimezone(timezone.utc)
        return IBMRuntimeResult(
            backend_name=self._backend_name,
            backend_version=self._backend_version,
            job_id=self.job_id,
            status=self.status,
            shots=self._shots,
            submitted_at=self._submitted_at,
            completed_at=completed,
            execution_started_at=started,
            counts_by_register=counts_by_register,
            raw_result=raw,
        )


class IBMRuntimeSamplerBackend:
    """Adapt an already-authenticated IBM backend to Q-SHIELD's HardwareBackend protocol.

    Pass ``sampler_factory`` only for tests or an explicitly selected compatible client.
    Production defaults to ``qiskit_ibm_runtime.SamplerV2`` from the project's pinned
    optional hardware dependency. This class never authenticates or discovers accounts.
    """

    def __init__(self, backend: Any, *, sampler_factory: Callable[..., Any] | None = None) -> None:
        backend_name = getattr(backend, "name", None)
        if callable(backend_name):
            backend_name = backend_name()
        if not backend_name:
            raise ValueError("backend must expose a non-empty name")
        self._backend = backend
        self.name = str(backend_name)
        backend_version = getattr(backend, "backend_version", None)
        self.backend_version = str(backend_version) if backend_version is not None else None
        self._sampler_factory = sampler_factory

    @classmethod
    def backend_from_service(cls, service: Any, backend_name: str, *,
                             sampler_factory: Callable[..., Any] | None = None
                             ) -> "IBMRuntimeSamplerBackend":
        """Resolve one explicitly named backend from an already-authenticated service."""
        if not backend_name.strip():
            raise ValueError("backend_name must be non-empty")
        getter = getattr(service, "backend", None)
        if not callable(getter):
            raise TypeError("service must expose backend(name); pass an authenticated service")
        backend = getter(backend_name)
        resolved_name = getattr(backend, "name", None)
        if callable(resolved_name):
            resolved_name = resolved_name()
        if str(resolved_name) != backend_name:
            raise ValueError("provider returned a backend whose name differs from the requested name")
        return cls(backend, sampler_factory=sampler_factory)

    def run(self, circuit: Any, *, shots: int) -> IBMRuntimeJobHandle:
        if shots < 1:
            raise ValueError("shots must be positive")
        sampler_factory = self._sampler_factory
        if sampler_factory is None:
            try:
                from qiskit_ibm_runtime import SamplerV2
            except ImportError as exc:
                raise IBMRuntimeUnavailableError(
                    "Install Q-SHIELD's pinned optional hardware extra: "
                    "`python -m pip install -e '.[hardware]'`."
                ) from exc
            sampler_factory = SamplerV2

        sampler = sampler_factory(mode=self._backend)
        submitted_at = datetime.now(timezone.utc)
        try:
            job = sampler.run([circuit], shots=shots)
        except Exception as exc:
            # A transport timeout can occur after the provider accepted a job. Do not
            # label this as definitely failed and do not automatically retry. The caller
            # must reconcile provider jobs before attempting another submission.
            failure = IBMRuntimeSubmissionFailure(
                backend_name=self.name,
                backend_version=self.backend_version,
                shots=shots,
                attempted_at=submitted_at,
                error_type=type(exc).__name__,
                error_message=str(exc),
            )
            raise IBMRuntimeSubmissionError(failure) from exc
        return IBMRuntimeJobHandle(
            job, circuit, self.name, shots, submitted_at, backend_version=self.backend_version
        )
