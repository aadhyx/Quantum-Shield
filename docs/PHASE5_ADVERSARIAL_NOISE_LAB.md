# Phase 5 — Adversarial Quantum Noise Simulation Laboratory

## Blueprint scope

Phase 5 follows the Q-SHIELD 2.1 blueprint (source page 24). Its objective is to generate paired workload/probe episodes under controlled perturbations, including mechanisms withheld from model training. Required work packages are ideal/noisy execution, supported noise mechanisms, gradual/sudden/spike/recovery/combined scenarios, paired target/probe execution under the same noise instance, parameter/mechanism/workload-family holdouts, and strict separation of simulator profiles from hardware calibration profiles.

## Implemented

- Immutable, versioned `NoiseProfile` objects with `profile_kind=synthetic_simulator`, finite/range checks, T2 <= 2*T1 validation, explicit edge operands, canonical JSON fingerprints and deterministic temporal resolution.
- Blueprint scenario IDs S0-S7, plus explicit N4/N6 mechanism-holdout examples: stable; gradual gate-error increase; sudden increase; one selected edge; readout degradation; T1/T2 deterioration; multi-resource depolarizing degradation; temporary spike. S6 applies the configured depolarizing channel broadly across modeled gate resources; it is not a claim of independently measured multi-resource hardware faults.
- Optional Qiskit Aer adapter for ideal, depolarizing, readout, thermal relaxation, coherent two-qubit over-rotation, localized two-qubit edge depolarization, and correlated two-qubit Pauli errors.
- A strict unsupported-mechanism boundary: context-dependent crosstalk is not approximated as independent gate noise. A custom `CircuitRunner` can integrate a simulator/custom model that genuinely represents concurrent-operation context; that adapter has not been implemented or validated here.
- Paired target/probe orchestration: same resolved noise-profile fingerprint and time step, distinct deterministic role-specific shot seeds, ideal and noisy executions for both circuits, and JSONL persistence.
- Grouped holdout manifests for parameter values, mechanisms, workload families, physical mapping IDs and later time windows. The manifest records the reason each episode is assigned to test.
- An Aer-backed single-pair runner and a smoke/full design generator.

## Evidence boundaries and assumptions

1. Every profile and generated record is tagged `synthetic_simulator`; no code path converts it into a Phase 3 hardware calibration snapshot.
2. Parameter values in `configs/noise_scenarios.yaml` are illustrative engineering starting points, not estimates of any real QPU.
3. The localized edge is meaningful only when the circuit operands and simulator qubit indices refer to the same declared mapping. The example `(0, 1)` is a simulator-index pair unless an explicit transpiled physical mapping is supplied.
4. The Aer adapter is optional and was not runtime-tested in the build environment because Qiskit and Qiskit Aer are unavailable there. Its integration tests are present and skip explicitly.
5. Stock Aer support for concurrent-operation/context-dependent crosstalk is not claimed. The adapter raises `UnsupportedAerMechanism` if `crosstalk_p` is requested rather than silently substituting an independent channel.
6. The temporal schedule multiplies a named scalar parameter at a declared step. It is a controlled synthetic schedule, not a learned model of calibration drift.
7. Distinct target/probe seeds preserve reproducibility without reusing the same shot sample. “Same noise instance” means same profile, parameter values and temporal step, not identical stochastic trajectories.
8. The holdout manifest is a domain split plan, not proof that a generated dataset is representative or statistically independent.

## Run on Arch Linux

```bash
uv sync --extra quantum --extra dev
uv run pytest -q
uv run python experiments/simulation/run_phase5_paired.py \
  --scenario S1_GRADUAL_GATE --target ghz --probe bell \
  --shots 16384 --seed 20261129 --step 10

# Small smoke dataset; writes episodes.jsonl, holdout_manifest.json and design_summary.json
uv run python experiments/simulation/build_phase5_design.py --smoke --shots 4096
```

The full matrix is intentionally opt-in because its runtime scales with scenario count × workload-family count × shots. Do not interpret the smoke dataset as a benchmark result.

## Exit gate

**Software-side controlled-profile and paired-record requirements: implemented. Full Phase 5 gate: OPEN.** The reproducibility and metadata path has unit-test coverage. Closure still requires a working Qiskit Aer installation and executed integration tests, mechanism-by-mechanism simulator validation, an actual context-aware custom crosstalk model or an explicit narrowed scope, and a generated dataset whose held-out axes and reference outputs are audited. No physical-backend evidence is claimed.
