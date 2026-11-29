# Phase 6 Reproducibility and Validation

## Actual environment checks

The following commands were executed in the extracted cumulative repository:

| Check | Result |
|---|---|
| Existing Phase 0–5 baseline before Phase 6 | 67 passed, 2 skipped |
| Final full suite after Phase 6 | **88 passed, 2 skipped** |
| Python `compileall` for Phase 6 source and scripts | Passed |
| `configs/phase6_features.yaml` parse via PyYAML | Passed |
| `--help` smoke check for all four Phase 6 CLIs | Passed |
| Feature-extraction CLI on deterministic test record | 43-feature vector emitted |
| Ablation CLI on synthetic fixture rows | 10 episodes; 6/2/2 chronological partitions; all 7 ablations emitted |
| Leakage-audit CLI on generated vector | 1 checked, 0 findings, PASS |
| Ruff lint | Not run; `ruff` executable was not installed |
| Qiskit/Aer integrations | Skipped; Qiskit/Aer were not installed |
| Hardware execution | Not run; no provider jobs/credentials/data supplied |
| Project-data ablation study | Not run; no labeled Phase 6 project dataset supplied |

The two skipped tests are the pre-existing optional Qiskit integrations: `tests/integration/test_phase5_aer.py` and `tests/integration/test_workload_lab_qiskit.py`.

The 88 passing tests include the dependency-independent Phase 6 integration pipeline, deterministic paired-run sensitivity tests, schema/time-integrity checks, calibration as-of/resource filtering tests, ablation split and training-only preprocessing tests, and previous-phase regression coverage.

## Re-run software validation

From the Phase 5/6 repository root:

```bash
python -m pip install -e ".[dev]"
pytest -q
python -m compileall -q src/qshield/features src/qshield/simulation/sensitivity.py experiments/phase6
```

Config parse smoke check:

```bash
python - <<'PY'
from pathlib import Path
import yaml
config = yaml.safe_load(Path("configs/phase6_features.yaml").read_text(encoding="utf-8"))
assert isinstance(config, dict) and config
print("Phase 6 config OK")
PY
```

CLI help smoke checks:

```bash
for script in \
  run_feature_extraction.py \
  run_sensitivity_sweeps.py \
  run_feature_ablations.py \
  run_leakage_audit.py; do
  PYTHONPATH=src python "experiments/phase6/$script" --help
 done
```

## Optional simulator checks

Install the project's existing optional extra (do not alter its pins):

```bash
python -m pip install -e ".[dev,quantum]"
pytest -q tests/integration/test_phase5_aer.py tests/integration/test_workload_lab_qiskit.py
```

Then use QPY circuits and the `run_sensitivity_sweeps.py` CLI. Save the full resulting JSON, the exact QPY files, config, package environment and command line together. The sweep records a configuration fingerprint, circuit/profile fingerprints, package versions, runner class, seeds, shots, response curves, raw paired-run output and replay fingerprint. Use `verify_exact_replay(first, replayed)` to check exact evidence replay.

## Synthetic sensitivity boundary

The Phase 6 sweep uses a deterministic paired runner contract and an empirical finite-shot TVD between the target ideal-run counts and target noisy-run counts. This finite-shot estimate is not the Phase 4 hardware reference label or an exact statevector distribution. Derivatives are local, model-conditioned responses; they are not universal hardware sensitivity or causal fault attribution. Normal-approximation intervals are descriptive over replicate slopes, not distribution-free guarantees.

Correlated ZZ noise remains distinct from true context-dependent crosstalk. The stock Aer adapter explicitly does not support crosstalk. Temporal drift configurations are synthetic schedules unless supported by a separate observed data source.

## Data and chronology

For research ablations, provide a versioned JSONL dataset with disjoint chronological groups and locked holdout definition. The evaluator sorts group time intervals, rejects overlapping groups and uses contiguous 60/20/20 train/validation/test partitions. Numeric feature selection, median imputation, means and scales are fitted on training rows only. Evaluation labels are read in a separate envelope and are not part of `FeatureVector`.

No benchmark/ablation metric should be reported as a Q-SHIELD result until executed on a predeclared dataset and locked evaluation split. Keep real QPU provenance and calibration snapshots separate from synthetic profiles.

## Outstanding source requirement

`QuantumShield.md` was not attached and was not present in the supplied Phase 5 archive. The implementation follows the detailed Phase 6 execution prompt and repository interfaces, but final line-by-line blueprint conformance requires that file.
