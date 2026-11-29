# Q-SHIELD 2.1 — Phase 7–12 gate report

**Project:** Q-SHIELD 2.1 — Workload-Aware Selective Verification for Reliability Assessment of Noisy Quantum Circuits  
**Team:** Ascendants — Aadhesh M N, Joshitha S S, K Sanjhana  
**Status:** Software continuation implementation candidate; research gates remain open  
**Blueprint:** `research/blueprint/QSHIELD_2_1_Comprehensive_Research_and_Development_Blueprint.md`

## 1. Formal decision

<badge>OVERALL GATE: OPEN</badge>

The Phase 7–12 software components described below are present and covered by the local test suite to the extent possible without Qiskit/Aer, Streamlit or hardware access. Phase 11 now includes a caller-injected IBM Runtime adapter and calibration adapter; their unit tests use fake provider objects. This does **not** satisfy the scientific exit gates. No real calibration dataset, independent Sentinel outcome dataset, simulator run or hardware job was supplied or generated in this continuation. Therefore no workload-risk performance, probe qualification, H1/H2/H3 acceptance, policy recall, shot-saving improvement or hardware-transfer claim is made.

| Phase | Software status | Verification performed | Research/exit gate |
|---|---|---|---|
| 7 — Risk estimation and uncertainty | Implemented candidate | Unit tests for forecasts, temporal filtering, chronological/group splits, train-only transforms, calibration, model serialization, backend/version domain checks, missing uncertainty and risk metrics | **NOT MET** — no versioned independent workload/reference dataset or final held-out results |
| 8 — Diagnostic qualification | Core implemented; Qiskit builders conditional | Unit tests for paired records, group-level intervals, explicit resource-coverage assessment, unknown cost handling, structure-candidate logic and joint diagnostic outcomes | **NOT MET** — Qiskit/Aer path not run; no target/probe qualification dataset or held-out predictive qualification |
| 9 — Selective policy/state machine | Implemented candidate | Unit tests for qualified-domain enforcement, post-test states, validation-only threshold selection, chronological final-test boundary, B1–B5, cost accounting and no-savings-on-recall-failure | **NOT MET** — no frozen empirical evaluation dataset or measured qualified probe results |
| 10 — Sentinel audit/evaluation | Implemented candidate | Unit tests for simulation all-episode audit, random stratified sampling, inclusion-probability weights, sample-size calculation, H1 model groups, paired H3 group bootstrap, holdout manifests | **NOT MET** — no independent Sentinel audit dataset or actual power/coverage study |
| 11 — Conditional hardware validation | IBM Runtime sampler and calibration adapters implemented; fake-tested | Unit tests for injected SamplerV2/job interfaces, backend property normalization, Q-SHIELD reference/timing contracts, workload-specific calibration joins and explicit authorization/budget | **NOT ATTEMPTED** — SDK not installed; no provider credentials, selected backend, QPU budget approval or job records |
| 12 — Dashboard/reproducibility/paper | Evidence schema/export and dashboard shell implemented; methods manuscript draft added | JSON/CSV report round-trip test; Python compile check; build manifest script help path tested | **PARTIAL / NOT MET** — Streamlit unavailable, dashboard not launched; manuscript has no empirical results and is not submission-ready |

## 2. Actual verification record

### 2.1 Test suite

Executed from repository root:

```bash
PYTHONPATH=src pytest -q
```

Latest completed result after the Phase 11 adapter additions:

- **142 passed**
- **2 skipped**

The two skipped tests are the pre-existing optional integrations:

- `tests/integration/test_phase5_aer.py` — requires Qiskit Aer.
- `tests/integration/test_workload_lab_qiskit.py` — requires Qiskit.

No Qiskit or Aer integration test passed because those dependencies are not installed in the current environment. The Bell and mirror-probe builders were therefore not simulator-verified.

### 2.2 Other checks

The following are run as part of the final release verification checklist and results are recorded in the release manifest:

- Python bytecode compilation of source, dashboard and experiment scripts.
- Parsing all 14 YAML configuration files.
- `--help` smoke tests for all eight Phase 7–12 Python entry points plus the analytic validation CLI (9 total).
- ZIP archive CRC/integrity verification for the final release packages.

