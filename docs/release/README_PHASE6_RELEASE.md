# Q-SHIELD Phase 6 Release

**Project:** Q-SHIELD — Workload-Aware Selective Verification for Reliability Assessment of Noisy Quantum Circuits  
**Subtitle:** Quantum Stability and Hardware Integrity Evaluation through Lightweight Diagnostics  
**Team:** Ascendants  
**Members:** Aadhesh M N; Joshitha S S; K Sanjhana  
**Release scope:** Phase 6 overlay for the supplied cumulative Phase 0–5 repository  
**Release date:** 2026-11-29

## Release status

This is a Phase 6 source-and-test overlay. It is designed to be applied to the supplied Phase 5 repository; it is not a replacement for the Phase 0–5 contracts or implementation. A separate cumulative archive containing the full repository through Phase 6 is supplied alongside this release.

**Formal gate: OPEN.** Dependency-independent implementation and validation are complete. Simulator, project-dataset research, hardware, and missing-blueprint gates are not complete. The separate `QuantumShield.md` requested in the execution protocol was not present in the uploaded files or Phase 5 archive, so line-by-line blueprint conformance cannot be signed off.

## Contents

- `overlay/` — all Phase 6 source, configuration, experiment scripts, tests, docs, compatibility audit and gate report, using repository-relative paths.
- `MANIFEST.md` — exact files added and modified relative to the supplied Phase 5 archive.
- `REPRODUCIBILITY.md` — tested commands, environment boundary and rerun instructions.

## Integration

1. Extract the supplied Phase 5 repository.
2. Copy the contents of `overlay/` into the repository root, preserving relative paths.
3. Review and merge `overlay/src/qshield/simulation/__init__.py`. It is an additive export update that keeps the existing Phase 5 exports and adds `run_sensitivity_sweep` and `verify_exact_replay`.
4. The Phase 6 update also appended release notes to the repository's root `README.md` and `CHANGELOG.md`; these are documented in `MANIFEST.md`. The complete cumulative archive already includes those updates.
5. Install the project's existing pinned base/dev dependencies and execute `pytest -q`.

No pinned dependency was added or changed. The Phase 6 implementation relies on the repository's existing Pydantic, NumPy, and PyYAML contracts. Qiskit/Aer remain optional extras as declared by the original project.

## Primary API

```python
from qshield.features import build_feature_vector

vector = build_feature_vector(
    workload_record,
    prediction_time=prediction_time,
    calibration_records=calibration_snapshots,
    execution_timing=execution_timing,  # optional
    execution_timing_available_at=timing_record_available_at,
    sensitivity_evidence=((sweep_result, sweep_available_at),),
)

payload = vector.to_json()
fingerprint = vector.fingerprint
```

The resulting versioned vector has workload, calibration, freshness and sensitivity families. Reference/evaluation labels are deliberately outside this model-input contract.

## Research integrity

All Phase 6 generated sensitivity evidence is tagged `synthetic_simulator`. The Phase 5 Aer runner is the intended adapter for optional simulator runs, but it was not run in this environment. Correlated ZZ noise is not described as crosstalk. No QPU measurements, hardware performance, research-dataset ablation results, statistical significance, or benchmark improvement are claimed.

See `overlay/docs/PHASE6_FEATURE_INTEGRATION.md`, `overlay/reports/PHASE6_COMPATIBILITY_AUDIT.md`, and `overlay/reports/PHASE6_GATE.md` for architecture, exact contracts, assumptions, constraints and gate evidence.
