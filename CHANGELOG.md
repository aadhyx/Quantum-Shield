# Changelog

## 0.1.0 — Phase 1 implementation candidate (2026-11-28)

- Added side-effect-free importable `qshield` package.
- Added immutable, versioned models for the seven Q-SHIELD evidence contract families.
- Added safe YAML loading, reproducibility helpers, configuration set, pinned dependency metadata, and test scaffolding.
- Carried Phase 0 protocol/configuration/reports forward unchanged under `research/phase0/`.
- No quantum execution, model, diagnostic, policy, dashboard, or hardware integration is claimed.

## Phase 2
- Added benchmark circuit library and transpiled workload extraction with physical operands, operation, edge-use and measurement metadata.
- Added optional Qiskit integration tests and documented validation boundary.

## Phase 3 — Calibration intelligence
- Added calibration payload normalization and content-addressed raw JSON / normalized JSONL storage.
- Added timestamp-aware workload calibration joins and descriptive temporal features.
- Added backend update timestamp and execution lifecycle contract.
- Added tests for missingness, temporal leakage, backend filtering and persistence.
- Live provider adapter and hardware collection remain unverified.

## Phase 4 — Statistical evidence and reference-label laboratory

- Added empirical full-distribution TVD and conservative Weissman confidence intervals.
- Added strict DEGRADED / WITHIN_TOLERANCE / INDETERMINATE labels and JSONL label records.
- Added reproducible dense/sparse/nonuniform multinomial coverage and false-alarm studies.
- Added conservative shot-feasibility calculations and generated reports.
- Kept hardware validity, Phase 0 sign-off and temporal stationarity as explicit open gates.

## Phase 4B — Execution stationarity and drift monitoring

- Added timestamped, fixed-alphabet per-window measurement records and content-addressed JSONL storage.
- Added adjacent-block Pearson chi-square homogeneity tests with Holm-Bonferroni correction.
- Added low-expected-count abstention, simultaneous per-block Weissman intervals, and separated aggregate/per-block TVD.
- Suppressed pooled stationary-i.i.d. confidence intervals by design; a non-significant change test is not treated as proof of stationarity.
- Added deterministic regression coverage for the blueprint's temporal-pooling counterexample.

## Phase 5 — Adversarial quantum noise simulation laboratory

- Added immutable synthetic noise profiles, parameter validation, deterministic temporal schedules and S0-S7 scenario catalog.
- Added optional Aer translations for depolarizing, readout, thermal relaxation, coherent over-rotation, localized edge and correlated Pauli errors.
- Explicitly rejected context-dependent crosstalk in stock Aer rather than substituting an invalid independent-noise approximation.
- Added paired target/probe execution records sharing a resolved noise instance with reproducible distinct seeds.
- Added grouped holdout manifests across parameter, mechanism, workload family, physical mapping and later time windows.
- Added paired-run and design-generation scripts, unit/integration tests and Phase 5 gate documentation.
- Aer integration and all hardware claims remain unverified; generated profiles are explicitly synthetic.

## Phase 6 — 2026-11-29

- Added immutable, versioned feature schema with lineage, source/event/availability timestamps, explicit missingness and deterministic JSON fingerprints.
- Added physical/transpiled workload features and a conservative Phase 2 `WorkloadSnapshot` to `WorkloadRecord` adapter.
- Integrated Phase 3 calibration as-of histories and prediction/execution freshness with lifecycle availability gating.
- Added paired finite-difference noise sensitivity sweeps using Phase 5 paired execution and deterministic seed reuse, full response curves, uncertainty summaries and replay fingerprints.
- Added mechanism-specific sensitivity feature integration, grouped chronological feature ablations and serialized-vector leakage audit script.
- Added Phase 6 config, experiment scripts, unit/integration tests, integration documentation, compatibility audit and gate report.
- No dependency pins changed. Qiskit/Aer runtime validation, project-data ablations, hardware validation and the missing `QuantumShield.md` line audit remain outstanding.

## Phase 7–12 continuation

- Added leakage-resistant calibration property forecasting and workload-risk models with chronological train/calibration/validation/test groups, train-only transforms, separate Platt calibration and measurement/model/domain uncertainty.
- Added Bell ZZ/XX and invertible mirror-probe construction helpers behind optional Qiskit imports; structural resemblance remains candidate-only.
- Added paired diagnostic qualification, joint-miss summaries, validation-only policy threshold selection, end-to-end recall bounds, B1–B5 comparison and post-diagnostic state handling.
- Added independent Sentinel audit sampling, H1/H3 helpers, domain holdout manifests, explicit Phase 11 hardware authorization/budget guard and evidence-report dashboard.
- Added phase-specific configs, CLI experiments, tests, documentation and blueprint archive. No dependency pins or Phase 0–6 contracts were changed.

## Synthetic feasibility supplement

- Added `qshield.simulation.analytic_toy` for the blueprint's binary parity-accumulation model and finite-shot Weissman labels.
- Added a two-seed analytic Monte Carlo study that exercises Phase 7–10 risk, qualification, selective-policy, Sentinel and calibration-forecast interfaces.
- Added explicit synthetic-only evidence reports, chronological split manifests, model/data artifacts and proxy limitations.
- No Qiskit/Aer or hardware evidence is claimed; the formal research gate remains OPEN.


## Phase 11 IBM Runtime adapter continuation — 2026-11-29

- Added a lazy IBM Runtime SamplerV2 adapter accepting an already-authenticated backend; actual submissions still require the exact backend approval and job/shot budget.
- Added IBM backend-properties normalization into Phase 3 calibration snapshots, preserving qubit/edge/backend resource identity, provider property timestamps, backend update time, retrieval time, units and missingness.
- Added result conversion to existing execution/reference contracts; multi-register count flattening is rejected pending a reviewed measurement-order contract.
- Added fake-provider unit tests for sampler results, authorization flow, property normalization, and workload-specific calibration as-of joins.
- Actual IBM SDK integration, authentication, calibration retrieval and QPU submission remain unverified; no hardware job was submitted.