`ruff` was not installed in this environment; no lint pass is claimed. Streamlit was not installed; dashboard runtime/UI is not verified.

## 3. Sensitivity and simulator coverage

Phase 6's paired sensitivity code and deterministic-runner tests remain in the cumulative repository. The new Phase 8 diagnostic builders/replay layer reuses the project’s existing contracts, but this continuation did not execute an Aer sensitivity sweep or Qiskit-transpiled Bell/mirror probe. No sensitivity curve, simulator performance metric or crosstalk result is reported here.

Noise-mechanism scope remains bounded by Phase 5. A correlated ZZ Pauli approximation is not renamed crosstalk. A context-dependent crosstalk experiment requires an explicit simulator that models the actual simultaneous-operation context.

## 4. Ablations and hypothesis status

- The feature-ablation implementation from Phase 6 remains present and has previously been smoke-tested on synthetic fixtures. No real-data ablation table is available.
- H1 comparison helpers train age-only, calibration-only, basic workload-aware and full workload-aware candidates. The final comparison is intended to use the same final-test episodes and grouped uncertainty. No valid empirical H1 result is available.
- H2 evaluation computes end-to-end detection as screening escalation **and** selected diagnostic detection, constrains the threshold on validation only, carries validation group/time boundaries into the frozen policy, and reports shot savings only when final-test recall lower bound passes. No valid empirical H2 result is available.
- H3 comparison requires paired Bell and structure-matched final-test target outcomes and resamples workload/time group IDs. No valid empirical H3 result is available.

## 5. Leakage and integrity controls added

Automated tests now exercise:

1. Calibration forecasts filter by backend, resource, property event time, snapshot time and retrieval availability time.
2. Risk examples require their chronology timestamp to match the vector prediction timestamp.
3. `INDETERMINATE`/`NOT_EVALUATED` reference labels cannot be coerced into binary training labels.
4. Backend version is part of model-domain support; missing/unseen versions trigger abstention when model training had version evidence.
5. Preprocessing is fitted on training partition only; probability calibration uses a distinct later calibration partition.
6. Validation and final-test groups/time windows cannot overlap or run in reverse order in the policy evaluation API/CLI.
7. Policy evaluation rejects diagnostic families not marked `QUALIFIED` and in-domain.
8. Age/calibration/full score family shot accounting uses the respective family's own score, not the full model score.
9. Policy shot savings are suppressed when the held-out end-to-end recall lower bound misses the target.
10. H3 comparison uses paired same-target/same-domain outcomes and group bootstrap rather than independent probe-miss assumptions.
11. Probe inconclusive/resource-coverage rates use workload/time groups; resource coverage is not inferred from domain support, and missing timing costs remain null.
12. Sentinel sampling retains inclusion probabilities and uses Horvitz–Thompson weighted point estimates.
13. Hardware budget reservation is atomic under concurrent calls and refuses unapproved, expired, wrong-backend or overspend requests.
14. Missing resource-coverage annotations never inherit domain-support status; unknown timing fields are not coerced to zero.
15. Inconclusive and resource-coverage rates use workload/time groups rather than treating repeated episodes as independent.

These are software-integrity tests, not evidence that hidden confounding or all real-world data leakage has been eliminated.

## 6. Hardware status

<badge>NOT HARDWARE VERIFIED</badge>

No IBM Quantum provider connection was made. No credentials were read, no backend was selected, no jobs were submitted, and no calibration snapshots or QPU measurements were created. The `HardwareAuthorization`/`HardwareBudget` classes and the readiness script are safeguards only. A real Phase 11 study requires an approved backend-specific budget, operator review, a verified runtime adapter and archived job/lifecycle evidence.

## 7. Integration changes

### New source modules

- `src/qshield/models/forecasting.py`
- `src/qshield/models/risk.py`
- `src/qshield/qualification/core.py`
- `src/qshield/qualification/probes.py`
- `src/qshield/diagnostics/replay.py`
- `src/qshield/policy/engine.py`
- `src/qshield/policy/evaluation.py`
- `src/qshield/evaluation/holdouts.py`
- `src/qshield/evaluation/hypotheses.py`
- `src/qshield/evaluation/sentinel.py`
- `src/qshield/backend/hardware.py`
- `src/qshield/reporting/evidence.py`

