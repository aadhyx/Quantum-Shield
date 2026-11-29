# Phase 6 Gate — Workload Sensitivity and Feature Integration

**Decision: OPEN — software implementation and dependency-independent validation complete; simulator/research/hardware acceptance not established.**

## 1. Summary

Phase 6 implements a versioned feature representation integrating workload structure, calibration history, temporal freshness and mechanism-specific controlled sensitivity evidence. The feature pipeline consumes existing `WorkloadRecord`, `CalibrationSnapshot`, `ExecutionTiming`, and Phase 5 paired-noise interfaces. Feature values retain units, status/missingness, source references, event times and information-availability times. Evaluation labels remain outside the feature vector.

The separate `QuantumShield.md` blueprint was not included in the supplied files. The implementation is mapped to the detailed Phase 6 requirements in the execution prompt and archived Phase 0–5 sources/docs. Final blueprint conformance sign-off is therefore pending.

## 2. Implementation status

| Requirement | Status | Evidence / boundary |
|---|---|---|
| Versioned feature schema and lineage | **Implemented; unit-tested** | `features/schema.py`, canonical JSON, SHA-256 fingerprint, timestamp/status validation |
| Workload feature extraction | **Implemented; unit-tested** | Physical qubits/layout/edges, ordered operations/gate counts, depths, measurement order, schedule missingness |
| Phase 2 snapshot adapter | **Implemented; unit-tested** | Final layout only; rejects zero-qarg operations not representable by current contract |
| Calibration-history integration | **Implemented; unit-tested** | Existing Phase 3 as-of join, backend/resource filtering, rolling features, explicit missingness and unit checks |
| Temporal freshness | **Implemented; unit-tested** | Separate prediction/execution deltas; lifecycle values require event and record-availability gates |
| Sensitivity methodology | **Implemented; unit-tested with deterministic test runner** | Baseline + multi-delta sweep, paired seeds, full response curve, replicate variability, replay fingerprint |
| Noise-mechanism separation | **Implemented; unit-tested** | Mechanism/profile IDs and fingerprints remain distinct |
| Unsupported mechanism representation | **Implemented** | `UNSUPPORTED` status/helper; Aer crosstalk boundary preserved |
| Unified four-family vector | **Implemented; integration-tested** | `build_feature_vector()` end-to-end test across Phase 2/3/5 contracts |
| Ablation protocol/executor | **Implemented; unit-tested on test fixtures** | Seven required combinations; grouped chronology; train-only numeric transforms |
| Serialized-vector leakage audit | **Implemented** | CLI checks future timestamps/label-like feature names; join-level controls tested separately |
| Backward compatibility | **Validated by existing test suite** | Earlier Phase 0–5 tests remain green; no dependency change |
| Full QuantumShield.md line audit | **Blocked** | Blueprint file absent from supplied inputs |

## 3. Actual test results

### Baseline before Phase 6

```text
67 passed, 2 skipped
```

### Final executed suite after Phase 6 implementation

```text
88 passed, 2 skipped
```

The two skips are:

- `tests/integration/test_phase5_aer.py` — requires Qiskit/Qiskit Aer;
- `tests/integration/test_workload_lab_qiskit.py` — requires the optional Qiskit dependency.

The Phase 6 integration test uses existing Q-SHIELD contracts and a deterministic test runner. It validates data plumbing and reproducibility logic, not a Qiskit channel implementation. A final compile pass, Phase 6 YAML parse, and `--help` smoke check for all four CLIs also completed successfully. Ruff was not available in the environment and was not installed.

## 4. Sensitivity experiment coverage

| Mechanism | Code path | Actual simulator run in this environment? |
|---|---|---|
| Depolarizing | Phase 5 Aer channel + Phase 6 finite-difference sweep | **No** |
| Asymmetric readout | Phase 5 Aer channel + Phase 6 finite-difference sweep | **No** |
| Thermal relaxation | Phase 5 Aer channel + Phase 6 finite-difference sweep | **No** |
| Coherent over-rotation | Phase 5 Aer RZZ channel + Phase 6 sweep | **No** |
| Localized edge degradation | Phase 5 localized two-qubit channel + Phase 6 sweep | **No** |
| Correlated ZZ | Phase 5 ZZ Pauli channel + Phase 6 sweep | **No** |
| Context-dependent crosstalk | Unsupported by stock Aer adapter; explicit exception path | **No; unsupported** |
| Temporal drift | Phase 5 deterministic temporal profile resolution + Phase 6 sweep | **No** |

