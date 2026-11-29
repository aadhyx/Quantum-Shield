# Phase 11 — IBM Runtime adapter gate

**Software adapter status:** IMPLEMENTED / FAKE-TESTED  
**Live SDK status:** NOT VERIFIED  
**Hardware status:** NOT ATTEMPTED  
**Gate:** OPEN

## Added components

- `qshield.backend.ibm_runtime.IBMRuntimeSamplerBackend` adapts an explicitly named, caller-authenticated backend to the Q-SHIELD `HardwareBackend` protocol using the repository pin `qiskit-ibm-runtime==0.49.0` and `SamplerV2(mode=backend)`.
- `IBMRuntimeJobHandle` stores client submission and completion timestamps, optional provider execution-start time, job ID/status, shot count, and separate classical-register count maps.
- Failed result waits raise `IBMRuntimeExecutionError` with an `IBMRuntimeFailure` record (`EXECUTION_FAILED`); submission calls with uncertain responses raise `IBMRuntimeSubmissionError` with a `SUBMISSION_UNCONFIRMED` record. The adapter does not automatically retry ambiguous submissions.
- `IBMRuntimeResult.to_execution_timing()` and `.to_reference_execution()` map known data into existing contracts. Reference conversion requires HARDWARE provenance, exactly one classical register, and count total equal to shots; the label remains `NOT_EVALUATED`.
- `qshield.calibration.ibm_runtime.IBMBackendCalibrationAdapter` maps provider qubit/gate/general properties to Phase 3 normalized records, including physical resource keys and observed/missing values.

## Validation executed

- SamplerV2 adapter unit tests with injected fake backend/sampler/job.
- Hardware budget boundary exercised with the fake adapter.
- Job result metadata, counts, status and unknown execution-start timestamp tested.
- Conversion to the `ExecutionTiming` and `ReferenceExecution` contracts tested.
- IBM backend-properties adapter tested with fake qubit/gate/general properties, timestamps, units and missing values.
- Normalized records tested through the existing Phase 3 `calibration_asof_join` to ensure only workload-used qubit/edge resources are selected.
- Latest complete local test suite: **148 passed, 2 skipped** (optional Qiskit/Aer integration tests).
- Optional SQLite `HardwareBudget` ledger tested across object/process-like reconstruction and concurrent independent budget objects; authorization-ID term changes are rejected.

These tests validate Q-SHIELD adapter logic and contracts. They are not tests against IBM's installed SDK or a live provider response.

## Not executed

- The runtime environment does not have `qiskit`, `qiskit-aer` or `qiskit-ibm-runtime` installed.
- An isolated installation attempt of the exact pinned SDK/SIM packages found no available distribution candidates in this runtime; repository pins were not changed.
- No service was authenticated, no backend queried, no calibration collected, no QPU job submitted, and no QPU shots consumed.

## Failure and retry safety

The authorization budget is reserved before the provider submission call. For production use, pass a persistent local `ledger_path` to `HardwareBudget`; its SQLite transaction persists reservations across restarts and serializes concurrent callers on one host. The authorization ID is bound to a fingerprint of its approved terms. The default in-memory budget remains for compatibility/tests and resets with the process. If the submission response is uncertain, attempted shots/jobs remain conservatively charged; operators must reconcile the named backend's job list before retrying. This avoids accidentally duplicating a workload because a network timeout was mistaken for a definite non-submission. A provider result wait failure is likewise retained as `EXECUTION_FAILED` and cannot be counted as a successful verification. Multi-host deployments need a central transactional service; do not place SQLite WAL on a shared network filesystem as if it were distributed coordination.

## Required to close

1. Install the exact pinned extras in a network-enabled isolated environment and run the optional quantum and provider-adapter tests against the installed SDK.
2. Review one named backend's availability, backend version, target, layout and calibration fields.
3. Obtain explicit approval for the exact backend, maximum jobs, maximum total shots, expiration, and budget reference.
4. Execute one approved smoke probe only after circuit/layout/measurement review.
5. Archive provider job ID/status, all lifecycle timestamps that the provider exposes, counts, shots, raw/transpiled circuit references, target version and subsequent calibration.
6. Validate data conversion and label generation separately; no measured counts should be pre-labelled degraded or within tolerance by the adapter.
7. Keep the hardware archive separate from simulator and analytic datasets.

## API compatibility note

The adapter is intentionally pinned to Runtime 0.49.0. Runtime 0.50.0 release notes deprecate `SamplerV2` in favor of the client-side `Sampler`; do not upgrade without a reviewed adapter migration. IBM's backend properties API exposes backend-level, qubit, and gate characterization records, but actual property availability and timestamps must be checked on the selected backend.