### New experiment entry points

- `experiments/phase7_12/run_calibration_forecasts.py`
- `experiments/phase7_12/run_risk_model.py`
- `experiments/phase7_12/run_hypothesis_evaluation.py`
- `experiments/phase7_12/run_probe_qualification.py`
- `experiments/phase7_12/run_policy_evaluation.py`
- `experiments/phase7_12/run_sentinel_audit.py`
- `experiments/phase7_12/run_hardware_readiness.py`
- `experiments/phase7_12/write_build_manifest.py`

### Other additions

- `configs/model.yaml`, `configs/decision_policy.yaml`, `configs/hardware_validation.yaml`
- `dashboard/app.py`
- `docs/PHASE7_12_REMAINING_PHASES.md`
- `docs/phase7_12/REPRODUCIBILITY.md`
- `research/paper/QSHIELD_2_1_WORKING_MANUSCRIPT.md`
- `research/blueprint/QSHIELD_2_1_Comprehensive_Research_and_Development_Blueprint.md`
- Phase 7–12 unit tests

### Earlier files changed

- `README.md` — added Phases 7–12 usage section.
- `CHANGELOG.md` — added continuation entry.
- `src/qshield/models/risk.py` — added backend-version domain metadata, timestamp equality check and explicit missing measurement/model uncertainty handling.
- `src/qshield/qualification/core.py` — strengthened interval/qualification criteria records and group support accounting.
- `src/qshield/qualification/probes.py` — enriched compiled-layout inspection metadata.
- `src/qshield/policy/engine.py` — qualification evidence-yield scoring and full available per-episode cost vector.
- `src/qshield/policy/evaluation.py` — qualified probe/domain guard, baseline-specific score accounting, frozen chronological boundary, B1/B2 detection/cost reporting and gated shot-saving metric.
- `src/qshield/evaluation/hypotheses.py` — H3 paired group bootstrap and duplicate/domain checks.
- `src/qshield/backend/hardware.py` — atomic job/shot budget reservations.
- Phase 7–12 experiment scripts and related tests.

### Dependency changes

**None.** Existing project dependency pins and Phase 0–6 core data contracts were not replaced. Qiskit/Aer remain optional extras; Streamlit is not added to the locked dependency set.

## 8. Required work to close the gates

1. Install and validate the project optional `quantum` extra in a pinned isolated environment; compile Bell and mirror candidates against an explicit backend target or local Aer backend, and persist actual layouts/native operations/measurement maps.
2. Build a versioned data set from the Phase 4 label contracts, Phase 6 feature lineage and Phase 5 paired controlled-noise episodes. Preserve failures and indeterminate labels.
3. Freeze independent workload/time groups; run calibration forecasts and risk models; assess support, calibration, AUPRC/Brier and grouped intervals on untouched chronological/domain holdouts.
4. Qualify Bell, structure-matched and replay diagnostics using paired target/probe qualification data; require independent group counts and explicit scope.
5. Freeze validation thresholds and B2 portfolio; run end-to-end B1–B5 on an independent Sentinel final-test panel; report confidence bounds and full cost vector.
6. Only after explicit team approval and QPU budget, implement and verify a backend adapter; collect hardware evidence independently from simulation.
7. Launch and test Streamlit from the archived EvidenceReport schema; complete a research paper only after actual experiment results exist.

## 9. Final gate statement

**Phase 7–12 source implementation: present. Local software tests: 142 passed, 2 optional Qiskit/Aer tests skipped. Python compilation, all 14 YAML configurations and all 13 experiment script help entry points passed. A two-seed, 1,800-episode-per-seed analytic parity feasibility study executed for software-path evaluation only. Qiskit/Aer simulator verification: not executed. Hardware verification: not attempted. Dataset-level H1/H2/H3 and selective-policy performance: not established. Overall Q-SHIELD 2.1 research gate: OPEN.**


## 10. Post-package analytic feasibility execution (2026-11-29)