No actual sweep result, parameter-response claim, simulator benchmark improvement or QPU result is asserted. The finite-shot discrepancy definition and its limitations are documented in `docs/PHASE6_FEATURE_INTEGRATION.md`.

## 5. Ablation results

- Ablation execution code is implemented and was executed by unit tests on deterministic in-memory examples.
- There is no Phase 6 labeled workload dataset in the supplied archive.
- **Research ablations on project data: NOT RUN.**
- No AUPRC, AUROC, Brier score, feature contribution or performance improvement from Q-SHIELD data is claimed.

## 6. Leakage and integrity audit

The executed Phase 6 tests cover:

1. future calibration retrieval/property timestamps;
2. wrong-backend calibration records;
3. unused physical resources;
4. explicit missing values;
5. prediction-time versus execution-time information;
6. measurement-map ordering;
7. transpiled physical mapping and final-layout adaptation;
8. sensitivity replay reproducibility;
9. mechanism/profile separation;
10. label separation from feature vectors;
11. training-only normalization;
12. chronological/group split integrity.

Serialized-vector audit CLI is implemented but was not run against a project dataset because none was provided. Its scope cannot independently validate external adapters' timestamp truthfulness.

## 7. Verification status

| Verification class | Status |
|---|---|
| Implemented | **Yes** — Phase 6 source, config, tests, scripts, docs and reports |
| Unit-tested | **Yes** — included in 87 passing tests |
| Integration-tested | **Yes** — dependency-independent Phase 2/3/5-to-6 pipeline integration with deterministic test runner |
| Qiskit/Aer simulator-verified | **No** — Qiskit and Aer not installed; two relevant tests skipped |
| Hardware-verified | **No** — no provider credentials/jobs/calibration snapshots were available |
| Research ablation-verified | **No** — no labeled project dataset supplied |
| Blueprint line-by-line verified | **No** — `QuantumShield.md` absent |

## 8. Outstanding limitations

1. Obtain `QuantumShield.md` and perform the required line-by-line Phase 6 compliance audit.
2. Install the pinned quantum extras in a clean supported environment and run all Qiskit/Aer integration tests.
3. Validate each Aer noise channel against analytic or independently computed references.
4. Validate localized-edge semantics after transpilation with explicit mapping.
5. Keep correlated ZZ noise distinct from true context-dependent crosstalk; implement a custom context-aware runner or narrow claims formally.
6. Supply a real, versioned Phase 6 workload/calibration/sensitivity dataset and locked chronological/group holdout manifest.
7. Run ablations on that locked dataset; report confidence/uncertainty and domain support before model claims.
8. Collect and audit actual backend records before any hardware verification claim.

## 9. Release artifacts and integration

- Added source: `src/qshield/features/{__init__,schema,workload,calibration,freshness,sensitivity,pipeline,ablation}.py` and `src/qshield/simulation/sensitivity.py`.
- Additively modified export surface: `src/qshield/simulation/__init__.py` now exports the Phase 6 sweep and replay verifier while preserving Phase 5 exports.
- Added experiments: `experiments/phase6/{run_feature_extraction,run_sensitivity_sweeps,run_feature_ablations,run_leakage_audit}.py`.
- Added config: `configs/phase6_features.yaml`.
- Added tests: `tests/unit/test_phase6_features.py`, `tests/unit/test_phase6_ablations.py`, `tests/integration/test_phase6_feature_pipeline.py`.
- Added docs/reports: `docs/PHASE6_FEATURE_INTEGRATION.md`, `reports/PHASE6_COMPATIBILITY_AUDIT.md`, `reports/PHASE6_GATE.md`.
- Appended Phase 6 notes to existing `README.md` and `CHANGELOG.md`.
- No dependency changes; no Phase 0–5 contracts or implementations were replaced.

See `docs/PHASE6_FEATURE_INTEGRATION.md` for APIs, CLI commands, schemas, migration notes and reproducibility instructions.

**Formal gate decision: OPEN.** Software-side Phase 6 implementation is delivered and its dependency-independent tests pass. Scientific, simulator, hardware and missing-blueprint gates remain open.
