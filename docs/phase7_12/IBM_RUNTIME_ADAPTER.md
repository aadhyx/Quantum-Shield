# IBM Quantum Compute adapters (Phase 11 preparation)

**Status:** Implemented and unit-tested with injected provider fakes. Not live-provider-tested.

Q-SHIELD now has two provider-facing adapters that accept an already-authenticated IBM backend object. Neither module creates an account, loads credentials, performs provider calls on import, or submits jobs by itself.

## Pinned API boundary

The repository retains `qiskit-ibm-runtime==0.49.0`. In that version the public `SamplerV2(mode=backend)` interface accepts a backend execution mode and `run(pubs, shots=...)` returns a runtime job. The IBM service/backend lookup is injected: instantiate and authenticate the provider service locally using the method documented for the installed package, then pass that service to `IBMRuntimeSamplerBackend.backend_from_service(service, backend_name)`.

Do not casually upgrade this adapter to Runtime 0.50+: the release notes deprecate `SamplerV2` in 0.50.0 in favor of the client-side `Sampler` interface. A migration requires a separate compatibility test and dependency-lock change.

## Authorized sampler execution

```python
from datetime import datetime, timedelta, timezone
from qiskit import QuantumCircuit, transpile
from qiskit_ibm_runtime import IBMQuantumComputeService

from qshield.backend import (
    HardwareAuthorization,
    HardwareBudget,
    IBMRuntimeSamplerBackend,
    submit_authorized,
)

# This is intentionally an explicit, local authentication action.
# Do not put tokens in source code, configuration committed to Git, or chat.
service = IBMQuantumComputeService()  # uses the local account setup for the pinned SDK
backend_name = "REPLACE_WITH_REVIEWED_BACKEND"
backend = service.backend(backend_name)

approval = HardwareAuthorization(
    authorization_id="TEAM-APPROVAL-REFERENCE",
    approved=True,
    approved_by="NAMED_REVIEWER",
    backend_name=backend_name,
    maximum_jobs=1,
    maximum_total_shots=2048,
    expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
    budget_reference="APPROVED-QPU-BUDGET-REFERENCE",
)

logical_circuit = QuantumCircuit(2, 2)
logical_circuit.h(0)
logical_circuit.cx(0, 1)
logical_circuit.measure([0, 1], [0, 1])

# Transpile against the selected provider backend before submitting.
circuit = transpile(
    logical_circuit, backend=backend, optimization_level=1, seed_transpiler=20261129
)
# Inspect and archive `circuit.layout`, compiled instruction names/operands,
# backend target, and classical measurement mapping before team approval.

adapter = IBMRuntimeSamplerBackend(backend)
handle = submit_authorized(
    adapter,
    circuit,
    shots=2048,
    budget=HardwareBudget(approval, ledger_path=".qshield/hardware-budget.sqlite3"),
)
result = handle.result()  # waits for the actual submitted Runtime job
print(result.metadata())  # JSON-compatible lifecycle and per-register count metadata
```

**Important:** the code above is an integration example, not evidence of a QPU job. The team must review the backend, compiled layout, probe circuit, exact shot/job cap and authorization before running it. A live job consumes the approved hardware budget. The example uses the persistent SQLite reservation ledger; local `.qshield/` data is ignored by Git. Keep the ledger on a reliable local filesystem shared by processes on the same host. SQLite on a network filesystem or multiple hosts is not a distributed budget service; use an institutionally managed transactional ledger for multi-host execution.

## Result and measurement mapping

`IBMRuntimeResult` preserves the backend and backend version, job ID, final provider status, requested shot count, client-side submission time, completion time, optional execution-start time and measurement counts grouped by the circuit's classical-register names. Unknown provider lifecycle timestamps remain `null`.

Failure handling is explicit. If `job.result()` raises, `IBMRuntimeExecutionError.failure` contains an `IBMRuntimeFailure` record with job ID/status, backend/version, shots, submitted/observed timestamps and exception details; it has no count data and is never translated into a passing diagnostic. If `sampler.run(...)` raises before returning a job handle, `IBMRuntimeSubmissionError.failure` contains an `IBMRuntimeSubmissionFailure` with `SUBMISSION_UNCONFIRMED`. A network timeout may occur after the provider accepted the job, so the adapter does not retry automatically. Reconcile provider jobs before retrying. Because the authorization budget is reserved before the provider call, an unconfirmed attempt remains charged conservatively.

The adapter does **not** flatten multiple classical registers into one bitstring. That requires a separately reviewed Q-SHIELD measurement-order contract; guessing it could corrupt output distributions. `to_reference_execution()` therefore supports exactly one classical register and refuses multi-register conversion. It also requires `EvidenceOrigin.HARDWARE`, sets the label to `NOT_EVALUATED`, and refuses counts whose sum differs from the shot record. Statistical discrepancy/labels must be computed separately by the Phase 4 statistical layer.

The SDK's opaque `raw_result` remains on the in-memory result object. Persist the normalized metadata and counts as a JSON evidence record; archive any additional raw provider result format separately when available.

## Calibration snapshots

`IBMBackendCalibrationAdapter(backend, refresh=True)` implements the existing Phase 3 `CalibrationAdapter` contract. It converts the public `backend.properties(refresh=...)` object into a JSON-compatible payload for `collect_snapshot(...)`.

- Qubit properties are assigned `qubit:<index>` resource IDs.
- Two-qubit gate properties are assigned canonical `edge:<min>-<max>` resource IDs, allowing Phase 3 as-of joins to select only workload-used edges.
- One-qubit gate properties are assigned `qubit:<index>` resource IDs.
- Backend-level general properties use `backend`.
- Property dates, backend `last_update_date`, and retrieval time remain separate.
- A missing/unparseable numeric value is recorded as `NOT_EXPOSED`, not zero; serialized provider property structures remain in the raw payload.
- The adapter does not invent properties that the provider does not return.

Example:

```python
from qshield.calibration import IBMBackendCalibrationAdapter, collect_snapshot
from qshield.contracts import EvidenceOrigin

records = collect_snapshot(
    IBMBackendCalibrationAdapter(backend, refresh=True),
    raw_dir="data/raw/calibration/ibm",
    normalized_dir="data/processed/calibration/ibm",
    origin=EvidenceOrigin.HARDWARE,
)
```

Check the provider's returned timestamps/units and the backend target before relying on the normalized records. The adapter is unit-tested against fake provider-property objects and tested through the existing normalization/as-of-join contracts; no live provider payload has been examined in this environment.

## Validation status

- Adapter unit tests: injected fake SamplerV2, fake Runtime job and fake IBMBackend properties objects.
- Integration with Q-SHIELD contracts: hardware reference records and calibration as-of joins.
- Actual IBM Runtime SDK import/compatibility: not executed because the pinned package could not be installed in this environment.
- Authenticated backend lookup: not executed.
- QPU submission/measurement: not attempted.

References for the pinned API and current provider object semantics:

- IBM Runtime 0.49 `SamplerV2`: <https://quantum.cloud.ibm.com/docs/en/api/qiskit-ibm-runtime/0.49/sampler-v2>
- IBM Runtime release notes (0.49 rename; 0.50 SamplerV2 deprecation): <https://quantum.cloud.ibm.com/docs/en/api/qiskit-ibm-runtime/release-notes>
- IBMBackend properties and target: <https://quantum.cloud.ibm.com/docs/api/qiskit-ibm-runtime/ibm-backend>
- IBM backend characterization information: <https://quantum.cloud.ibm.com/docs/en/ibm-quantum-compute/qpu-information>