A subsequent dependency-independent execution was added after the original package report. It is documented in `reports/PHASE7_12_SYNTHETIC_FEASIBILITY_SUPPLEMENT.md`, with full per-seed records under `artifacts/reports/validation/`.

- Two independent seeds (`20261129`, `20261201`), 1,800 generated episodes per seed.
- Finite-shot K=2 Weissman labels at epsilon 0.05, alpha 0.05 and 32,768 target shots. Indeterminate labels were retained and excluded from binary model fitting.
- Strict chronological train/calibration/validation/final-test partitions. Training-only transforms; calibration partition used separately; validation excluded from diagnostic qualification and H3; final test used only for final evaluation.
- H1 candidate comparisons and grouped bootstrap differences were measured on the final test, but the model includes a toy-DGP-conditioned feature. Thus the metrics are synthetic feasibility outputs, not real workload risk evidence.
- H2 B5 met the 90% one-sided lower-bound target for one seed and failed for the other (LCBs 0.9582 and 0.8878); no stable H2 claim is accepted. B4 met the target in both seeds.
- H3 and Phase 8 used paired analytic parity proxies only. The structure proxy is not a compiled structure-matched circuit; the local proxy is not a Bell ZZ/XX probe. Neither is physical probe qualification.
- Sentinel `simulation_all` evaluated every final-test episode in the toy generator; it is not an independent hardware audit.
- Synthetic calibration forecasts and OOD/domain abstention checks executed.

**Updated suite result:** `142 passed, 2 skipped`. Python compilation passed. All 14 YAML files parsed. All experiment CLI help paths passed with `PYTHONPATH=src`. `ruff` and Streamlit were unavailable; no lint or dashboard runtime pass is claimed.

## 11. Remaining external evidence gates

1. Install the exact pinned `quantum` extra (`qiskit==2.6.2`, `qiskit-aer==0.18.4`) in a network-enabled isolated environment. The attempt in this runtime failed at package-index DNS; no substitute versions were installed.
2. Compile and execute actual Bell ZZ/XX, structure-matched and workload-replay circuits against a declared simulator target; archive exact transpiled circuits, operands, measurement maps, seeds, shot counts and simulator provenance.
3. Build an independently labelled, versioned target/probe dataset, including failed and indeterminate jobs; qualify probes on held-out workload/time groups.
4. Run H1/H2/H3, B1–B5, ablations and independent Sentinel evaluation on locked chronological, workload-family, mapping and noise-mechanism holdouts with adequate grouped sample size.
5. Launch and test the Streamlit dashboard with actual evidence JSON; the current environment has no Streamlit installation.
6. For Phase 11, obtain team approval for an exact backend, job cap and shot cap; configure IBM Runtime credentials locally (never commit or send them in chat); implement/test a versioned provider adapter; then collect and archive real jobs and calibration. No credentials were read and no job was submitted here.

The blueprint defines its final roadmap through Phase 12; it does not specify a Phase 13. The overall project remains **OPEN** until the external research and authorization gates above are addressed.

## 12. IBM Runtime adapter implementation update (2026-11-29)

The Phase 11 software boundary has been extended and cross-tested with:

- `src/qshield/backend/ibm_runtime.py`: caller-injected backend adapter using the repository's pinned `qiskit-ibm-runtime==0.49.0` `SamplerV2(mode=backend)` / `run(pubs, shots=...)` contract; no credentials or account discovery on import; authorized submission remains gated through `HardwareAuthorization` and `HardwareBudget`.
- `src/qshield/calibration/ibm_runtime.py`: caller-injected `IBMBackendCalibrationAdapter` that translates public backend-properties records into the Phase 3 calibration interchange schema, retaining qubit/edge/backend resources, units, property timestamps, backend update time, retrieval time, and missingness.
- Result conversion to existing `ExecutionTiming` and single-classical-register `ReferenceExecution` contracts. It refuses multi-register flattening until the project defines its bit-order/combination semantics, preserves missing execution-start timestamps as null, and leaves reference labels `NOT_EVALUATED`.

**Adapter tests:** fake sampler/job/provider objects plus Q-SHIELD contract and Phase 3 as-of join checks. These tests verify our adapter behaviour, not IBM's SDK runtime behaviour.

