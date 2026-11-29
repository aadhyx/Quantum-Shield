# Phase 1 Architecture and Contract Decisions

## Architectural boundary

The package is organized as a side-effect-free core. Provider clients, Qiskit backends, Aer simulation, and any future dashboard are adapters around the core, not import-time dependencies. Phase 1 defines interfaces and records only; it does not claim the adapters are implemented.

## Seven contract families

| Blueprint object | Implemented model | Key identity / evidence fields |
|---|---|---|
| CalibrationSnapshot | `CalibrationSnapshot` | snapshot, backend/version, property/resource, property/snapshot/retrieval timestamps, explicit missingness, provenance |
| WorkloadRecord | `WorkloadRecord` | workload, source/transpiled artifact refs, backend/target, layout, physical qubits/edges, ordered operations, depths, measurement map, seeds |
| ReferenceExecution | `ReferenceExecution` | episode/workload, simulation or hardware origin, job, submission/execution/completion times, shots/counts/blocks, discrepancy/label, provenance |
| RiskAssessment | `RiskAssessment` | assessment/workload, prediction time, p_bad, measurement/model uncertainty, domain status, model version, input evidence ids |
| DiagnosticQualification | `DiagnosticQualification` | probe family, supported domain, exact transpiled probe ref, coverage, sensitivity/specificity/inconclusive rate, validation count, cost, status |
| DiagnosticResult | `DiagnosticResult` | probe/episode, physical operands, transpiled artifact ref, bases, shots/counts, timestamps/job, outcome, evidence scope |
| DecisionReport | `DecisionReport` | report/assessment, action/reason, evidence ids, qualified diagnostics, cost vector, post-test state, caveats, versions |

## Immutability

All contract models are frozen Pydantic models. Repeated and nested collection data are represented with tuples and nested frozen records, not mutable dictionaries/lists. Raw provider JSON and circuit binaries should be retained byte-for-byte in the immutable evidence store and referenced by URI/content hash. The normalized record is an index into evidence, not a replacement for it.

## Time and provenance

Timestamps must be timezone-aware and are normalized to UTC. Separate fields are retained for property measurement, snapshot, retrieval, prediction, submission, execution, completion, validation, and decision. The schema does not collapse them into one generic timestamp.

## Explicit limits

- Missing calibration is a typed state and is never encoded as zero.
- Synthetic generator-side ground truth is prohibited on hardware-origin records.
- A diagnostic cannot be marked `QUALIFIED` without sensitivity, specificity, inconclusive rate, validation timestamp, and a positive validation episode count.
- `NO_ANOMALY_OBSERVED_WITHIN_SCOPE` is a diagnostic observation, not a whole-circuit correctness certificate.
- A NOT_RUN decision cannot include completed qualified diagnostic identifiers.
- Unsupported/insufficiently trained domains are explicit risk statuses, not silently normalized predictions.

## Schema evolution policy

The initial schema version is `1.0.0`. Any incompatible field rename, removal, unit change, semantic change, or altered validation meaning requires a schema-major increment and a migration note. Additive optional fields may use a minor increment. Bug fixes that do not alter serialized meaning may use a patch increment. Stored records retain the version under which they were written.
