# Q-SHIELD 2.1 — Phases 7–12 implementation and integration guide

**Team Ascendants** · Aadhesh M N · Joshitha S S · K Sanjhana  
**Purpose:** Continue the Phase 0–6 repository without replacing its contracts or altering its pinned dependencies.

## 1. Scope and evidence status

This release adds a research-software implementation for the remaining roadmap: Phase 7 risk estimation and uncertainty; Phase 8 diagnostic construction/qualification; Phase 9 selective policy and post-diagnostic states; Phase 10 Sentinel auditing and hypothesis evaluation; Phase 11 an explicit hardware authorization boundary and readiness process; and Phase 12 an evidence-report dashboard and reproducibility surfaces.

The code is a tested implementation candidate, not a completed scientific validation. The current environment has no installed Qiskit, Qiskit Aer, IBM Runtime credentials, physical backend, or Streamlit. No backend jobs, real calibration observations, or QPU measurements were collected. The feature/model/qualification/decision test fixtures are synthetic engineering fixtures only. Consequently, phases 7–10 are implemented and unit-tested as computation and data-flow components, but their research exit gates remain open until they are run on a suitably versioned independent dataset. Phase 11 is not executed. The dashboard is implemented with a separately pinned `dashboard` extra and headless UI-contract tests. The installed Streamlit runtime is still not launched in this offline build environment.

The original Phase 0–6 implementation remains in place. No prior phase contracts or dependency pins were intentionally changed.

## 2. Architecture and key boundaries

| Phase | Implementation | Key boundary |
|---|---|---|
| 7 | `qshield.models.forecasting`, `qshield.models.risk` | Calibration-property forecasting is a separate task from workload degradation risk. Labels remain outside feature vectors. |
| 8 | `qshield.qualification`, `qshield.diagnostics.replay` | Structural resemblance is only candidate construction. Operational use requires paired held-out target/probe qualification. |
| 9 | `qshield.policy` | Screening is distinct from diagnostic selection. A pass never automatically reduces risk. |
| 10 | `qshield.evaluation` | Sentinel sampling is independent of policy action; final test remains locked and separate. |
| 11 | `qshield.backend.hardware` | No provider discovery or credentials are loaded on import. Submission requires explicit authorization and a caller-supplied backend. |
| 12 | `qshield.reporting.evidence`, `dashboard/app.py` | Dashboard displays archived reports only; it does not fabricate results or launch QPU work. |

## 3. Phase 7 — risk estimation and uncertainty

### 3.1 Calibration forecasting

`forecast_property` consumes the Phase 3 `CalibrationSnapshot` records and filters by exact backend, resource and property identity. A record is eligible only when its property event time, snapshot time and retrieval/availability time are no later than prediction time, and the property status is `OBSERVED`. This prevents a later retrieval or later property observation from leaking into an earlier forecast.

Implemented reference forecasts are:

- **Persistence:** last eligible observed value.
- **Rolling mean:** mean of the most recent configured observations.
- **Linear trend:** least-squares trend over eligible observations, extrapolated by the requested horizon.

Insufficient history and missing support are explicit outcomes; no value is imputed as a measured calibration value. `summarize_forecast_errors` reports forecast error metrics when an actual future observation is supplied by an evaluation harness.

### 3.2 Workload degradation model

`RiskExample` stores the label outside the Phase 6 `FeatureVector`. `RiskExample.from_reference` rejects `INDETERMINATE` and `NOT_EVALUATED` outcomes; those episodes must not be coerced into binary labels.

`chronological_four_way_split` partitions non-overlapping workload/time groups into train, probability-calibration, validation and final-test segments. It rejects overlapping group intervals and enforces strict time order. The default fractions are 50/15/15/20; they are configuration defaults, not universal sample-size recommendations.

`train_risk_model` fits numeric preprocessing from the training partition only. It records training medians, means and scales and adds explicit missing indicators. The initial reference model is regularized logistic regression; an optional small Random Forest candidate requires the project `science` extra. Probability calibration is fitted only on the separate chronological calibration partition using Platt scaling. Final-test observations are not used for fitting or calibration.

The H1 model set includes age-only, calibration-only, basic workload-aware and full workload-aware feature groups. The model is deliberately modest; it is not a large ML architecture and should not be made more complex before dataset volume and domain support justify it.

### 3.3 Uncertainty and domain support

Prediction output keeps three concepts separate:

- **Measurement uncertainty:** uncertainty supplied from the reference/measurement procedure; not inferred from the model.
- **Model uncertainty:** spread of the grouped-bootstrap logistic ensemble (or tree ensemble response for Random Forest).
- **Domain status:** checks backend identity, backend version, workload family, missingness and feature ranges against training support. `RiskExample.backend_version` is kept as metadata rather than altering the Phase 6 feature-vector contract. If a model has recorded versions, a missing or unseen version is out of domain; if training had no version records, support is limited and explicitly caveated.

`OUT_OF_DOMAIN` and `INSUFFICIENT_TRAINING_SUPPORT` suppress the decision-facing probability (`p_bad=None`) and require abstention. Limited support is flagged rather than hidden. Bootstrap spread is not described as a calibrated confidence interval.

### 3.4 Evaluation

Reported metrics include Brier score, AUROC, AUPRC, precision, recall, F1 and calibration bins. One-class evaluation subsets yield undefined ranking metrics instead of fabricated values. `paired_group_bootstrap_delta` compares models on the same final-test workload/time groups and reports a descriptive interval; it does not fix dataset shift.

## 4. Phase 8 — diagnostic qualification laboratory

### 4.1 Bell ZZ/XX candidate

`build_bell_probe(pair, basis)` constructs a two-qubit Bell-state circuit with the requested pair as an initial placement hint. `transpile_bell_probe` returns the compiled circuit and a human-auditable operation list. A requested initial layout is not proof that the provider transpiler retained the intended physical qubits: the final layout, actual operations, native entangler and measurement map must be inspected for the selected backend before the probe is used. Qiskit is an optional dependency and this environment did not run the Qiskit path.

`bell_correlations` calculates parity correlations and plug-in standard errors separately for a supplied two-bit count map. It does not perform state tomography or identify a unique fault source.

### 4.2 Structure-matched candidate

`compare_structure` and `require_precompiled_structure_candidate` calculate physical-qubit/edge overlap and a depth ratio. They only screen candidate templates. `build_mirror_probe` creates a `U` followed by `U†` candidate for invertible gate-only Qiskit circuits and rejects measurements, reset, initialize and control-flow instructions. A mirror is not intrinsically predictive of target-workload discrepancy; paired validation is still mandatory.

### 4.3 Workload replay

`run_workload_replay` executes through an injected runner with a fixed shot plan and compares the returned counts with an ideal distribution using the Phase 4 discrepancy and interval code. Replay is intended as a research validation instrument first; it may spend the same QPU resources as the target job.

### 4.4 Qualification

`ProbeEpisode` joins one target reference label to one diagnostic outcome and retains episode/group/workload/backend/noise provenance, cost and partition. `qualify_probe` accepts only `qualification` partition rows. It computes sensitivity, specificity, group-level non-definitive rate and explicit resource-coverage-sufficiency with Wilson intervals. Domain support (`in_domain`) is retained separately and is not used as a proxy for resource coverage. Correlated rows in a group are handled conservatively: all positive episodes in a group must be flagged for the group to count as detected; a group counts as resource-covered only if every included attempt has an explicit `resource_coverage_sufficient=True` assessment. Qualification status is one of:

- `QUALIFIED`: the lower/upper interval criteria, domain coverage and independent-group minimum satisfy the configured criteria.
- `CONDITIONALLY_QUALIFIED`: point estimates satisfy criteria but interval evidence does not.
- `NOT_QUALIFIED`: sufficient independent groups are present but criteria fail.
- `NOT_TESTED`: independent group or class support is insufficient.

Only `QUALIFIED` records are policy eligible. Qualification data are not final-test data. `joint_detection_summary` calculates observed joint outcomes directly; it makes no independence assumption about probe misses. Resource coverage is explicitly supplied per episode through `resource_coverage_sufficient` and grouped conservatively; it is not inferred from `in_domain`. Missing coverage is not counted as demonstrated. Missing execution/queue timing remains null rather than being imputed to zero.

## 5. Phase 9 — policy and post-diagnostic state machine

The policy keeps screening and diagnostic choice separate. `select_action` first rejects unsupported model domains. The low-risk path returns `PROCEED_WITH_EVIDENCE` with explicit wording that the result is not a full-circuit certificate. Otherwise, it searches only probes with `QUALIFIED` status matching workload family, backend and declared noise domain, and rejects future-dated/expired qualifications. If none exists it returns `WITHHOLD`.

