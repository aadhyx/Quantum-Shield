# Phase 6 Release Manifest

Compared against the unmodified uploaded `Q-SHIELD-Phase5.zip` repository.

## Files added

- `configs/phase6_features.yaml`
- `docs/PHASE6_FEATURE_INTEGRATION.md`
- `experiments/phase6/run_feature_extraction.py`
- `experiments/phase6/run_sensitivity_sweeps.py`
- `experiments/phase6/run_feature_ablations.py`
- `experiments/phase6/run_leakage_audit.py`
- `reports/PHASE6_COMPATIBILITY_AUDIT.md`
- `reports/PHASE6_GATE.md`
- `src/qshield/features/__init__.py`
- `src/qshield/features/schema.py`
- `src/qshield/features/workload.py`
- `src/qshield/features/calibration.py`
- `src/qshield/features/freshness.py`
- `src/qshield/features/sensitivity.py`
- `src/qshield/features/pipeline.py`
- `src/qshield/features/ablation.py`
- `src/qshield/simulation/sensitivity.py`
- `tests/unit/test_phase6_features.py`
- `tests/unit/test_phase6_ablations.py`
- `tests/integration/test_phase6_feature_pipeline.py`

## Existing files modified additively

- `README.md` — appended Phase 6 overview and verification-boundary note.
- `CHANGELOG.md` — appended Phase 6 release notes.
- `src/qshield/simulation/__init__.py` — retained Phase 5 exports and added Phase 6 sweep/replay exports.

## Dependency changes

None. `pyproject.toml` and `requirements-direct-pins.txt` are unchanged; existing pins remain authoritative.

## Previous phase preservation

No Phase 0–5 source contract or implementation was replaced. Phase 6 uses the pre-existing `WorkloadRecord`, `CalibrationSnapshot`, `ExecutionTiming`, `NoiseProfile`, `CircuitRunner` and `run_paired_episode` interfaces. The Phase 2 `WorkloadSnapshot` adapter is additive.
