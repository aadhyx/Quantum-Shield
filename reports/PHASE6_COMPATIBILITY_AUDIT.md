# Phase 6 Compatibility Audit — Phase 5 Repository

**Audit target:** supplied `Q-SHIELD-Phase5.zip`  
**Repository directory in archive:** `Q-SHIELD-Phase1/`  
**Blueprint availability:** `QuantumShield.md` was not supplied or present in the archive. This report audits the archived Phase 0–5 implementation and maps Phase 6 to the explicit execution prompt.

## 1. Existing interface findings

| Domain | Existing source/interface | Phase 6 use | Gap / boundary |
|---|---|---|---|
| Workload | `qshield.workload.extractor.WorkloadSnapshot` and `qshield.contracts.WorkloadRecord` | Feature extraction consumes `WorkloadRecord`; adapter maps documented `WorkloadSnapshot` JSON/objects | Phase 2 extractor does not emit `WorkloadRecord` directly; adapter needs caller-supplied event/availability timestamps |
| Transpiled operations | `WorkloadSnapshot.ordered_operations` has ordinal/name/physical qargs/classical args/parameters; `WorkloadRecord.ordered_operations` has index/instruction/physical qargs/parameters | Physical operands, ordered gate counts, operation sequence and separate `measurement_map` are used | Contract lacks operation-level classical-operand field and independent logical-qubit count |
| Physical layout | Phase 2 snapshot layout has initial/final mappings; `WorkloadRecord.layout` is tuple pairs | Only final layout is adapted to the shared record | Missing final layout is kept missing; initial layout is not relabeled final |
| Scheduled duration | `WorkloadSnapshot.duration_seconds`, `schedule_available`; `WorkloadRecord.scheduled_duration_seconds` | Duration feature is populated only when non-null | Phase 2 currently sets duration unavailable; no duration is synthesized |
| Calibration history | `CalibrationSnapshot`, `calibration_asof_join`, `PropertyHistoryFeatures` | Used directly for backend/qubit/edge scoped history | Executable selector supports only `backend`, `qubit:N`, and `edge:A-B` |
| Calibration information time | `retrieved_at`, `property_timestamp`, `snapshot_timestamp`, optional `backend_updated_at` | Retrieval and property timestamps gate as-of features; snapshot time drives freshness | Backend update time is provenance, not treated as a property availability substitute |
| Execution timing | `ExecutionTiming` with submitted/start/completed timestamps | Freshness features only when caller supplies `execution_timing_available_at` | Existing contract has no explicit record retrieval/availability timestamp |
| Reference execution and labels | `ReferenceExecution`, `ReferenceLabel`, Phase 4 `labels.py`/`tvd.py` | Kept outside feature pipeline; ablation dataset uses separate label envelope | No labeled dataset in the archive for Phase 6 ablation research |
| Statistical discrepancy | `empirical_tvd`, `estimate_tvd_interval`, `label_episode` | Sensitivity sweeps use empirical TVD between finite-shot ideal and noisy counts | This is not Phase 4's ideal-probability reference-label pipeline or a formal confidence interval |
| Noise models | Phase 5 `NoiseProfile`, `NoiseMechanism`, `AerRunner`, `UnsupportedAerMechanism` | Reused via `CircuitRunner` and `run_paired_episode` | Aer is optional and not installed in validation environment |
| Paired experiments | `run_paired_episode` | Baseline and perturbed target/probe episodes use common seed schedule | Repeated seeds enable pairing; they are not identical stochastic channel trajectories |
| Noise mechanism semantics | N1 depolarizing, N2 readout, N3 thermal, N4 coherent, N5 localized edge, N6 correlated/context, temporal schedules | Parameter sweep preserves mechanism identifiers and resolved profile fingerprints | N6 correlated ZZ does not establish crosstalk; `crosstalk_p` is explicitly unsupported by stock Aer |
| Temporal drift/stationarity | Phase 4B stationarity evidence; Phase 5 `NoiseProfile.at_step` | Sweep resolves a profile at an explicit time step | Synthetic schedule only; no observed drift or causal attribution |

## 2. Important discrepancies detected

1. **Workload contract mismatch:** Phase 2 returns `WorkloadSnapshot`, whereas the common contract and Phase 3 join expect `WorkloadRecord`. A compatibility adapter was added; no earlier extractor or contract was replaced.
2. **Resource ID documentation mismatch:** `calibration/temporal.py` docstring gives `gate:cx:12-13` as an example, but its executable resource selector includes only `backend`, `qubit:<id>`, and `edge:<id>-<id>`. The Phase 3 documentation also lists only the latter three as implemented. Phase 6 follows executable behavior and flags this mismatch instead of including unverified gate-level IDs.
3. **Lifecycle availability gap:** `ExecutionTiming` captures event times but not when the record became available. Phase 6 requires that extra timestamp as an explicit argument before using lifecycle values.
4. **Unsupported structural features:** logical-qubit count, exact parallelism and schedule duration are not always available from the shared workload contract. Such values are marked `UNSUPPORTED`/`MISSING`.
5. **Crosstalk semantics:** the existing `correlated_p` implementation is a correlated ZZ Pauli channel; it is not evidence of context-dependent simultaneous-operation crosstalk. The Aer adapter intentionally raises for `crosstalk_p`.
6. **Simulator evidence gap:** Qiskit and Qiskit Aer are not installed here. Existing simulator adapters are source-audited but not runtime-verified in this execution.

## 3. Baseline and compatibility tests

Before Phase 6 changes:

- `pytest -q`: **67 passed, 2 skipped**.
- The two skips were Qiskit workload integration and Phase 5 Aer integration; optional Qiskit dependencies were not installed.

After Phase 6 implementation:

- `pytest -q`: **87 passed, 2 skipped**.
- The Phase 6 integration test composes actual Phase 2/3/5 contracts with a deterministic local test runner; it is not a Qiskit simulator run.
- Existing Phase 0–5 unit/regression tests remain green.

## 4. Dependency and migration result

- No dependency was added or upgraded.
- Existing exact dependency pins remain unchanged.
- New code is under `src/qshield/features/` plus `src/qshield/simulation/sensitivity.py`.
- Existing contracts and Phase 0–5 source files were not rewritten.
- `qshield.simulation` exports the additive sensitivity API.
- No data migration is required; Phase 5 JSONL records and YAML configs remain unchanged.

## 5. Compatibility decision

**Decision: additive integration accepted for software validation, with research gate open.** The feature layer is compatible with the existing core contracts when required provenance/availability metadata exists. The explicit gaps above remain documented and are not concealed by fallback values or inferred compatibility.