The policy chooses the eligible probe by a transparent conservative evidence-yield-per-shot heuristic: lower sensitivity × lower specificity × lower resource coverage × (1 − upper inconclusive rate), divided by per-episode shots. This uses the qualification metrics named in the blueprint but remains a declared initial heuristic, not a value-of-information optimizer. The decision cost vector includes per-episode shots, circuits, jobs and available execution/queue seconds. Missing time costs remain null.

`post_diagnostic_state` maps results into `ANOMALY`, `NO_ANOMALY_OBSERVED_WITHIN_SCOPE`, `INCONCLUSIVE`, `EXECUTION_FAILED`, `STALE`, or `OUT_OF_DOMAIN`. Failed jobs do not become passes. Passing a probe does not reduce `p_bad`; the blueprint requires a validated conditional-risk update before any such adjustment.

### 5.1 Validation-only threshold selection

`select_threshold` accepts validation episodes only and selects the least-shot threshold whose one-sided lower confidence bound on end-to-end recall meets the target. The event is **screen escalation AND the selected diagnostic flags the positive target**. It is not screening recall alone. The implementation treats non-overlapping workload/time groups as the conservative evaluation unit and counts a positive group as detected only when every positive episode in that group is detected. A selected diagnostic must be marked `QUALIFIED` and in-domain in every evaluation episode; otherwise evaluation fails closed. The frozen threshold stores its validation group IDs and latest timestamp, and `evaluate_frozen_threshold` rejects reused groups or a final test that is not strictly later than validation.

The exact one-sided Clopper–Pearson lower bound is used when SciPy is available. A Wilson fallback is explicitly caveated when SciPy is unavailable. For small independent positive test-group counts, even a perfect observed recall may have a lower bound below the configured target; the correct result is failure to substantiate the target, not a relaxed threshold.

### 5.2 B1–B5 baselines and cost

`compare_b1_to_b5` compares:

- B1: never verify.
- B2: always verify with the same fixed diagnostic family and shot-counting convention.
- B3: age-only threshold.
- B4: calibration-only threshold.
- B5: full workload-aware policy.

B3–B5 thresholds are selected on validation. B2 is the fixed denominator for primary shot savings. Failed/cancelled job cost should be retained in supplied `PolicyEpisode` costs; failure never counts as successful verification. The evaluation reports the complete `CostVector` (`diagnostic_shots`, `probe_circuits`, `jobs`, `execution_seconds`, `queue_seconds`) for Q-SHIELD and the fixed B2 denominator. Execution/queue totals remain null if any selected episode lacks those measurements; they are not imputed.

## 6. Phase 10 — Sentinel audit and hypothesis evaluation

`run_sentinel_audit` has two explicit modes:

- `simulation_all`: every candidate episode must have an independent label and is audited.
- `hardware_random_audit`: a deterministic seeded sample is selected with distinct rates for policy-bypassed and escalated episodes; each included observation retains its inclusion probability.

Weighted totals and screening metrics use Horvitz–Thompson weights. The point estimate does not solve cluster dependence; confidence intervals for a research report must be grouped by workload/time unit. The hardware mode does not submit jobs and requires that the independent reference outcomes already exist.

`audit_sample_size_for_positive_groups` computes the binomial planning count for a desired chance of observing a minimum number of positives given a known prevalence assumption. It is not a power calculation and assumes independent episodes.

`domain_holdout_manifest` creates deterministic workload/backend/noise holdout manifests. The final evaluation matrix should include H1, H2 and H3; B1–B5; feature and uncertainty ablations; per-tier diagnostic operating characteristics; joint diagnostic dependence; temporal and regime-change holdouts; and the cost vector. The current H1 helpers train/evaluate the model families; H3 requires paired final-test Bell/structure episodes. H2 is evaluated by the Phase 9 validation-frozen policy test and independent Sentinel evidence.

## 7. Phase 11 — conditional hardware validation

This environment did not authenticate with IBM Quantum or any provider. `qshield.backend.hardware` provides a narrow boundary only: an already-authenticated caller-supplied backend must be accompanied by a `HardwareAuthorization` that names the exact backend, approval, expiry, budget reference, maximum jobs and maximum total shots. `HardwareBudget` checks and records each authorized job/shot spend before `submit_authorized` calls the supplied backend.

