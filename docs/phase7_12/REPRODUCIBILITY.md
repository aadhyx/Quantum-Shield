# Phase 7–12 reproducibility record

The release includes `experiments/phase7_12/write_build_manifest.py`, which records Python/platform identity, installed package versions, the primary model-config hash and SHA-256 hashes of the Phase 7–12 source/config/script tree. It does not read credentials or call a provider.

Generate a run manifest from the repository root:

```bash
PYTHONPATH=src python experiments/phase7_12/write_build_manifest.py \
  --root . --config configs/model.yaml --seed 20261129 \
  --output reports/phase7_12/BUILD_MANIFEST.json
```

For a research experiment, archive alongside the manifest:

- frozen YAML configs and the full configuration SHA-256;
- all source and transpiled circuit artifacts, target/backend version and transpiler seed/settings;
- raw calibration snapshots and per-property timestamps;
- reference shot counts, per-window counts, interval method and label status (including indeterminate/failed records);
- paired target/probe IDs, shared noise profile and deterministic seeds;
- train/calibration/validation/final-test group boundaries and holdout manifest;
- diagnostic qualification records, frozen policy thresholds and exact B2 portfolio/cost convention;
- Sentinel random seed, sampling rates and per-episode inclusion probabilities;
- model artifacts, calibration method, software/package versions and output checksums;
- for hardware only: provider job IDs and lifecycle timestamps, raw results, approvals and actual QPU spend.

A manifest generated from a synthetic fixture is a reproducibility artifact for that fixture. It does not imply simulator execution or hardware evidence. Final tests must remain untouched while thresholds and model choices are made; if a test result motivates a change, version the model/policy and obtain a new independent final-test set.


## Analytic feasibility supplement

See `docs/phase7_12/SYNTHETIC_FEASIBILITY_REPRODUCIBILITY.md` for the two-seed analytic parity experiment added after the initial Phase 7–12 package. Its outputs live under `artifacts/reports/validation/`. They are not Qiskit/Aer or hardware evidence. The overall scientific gate remains open; see `reports/PHASE7_12_GATE.md`.
