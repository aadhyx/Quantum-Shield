# Q-SHIELD 2.1 — Workload-Aware Selective Verification

**Research title:** Workload-Aware Selective Verification for Reliability Assessment of Noisy Quantum Circuits  
**Team Ascendants:** Aadhesh M N · Joshitha S S · K Sanjhana  
**Research roadmap:** Phases 0–12  
**Python package:** `qshield==0.1.0`  
**Software status:** Integrated local research prototype; regression tests pass in this build.  
**Scientific status:** Research gates remain open; no live quantum-hardware validation is claimed.

Q-SHIELD investigates whether workload-aware risk information and qualified diagnostics can reduce verification cost while retaining a pre-specified ability to detect degraded quantum-circuit executions. The repository contains the research package, experiment and evaluation utilities, evidence contracts, and a local evidence-inspection interface.

## Integrated local frontend

The independent TypeScript frontend is connected to the Python research package through a same-origin, loopback-only evidence API. It uses the canonical `qshield.reporting.evidence.EvidenceReport` model for validation and backend-owned JSON/CSV exports. It is read-only with respect to research execution: it does not launch experiments, run Qiskit/Aer workloads, or submit QPU jobs.

Start it from the repository root inside the project virtual environment:

```bash
python scripts/serve_frontend.py
```

Open <http://127.0.0.1:4173>. The bundled analytic-toy report is loaded as the initial example. Uploaded reports are validated by the local Python service and held in memory only; they are not persisted to disk or transmitted to a remote service. The service binds to loopback by default and should not be exposed publicly.

Frontend development and tests (Node.js 20+):

```bash
cd frontend
npm install
npm test
```

See [`docs/FRONTEND_INTEGRATION.md`](docs/FRONTEND_INTEGRATION.md) for the implemented API routes, validation rules, and operational boundaries. The original optional Streamlit evidence viewer remains available via `streamlit run dashboard/app.py`.

## Supported Python versions

Python `>=3.11,<3.14`. The project targets Python 3.13 for the current local setup. Keep the system Python untouched and use a project virtual environment.

## Setup

Using `uv` (recommended):

```bash
uv sync --extra dev --extra science --extra dashboard
uv run pytest -q
```