A pinned IBM Runtime sampler adapter and an IBM backend-properties calibration adapter are now implemented as explicit caller-injected boundaries; details and examples are in `docs/phase7_12/IBM_RUNTIME_ADAPTER.md`. They do not create credentials or authenticate on import. The sampler uses the pinned Runtime 0.49.0 `SamplerV2` API and must be migrated deliberately if the SDK pin changes. The calibration adapter normalizes public backend properties to Phase 3 records and preserves resource IDs/timestamps/missingness. Both are unit-tested with fakes, but not verified against a live SDK/provider in this environment. Before a real experiment, obtain team/reviewer approval, confirm provider terms and QPU budget, freeze the benchmark/shot/audit protocol, archive target properties and physical layouts, and preserve every job ID and lifecycle timestamp. Hardware results must remain in their own store and never be pooled with simulator results.

## 8. Phase 12 — dashboard, reproducibility and report

`EvidenceReport` is a versioned Pydantic report container with JSON and deterministic key/value CSV exports. It keeps provenance class, workload record, calibration evidence, feature vector, risk assessment, qualifications, decision, diagnostic result, stationarity and costs as separate fields.

`dashboard/app.py` provides six Streamlit sections: Overview, Workload Mapping, Calibration Intelligence, Risk Intelligence, Diagnostic Centre and Evidence Report. It only reads an uploaded archived evidence JSON. It has no provider integration and does not generate simulated or measured results. The dashboard is isolated as a pinned optional dependency (`streamlit==1.67.0`) via `python -m pip install -e ".[dashboard]"`; Streamlit runtime launch remains unverified in this offline environment. Headless tests exercise JSON validation, all six sections, provenance displays, empty/error states, and JSON/CSV export contracts without pretending to test Streamlit itself.

The blueprint source file is archived at `research/blueprint/QSHIELD_2_1_Comprehensive_Research_and_Development_Blueprint.md` for provenance. Experiment scripts, configurations, seeds, outputs, model artifacts and environment manifest should accompany all future reports.

## 9. Commands

Run all dependency-independent tests:

```bash
PYTHONPATH=src pytest -q
python -m compileall -q src dashboard experiments
```

Calibration forecasts:

```bash
python experiments/phase7_12/run_calibration_forecasts.py \
  --input data/processed/calibration.jsonl --backend BACKEND \
  --resource qubit:4 --property T1 --prediction-time 2026-11-29T12:00:00+00:00 \
  --horizon-seconds 3600 --output artifacts/reports/calibration_forecast.json
```

Train and evaluate a risk model with four-way chronological groups:

```bash
python experiments/phase7_12/run_risk_model.py \
  --input data/processed/risk_examples.jsonl --model-kind logistic \
  --output artifacts/reports/phase7_risk_model.json
```

Run the H1 comparison and optional paired H3 comparison:

```bash
python experiments/phase7_12/run_hypothesis_evaluation.py \
  --risk-jsonl data/processed/risk_examples.jsonl \
  --h3-jsonl data/processed/paired_probe_final_test.jsonl \
  --output artifacts/reports/hypotheses.json
```

Qualify probes from paired qualification partition rows only:

```bash
python experiments/phase7_12/run_probe_qualification.py \
  --input data/processed/probe_qualification.jsonl --qualification-id q-probe-001 \
  --minimum-groups 20 --output artifacts/reports/probe_qualification.json
```

Choose policy threshold on validation and evaluate the frozen policy on later final-test data:

```bash
python experiments/phase7_12/run_policy_evaluation.py \
  --validation data/processed/policy_validation.jsonl \
  --test data/processed/policy_final_test.jsonl \
  --diagnostic-family bell_zz_xx --target-recall 0.90 \
  --output artifacts/reports/policy_b1_b5.json
```

Run Sentinel audit (simulation mode expects a reference label for every episode):

```bash
python experiments/phase7_12/run_sentinel_audit.py \
  --input data/audit/sentinel_candidates.jsonl --mode simulation_all \
  --output artifacts/reports/sentinel_audit.json
```

Create a hardware readiness checklist only (no connection/job):

```bash
python experiments/phase7_12/run_hardware_readiness.py \
  --backend BACKEND --authorization-reference TEAM-APPROVAL-ID \
  --max-jobs 5 --max-shots 10000 \
  --output artifacts/reports/hardware_readiness.json
```

Optional dashboard after installing the pinned dashboard extra:

```bash
python -m pip install -e ".[dashboard]"
streamlit run dashboard/app.py
```

## 10. Data contract examples

### Risk-example JSONL row

```json
{
  "episode_id": "episode-001",
  "group_id": "linear-backend-day-window-01",
  "workload_family": "linear_entangler",
  "backend_version": "backend-target-version",
  "timestamp": "2026-11-29T10:00:00+00:00",
  "label": 1,
  "measurement_uncertainty": 0.02,
  "feature_vector": {
    "schema_version": "1.0.0",
    "workload_id": "workload-001",
    "backend_name": "backend-name",
    "prediction_time": "2026-11-29T10:00:00+00:00",
    "features": []
  }
}
```

