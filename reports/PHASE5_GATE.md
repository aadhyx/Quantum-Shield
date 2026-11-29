# Phase 5 Gate — Adversarial Quantum Noise Simulation Laboratory

**Status: OPEN — implementation scaffold and deterministic unit tests complete; simulator integration unverified.**

| Blueprint requirement | Status | Evidence / limitation |
|---|---|---|
| Ideal and noisy execution pipelines | Implemented; Aer runtime unverified | `AerRunner`; optional integration tests |
| Depolarizing | Adapter implemented | Aer runtime test pending |
| Readout | Adapter implemented | Aer runtime test pending |
| T1/T2 thermal relaxation | Adapter implemented | T2 <= 2*T1 enforced; units must be consistent |
| Coherent over-rotation | Adapter implemented | RZZ coherent error attached to CX-family operations; runtime test pending |
| Localized edge degradation | Adapter implemented | Requires correctly mapped qubit pair |
| Correlated errors | Two-qubit ZZ Pauli channel implemented | Not a general correlated-noise model |
| Context-dependent crosstalk | Not implemented in stock Aer adapter | Explicitly raises; custom simulator hook required |
| Temporal drift | Deterministic gradual/abrupt/spike/recovery schedule | Synthetic parameter multiplier only |
| Paired target/probe under same noise instance | Implemented | Shared resolved profile/time-step; distinct deterministic seeds |
| Parameter/mechanism/workload/mapping/time holdouts | Manifest builder implemented | Domain split plan; representativeness not established |
| Synthetic vs hardware profile separation | Enforced in profile schema and records | No hardware profile ingestion in Phase 5 |

## Local validation in build environment

- Python compileall: passed.
- Unit test suite: **67 passed**.
- Qiskit workload integration: skipped because Qiskit is not installed.
- Phase 5 Aer integration: skipped because Qiskit is not installed.
- Configuration YAML: 10 files parsed.
- Hardware jobs: none.

The unit tests validate profile contracts, deterministic temporal resolution, pairing metadata/seed derivation and group-holdout assignment. They do not validate Aer channel semantics or physical behavior.

## Closure checklist

- [ ] Install the pinned Qiskit/Qiskit Aer stack on the team's Arch environment.
- [ ] Run all Phase 2 and Phase 5 integration tests; resolve API/version issues.
- [ ] Verify each supported channel against a simple analytic or independently computed reference.
- [ ] Verify localized edge behavior after transpilation and mapping.
- [ ] Implement and validate context-dependent crosstalk in a simulator/custom model, or formally narrow the supported scope.
- [ ] Generate and audit a versioned paired dataset and holdout manifest.
- [ ] Verify exact replay from recorded seed, profile fingerprint, circuit artifact and simulator version.

Do not claim Phase 5 complete, general crosstalk support, or hardware validation until these items are addressed.
