# Q-SHIELD 2.1 — Remaining external validation gates

**Status:** OPEN. The roadmap in the authoritative blueprint ends at Phase 12; no Phase 13 is specified.

## Quantum simulator gate

Use an isolated environment and install the exact versions from `pyproject.toml`:

```bash
python -m venv .venv-qshield-quantum
source .venv-qshield-quantum/bin/activate  # Windows: .venv-qshield-quantum\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -e '.[quantum,dev]'
PYTHONPATH=src pytest -q tests/integration
```

Do not change pinned versions without a recorded compatibility decision and a separate environment lock. In this build, the install attempt failed because package-index DNS was unavailable. Therefore no Aer execution is claimed.

## Physical diagnostic gate

For each actual Bell ZZ/XX, structure-matched and replay diagnostic: preserve source and transpiled circuit, target/backend version, physical operands, mapping, actual native operations, classical measurement map, transpiler settings/seed, simulator/backend provenance, shots and counts. Evaluate target and probe under paired noise/episode conditions. Qualification is restricted to held-out workload/time/backend/noise domains; proxy or structural resemblance alone is not qualification.

## Risk/policy/Sentinel gate

Use independent labelled workload episodes and predeclared chronological/grouped boundaries. Keep train, calibration, validation, qualification and final test disjoint. Do not use `INDETERMINATE` as a binary target. Select thresholds and policy actions on validation only. Freeze the B2 diagnostic portfolio and cost convention before opening the final test. Audit policy-bypassed workloads independently; retain audit inclusion probabilities and apply weighted estimators when inclusion probabilities differ. Report group-aware confidence intervals, end-to-end recall, indeterminate rate and all five cost dimensions.

## IBM Quantum Phase 11 gate

No provider credentials, backend authorization or QPU budget were present during this continuation. Do not submit jobs until all of the following exist and have been reviewed:

1. Named backend and target version, with the relevant calibration snapshot and collection/retrieval timestamps.
2. Explicit team/operator authorization reference for that backend.
3. Approved maximum jobs and maximum total shots.
4. Locally configured IBM Quantum Runtime authentication (do not commit credentials or paste tokens into chat).
5. Reviewed circuit set, compiled mapping and pre-registered Sentinel audit sampling plan.
6. A provider adapter tested against the exact installed Runtime package that archives job ID, submission, execution-start, completion, counts, shots, failures/cancellations and subsequent calibration.
7. A separate hardware archive and report; never pool QPU and simulator observations.

A first IBM Runtime adapter now exists at `qshield.backend.ibm_runtime.IBMRuntimeSamplerBackend`, and an IBM calibration adapter exists at `qshield.calibration.ibm_runtime.IBMBackendCalibrationAdapter`. Both accept caller-supplied provider objects; neither creates credentials or connects on import. The sampler adapter is designed for the pinned Runtime 0.49.0 `SamplerV2` API. The calibration adapter normalizes public `backend.properties()` data into the Phase 3 interchange format. They are unit-tested with fakes and through Q-SHIELD contracts only; the SDK itself is absent here, so actual API integration is not yet verified. See `docs/phase7_12/IBM_RUNTIME_ADAPTER.md`. The `run_hardware_readiness.py` script still creates a checklist manifest only; it is not itself a provider query or job-submission command. The optional `HardwareBudget(..., ledger_path=...)` SQLite mode persists authorization reservations across process restarts and concurrent local processes; for multi-host execution use a central transactional service rather than shared SQLite storage.

## Phase 12 dashboard and final paper

Install the pinned dashboard extra in a compatible isolated environment (`python -m pip install -e ".[dashboard]"`, Streamlit 1.67.0). Then run `streamlit run dashboard/app.py` with a real archived evidence JSON and verify the browser runtime. Headless contract tests now cover six sections, malformed input, per-section provenance, separate aggregate-quality/temporal-stability fields, and JSON/CSV export. They do not replace a real Streamlit launch. The current runtime still lacks Streamlit and network/package-index DNS, so the browser-runtime gate remains open. The manuscript remains a working methods draft until actual experimental outputs and null findings can be included.

## Local continuation evidence

- `reports/PHASE7_12_SYNTHETIC_FEASIBILITY_SUPPLEMENT.md` — two-seed analytic feasibility study, clearly labelled synthetic.
- `artifacts/reports/validation/analytic_toy_seed20261129/` and `analytic_toy_seed20261201/` — per-seed inputs, splits, reports and outputs.
- `reports/PHASE7_12_GATE.md` — current formal decision.

Latest adapter-inclusive local validation after Phase 12 dashboard-contract work: **154 passed, 2 skipped**. The two skips require Qiskit/Aer. `ruff`, the installed Streamlit runtime and the IBM Runtime SDK were not available. Streamlit 1.67.0 is now a pinned optional extra and the dashboard has headless contract coverage. IBM adapter behavior is validated with injected fake objects, including failed result waits (`EXECUTION_FAILED`) and uncertain submission responses (`SUBMISSION_UNCONFIRMED`); the optional SQLite budget ledger is tested for persistence and concurrency. Live provider integration remains unverified.