The label is an independent definite reference label (`1` degraded, `0` within tolerance) and never part of the feature vector. The empty `features` list above is only a structural illustration; a training record needs numeric supported features.

### Probe qualification JSONL

Each line must validate as a `qshield.qualification.core.ProbeEpisode`, with target `ReferenceLabel`, `DiagnosticOutcome`, `CostVector`, target reference ID and diagnostic result ID. `partition` must be `qualification` to create a qualification record and `final_test` for the paired H3 comparison.

### Sentinel JSONL

Each line validates as `SentinelCandidate`: unique episode/group IDs, action/bypassed flags and an independently established 0/1 reference label. The label is mandatory for any selected audit row. In real hardware work, preserve the actual inclusion probability and audit protocol with the stored observations.

## 11. Limitations and decisions

1. The blueprint asks for optional Random Forest only where dataset size supports it; small model implementations are provided, but no real-data sufficiency review is possible here.
2. The current group-level recall confidence bound treats group as the positive evaluation unit and uses conservative all-positive-episodes-detected logic. A formal study must justify group definitions and account for residual correlation across groups.
3. Wilson qualification intervals are applied to group-collapsed outcomes, but more advanced cluster-robust intervals may be required if clusters remain dependent.
4. Sensitivity and noise holdouts are inherited from the Phase 5/6 experiment framework. Crosstalk is not claimed unless a custom context-dependent simulator explicitly implements it.
5. Bell and mirror construction helpers are not simulator-verified in this environment. A transpiler initial layout is a request, not proof of final physical placement.
6. No probe may be operationally selected until qualification records are supported by held-out real or explicitly synthetic paired data and scope-matched to the target.
7. No universal freshness horizon is hardcoded. Qualification expiry and evidence age must be estimated from a specific backend/workload study.
8. The first diagnostic selector is a transparent heuristic; a value-of-information policy is not implemented.
9. The dashboard is a static evidence viewer, not a live monitoring or job execution interface.
10. No QPU execution, calibration collection, hardware transfer result or final scientific performance claim is included.

## 12. Formal integration decision

The remaining-phase software components are additive and are not required for Phase 0–6 imports. The project can be installed and tested without IBM credentials. Research exit gates remain open until actual datasets satisfy the protocol. See `reports/PHASE7_12_GATE.md` for the evidence ledger and formal gate decision.

## 13. Post-implementation analytic feasibility execution (synthetic only)

After the initial Phase 7–12 software gate report, the dependency-independent analytic feasibility script was added at `experiments/validation/run_analytic_toy_feasibility.py`. It executes the blueprint parity-accumulation counterexample with finite-shot binary counts, then exercises the risk, qualification, policy, Sentinel and calibration-forecast interfaces. It is not Qiskit/Aer and has no compiled quantum circuit.

Two independent seeds (`20261129`, `20261201`) were run with 1,800 generated episodes each. The feature, target-label, probe proxy and report artifacts are stored in `artifacts/reports/validation/analytic_toy_seed20261129/` and `...seed20261201/`. The detailed metrics and caveats are in `reports/PHASE7_12_SYNTHETIC_FEASIBILITY_SUPPLEMENT.md`.

The key result is a policy instability warning: B5 failed the target end-to-end recall lower-bound constraint in the first seed and passed in the second; B4 met the target in both. Therefore no stable H2 claim is made. The H1 model ranking was directionally consistent inside the declared synthetic DGP, but a model-conditioned sensitivity feature is derived from the same DGP and may make the toy task unusually learnable. The proxy H3 comparison is intentionally not treated as a physical diagnostic result.

`src/qshield/simulation/analytic_toy.py` contains the explicit toy-process and finite-shot label helpers. `tests/unit/test_analytic_toy_validation.py` protects the blueprint parity relation and indeterminate-label behavior. Qiskit/Aer installation was attempted using the existing exact pins in an isolated environment but blocked by package-index DNS failure; no alternate pins were installed.

**Updated interpretation:** Phases 7–10 have additional synthetic feasibility execution, but their research exit gates remain open. The Phase 8 physical diagnostic gate, real independent Sentinel evaluation, Phase 11 backend validation and Phase 12 interactive dashboard/final empirical paper remain outstanding.