Using `pip`:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev,science,dashboard]"
python -m pytest -q
```

On Arch Linux, use a project virtual environment; do not install dependencies into the system Python. Optional Qiskit/Aer and IBM Runtime dependencies are separate; hardware execution also requires explicit authorization and a reviewed job/shot budget.

## Validation baseline

In this integration build, the Python suite reports **159 passed, 2 skipped**. The two skips require optional Qiskit/Aer packages; they are not counted as successful quantum integration tests. The frontend suite reports **13 passed, 0 failed** and includes the TypeScript build. A local HTTP smoke check returned HTTP 200 for the UI root and the API health, overview, and risk-assessment endpoints.

## Research and evidence boundary

The bundled report is `SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL` evidence only. It is not Qiskit/Aer simulation, not a physical-device measurement, and not evidence of hardware generalization. The current two-seed analytic feasibility study does not establish H2: the predeclared end-to-end recall lower-bound is not passed consistently. Physical diagnostic qualification, independent real-device data, Aer validation, and live IBM Runtime integration remain outstanding. Report nulls and limitations rather than filling them with synthetic values. See `RELEASE_STATUS.md`, `reports/PHASE7_12_GATE.md`, and `reports/PHASE7_12_SYNTHETIC_FEASIBILITY_SUPPLEMENT.md`.

## Configuration

Versioned YAML configurations live in `configs/`, including experiment, backend, labels, noise, model, policy, calibration, and statistical-study settings. Candidate thresholds remain provisional pending Phase 0 team sign-off. Secrets belong in environment variables or a local untracked `.env` file; never commit credentials.

## Data contracts

`qshield.contracts` exposes immutable, versioned models for the seven blueprint contract families: `CalibrationSnapshot`, `WorkloadRecord`, `ReferenceExecution`, `RiskAssessment`, `DiagnosticQualification`, `DiagnosticResult`, and `DecisionReport`. The dashboard evidence schema is separately defined by `qshield.reporting.evidence.EvidenceReport`.

## Reproducibility

`qshield.reproducibility.seed_everything()` seeds Python and NumPy where possible. `build_run_manifest()` records the Python/platform identity, installed package versions, seed, and SHA-256 of the exact configuration bytes. Qiskit simulator seeds must still be passed to the specific simulator/job call; global seeding is not a substitute.

## Commands

```bash
python -m pytest -q
python -m pytest --cov=qshield --cov-report=term-missing
ruff check .
```

## Phase 2 — Quantum workload laboratory

Phase 2 adds the benchmark circuit library and Qiskit transpiled-workload extractor. See `docs/PHASE2_WORKLOAD_LAB.md` and `reports/PHASE2_GATE.md` for scope, run instructions, evidence boundary and acceptance status. Install the optional quantum extra with `uv sync --extra quantum --extra dev` to run Qiskit integration tests.

## Phase 3 — Calibration intelligence and temporal provenance

Phase 3 adds a provider-neutral calibration collector boundary, raw/normalized persistence,
missingness-aware records, leakage-resistant as-of joins, descriptive temporal features, and
separate job lifecycle timestamps. See `docs/PHASE3_CALIBRATION_INTELLIGENCE.md` and
`reports/PHASE3_GATE.md`. No live provider adapter or hardware calibration has been verified.

## Phase 4 — Statistical evidence and reference labels

Phase 4 adds empirical full-distribution TVD, the conservative Weissman interval, three-way evidence labels, JSONL reference-label records, Monte Carlo coverage/false-alarm studies, and shot-feasibility calculations. The study is reproducible with `uv run python experiments/evaluation/run_phase4_study.py`. See `docs/PHASE4_STATISTICAL_EVIDENCE.md` and `reports/PHASE4_GATE.md`. The statistical guarantee assumes independent categorical shots from one stationary distribution; Phase 4B is required before applying it to potentially drifting executions.

## Phase 4B — Execution stationarity and drift monitoring

Phase 4B retains timestamped shot blocks, reports per-window and aggregate TVD,
compares adjacent blocks with a predeclared Pearson chi-square homogeneity test,
and applies Holm-Bonferroni correction across the comparison family. Low expected
counts produce an indeterminate result. Pooled TVD remains descriptive and a
pooled stationary-i.i.d. confidence interval is suppressed by design. See
`docs/PHASE4B_EXECUTION_STATIONARITY.md` and `reports/PHASE4B_GATE.md`.

Install the optional SciPy dependency and run the Phase 4B tests/example:

```bash
uv sync --extra science --extra dev
uv run pytest -q
uv run python experiments/evaluation/run_phase4b_stationarity.py
```

## Phase 5 — Adversarial quantum noise simulation laboratory

Phase 5 adds versioned synthetic noise profiles, S0-S7 controlled scenarios, optional Qiskit Aer channel translation, paired target/probe orchestration under a shared profile/time step, deterministic role-specific seeds, JSONL episode records and grouped domain-holdout manifests. Supported Aer translations include depolarizing, readout, thermal relaxation, coherent two-qubit over-rotation, localized edge depolarization and a correlated ZZ Pauli channel. Context-dependent crosstalk is explicitly not approximated by stock Aer; it requires a custom simulator adapter. All records are synthetic, never hardware calibration evidence. See `docs/PHASE5_ADVERSARIAL_NOISE_LAB.md` and `reports/PHASE5_GATE.md`.

```bash
uv sync --extra quantum --extra dev
uv run pytest -q
uv run python experiments/simulation/run_phase5_paired.py --scenario S1_GRADUAL_GATE --target ghz --probe bell
uv run python experiments/simulation/build_phase5_design.py --smoke
```

## Phase 6 — Workload Sensitivity and Feature Integration

Phase 6 adds a versioned four-family feature vector `x(W,t)=[phi(W), psi(H_t), Delta, S(W)]`, using the existing workload, calibration-history, execution-lifecycle and paired synthetic-noise interfaces. Feature records retain units, support/missingness, source references, event timestamps and information-availability timestamps. Reference labels remain outside the feature pipeline.

Core feature generation (after installing the project in a virtual environment):

```bash
python experiments/phase6/run_feature_extraction.py \
  --workload-json data/processed/workload.json \
  --calibration-jsonl data/processed/calibration/snapshots.jsonl \
  --prediction-time 2026-11-29T12:00:00+05:30 \
  --output data/processed/features/vector.json