**Latest test run:** 142 passed, 2 skipped. The two skips remain optional Qiskit/Aer integration suites. Actual `qiskit-ibm-runtime==0.49.0` import, authenticated service lookup, hardware property retrieval, and QPU submission remain unverified. A fresh isolated attempt to install exact Qiskit/Aer pins in this runtime returned no available distribution candidates; no package versions were changed.

The public API design is grounded in the IBM Runtime 0.49 SamplerV2 documentation and release notes. Runtime 0.50.0 deprecates SamplerV2 in favour of the client-side Sampler interface, so this adapter must not be used with an unreviewed Runtime upgrade. Overall Phase 11 and the scientific research gate remain **OPEN**.


## 13. Phase 11 failure-path and submission-uncertainty tests (2026-11-29)

The IBM Runtime adapter now distinguishes a provider job whose `result()` wait fails (`EXECUTION_FAILED`) from a submission call whose response is uncertain (`SUBMISSION_UNCONFIRMED`). Neither path returns counts or can be interpreted as a successful diagnostic. The adapter does not automatically retry uncertain submissions. Since the authorization budget is reserved before the provider call, an unconfirmed attempt remains conservatively charged until an operator reconciles provider jobs. Backend version is retained in successful results and failures.

Latest full suite: **145 passed, 2 skipped**. Python compilation passed; 14 YAML files parsed; 13 experiment/validation CLI help paths passed. The two skips require Qiskit/Aer. IBM Runtime SDK, authenticated provider integration, physical hardware, and Streamlit runtime remain unverified. Overall research gate: **OPEN**.


## 14. Durable hardware authorization budget (2026-11-29)

`HardwareBudget` now accepts an optional SQLite `ledger_path`. It retains the existing in-memory behavior when omitted, while the persistent mode uses an atomic `BEGIN IMMEDIATE` transaction to reserve the approved job/shot quota across local processes and restarts. The ledger fingerprints the complete authorization terms and rejects reuse of an authorization ID under changed approval conditions. Authorized attempts remain charged after uncertain submissions; operators must reconcile before retry. SQLite is not presented as multi-host distributed coordination; that requires a central transactional service. `.qshield/` is ignored by Git.

Tests: persistence across distinct budget objects, rejection of altered approval terms, eight-way concurrent reservation under a one-job cap, and conservative charging after an unconfirmed IBM submission. Latest full suite: **148 passed, 2 skipped**; the two skips require Qiskit/Aer. Python compilation passed; the 14 YAML configs and 13 CLI help paths were checked in this continuation. IBM Runtime SDK and physical QPU integration remain unverified. Overall scientific gate: **OPEN**.


## 15. Phase 12 evidence-viewer contract closure (2026-11-29)

The dashboard evidence contract now distinguishes per-section evidence provenance (`MEASURED_HARDWARE`, `SIMULATED`, `PREDICTED`, `DERIVED`, `RECORDED_EXTERNAL`, `ENGINEERING_FIXTURE`) and provides separate `aggregate_quality` and `temporal_stability` fields. The six dashboard sections present those fields independently and the upload parser rejects malformed JSON and invalid provenance labels. The dashboard remains strictly read-only and does not connect to a provider.

`streamlit==1.67.0` is now pinned as an optional `dashboard` extra and included in the `all` extra; the core dependency list remains unchanged. Five headless contract tests exercise valid/invalid/empty uploads, six-tab rendering, provenance visibility and JSON/CSV download payloads. A sample `examples/qshield_analytic_toy_seed20261129_evidence.json` is included for walkthrough. It is synthetic analytic parity evidence only; no aggregate distribution-quality or temporal-stability metrics are invented when absent from the source record.

**Phase 12 suite update:** 154 passed, 2 skipped. Both skips require the unavailable pinned Qiskit/Aer optional packages. A fresh package-index attempt failed with DNS resolution (`Temporary failure in name resolution`); no versions were changed. The Streamlit package is pinned and the headless dashboard contract is tested, but a real Streamlit/browser launch remains unverified. The Qiskit/Aer, independent-data, and physical IBM hardware gates remain open.