```

For Phase 2 `WorkloadSnapshot` JSON, set `--workload-format phase2-snapshot` and supply both `--workload-created-at` and `--workload-available-at`; the snapshot contract does not include those timestamps.

Optional Qiskit/Aer sensitivity sweep:

```bash
uv sync --extra quantum --extra dev
python experiments/phase6/run_sensitivity_sweeps.py \
  --profile depolarizing_gate \
  --target-qpy artifacts/workloads/<target>.qpy \
  --workload-id <workload-id> \
  --output artifacts/reports/phase6_sensitivity.json
```

Ablation and serialized leakage checks operate on versioned JSONL inputs:

```bash
python experiments/phase6/run_feature_ablations.py --dataset data/processed/phase6_labeled_examples.jsonl --output reports/phase6_ablations.json
python experiments/phase6/run_leakage_audit.py --features-jsonl data/processed/phase6_feature_vectors.jsonl --output reports/phase6_leakage_audit.json
```

See `docs/PHASE6_FEATURE_INTEGRATION.md` and `reports/PHASE6_GATE.md` for feature definitions, temporal controls, sensitivity methodology, ablation protocol, verification status and outstanding limitations. Phase 6's research/simulator/hardware gate remains open; no QPU data or simulator run is claimed by this repository update.

## Phases 7–12 — Risk, diagnostics, policy, audit and reproducibility

The remaining-phase implementation follows the Q-SHIELD 2.1 roadmap. It adds independent calibration-property forecasting and workload-risk models; three uncertainty dimensions; paired diagnostic qualification; an end-to-end recall-constrained policy; independent Sentinel sampling; H1/H3 evaluation helpers; an explicit hardware budget boundary; and a six-section Streamlit evidence viewer. See `docs/PHASE7_12_REMAINING_PHASES.md` and `reports/PHASE7_12_GATE.md` for exact contracts and gate status.

The following commands operate on versioned JSONL data supplied by the research team. No project dataset is bundled, and no performance result should be interpreted as a real QPU result.

```bash
# calibration property forecasting
python experiments/phase7_12/run_calibration_forecasts.py --help

# chronological risk model training/calibration/evaluation
python experiments/phase7_12/run_risk_model.py --help

# H1 feature-group comparison; optional paired H3 final-test comparison
python experiments/phase7_12/run_hypothesis_evaluation.py --help

# qualify a diagnostic using qualification-partition target/probe pairs
python experiments/phase7_12/run_probe_qualification.py --help

# validation-only selection, then frozen final-test evaluation and B1–B5
python experiments/phase7_12/run_policy_evaluation.py --help

# independent Sentinel audit (simulation audits all rows; hardware mode samples)
python experiments/phase7_12/run_sentinel_audit.py --help

# Phase 11 readiness checklist only; never submits a provider job
python experiments/phase7_12/run_hardware_readiness.py --help
```

`PolicyEpisode` rows must carry `diagnostic_qualification_status[family] == "QUALIFIED"` and `diagnostic_domain_supported[family] == true`; otherwise policy evaluation rejects them. The final test file must be later than validation and share no workload/time group IDs with it. H3 comparison requires Bell and structure-matched probe outcomes paired on the same final-test target episode and backend/noise/workload domain.

The dashboard is an optional static evidence viewer with a separate pinned extra (`streamlit==1.67.0`); it does not add Streamlit to the core dependency set. Install it with `python -m pip install -e ".[dashboard]"`, then run `streamlit run dashboard/app.py`. A sample archived analytic-toy evidence report is available at `examples/qshield_analytic_toy_seed20261129_evidence.json`; it is explicitly synthetic, not Qiskit/Aer or hardware evidence. The dashboard displays per-section provenance and keeps aggregate output quality separate from temporal stability. Phase 11 now includes an opt-in IBM Runtime sampler adapter and IBM backend calibration adapter (`docs/phase7_12/IBM_RUNTIME_ADAPTER.md`). These accept already-authenticated provider objects, do not load credentials themselves, and enforce the explicit team authorization/backend-specific QPU budget boundary. For production use, configure `HardwareBudget(authorization, ledger_path=".qshield/hardware-budget.sqlite3")` to persist reservations across local process restarts and serialize concurrent callers on one host; the no-path constructor remains in-memory for backward compatibility and tests. Multi-host deployments need a central transactional ledger. Failed result waits and uncertain submission responses remain auditable, and uncertain calls are never retried automatically. The adapters are fake-tested but were not integrated against the live Runtime SDK in this environment; no IBM credentials, live job execution or hardware validation are included in this release.
