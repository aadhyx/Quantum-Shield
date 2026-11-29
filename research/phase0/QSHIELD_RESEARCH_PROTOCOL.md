# Q-SHIELD 2.1 Research Protocol

**Protocol ID:** `QSHIELD-P0-2026-11-28-v0.1`  
**Team:** Ascendants — Aadhesh M N, Joshitha S S, K Sanjhana  
**Location:** Coimbatore, India  
**Status:** Draft for team sign-off; not yet a locked pre-registration  
**Blueprint date:** 28 November 2026

---

## 1. Purpose and evidence discipline

### Roadmap numbering note

The blueprint describes the roadmap as 13 phases, but its detailed list includes `Phase 4B` in addition to `Phase 0` through `Phase 12`. To preserve the stated 13 top-level phases without deleting work, this protocol treats **Phase 4B as a subphase/acceptance gate within Phase 4**, completed after the Phase 4 label-generation work and before Phase 5 adversarial noise simulation. The stationarity deliverables remain mandatory. This interpretation is explicit and should be confirmed at team sign-off.

Q-SHIELD is a client-side, advisory decision-support framework for deciding whether a quantum workload needs additional verification and which qualified diagnostic is relevant to that workload. The research contribution is the measured trade-off between degradation detection and verification cost. The project does not claim to invent calibration drift detection, calibration forecasting, Bell-pair testing or application-aware benchmarking.

The project must preserve these evidence classes:

| Evidence class | Meaning | Permitted claim |
|---|---|---|
| Proposal baseline | Present in the original proposal or consolidated blueprint | Design intent only |
| Engineering recommendation | Proposed implementation choice | Must be labelled proposed until implemented and tested |
| Synthetic simulation | Reproducible result under a specified artificial model | Only a claim about that model and its assumptions |
| Unverified capability | Proposed but not implemented or validated | No performance claim |
| Hardware evidence | Actual job and measurement from a physical backend | Backend- and sample-bounded claim only |

**Controlling principle:** evidence must bound the claim. A calibration forecast is not circuit correctness; a risk score is not fault diagnosis; a Bell-pair pass is not a full-circuit certificate; a simulation is not hardware generalization; and missing evidence is not a reliability result.

## 2. Research question and hypotheses

### Research question

Can a workload-aware policy use calibration history and lightweight, circuit-relevant diagnostics to reduce verification cost while retaining a pre-specified ability to detect degraded quantum-circuit executions?

### Hypotheses

- **H1 — Workload-aware ranking:** combining calibration history with circuit-exposure features ranks risky workload/backend pairs better than calibration age alone. The primary comparison is workload-aware risk against age-only and calibration-only baselines.
- **H2 — Selective verification:** at a fixed target for end-to-end degraded-workload detection, selective verification uses fewer diagnostic shots than the frozen always-verify baseline.
- **H3 — Structure-matched evidence:** within a qualified workload/noise domain, a structure-matched probe provides more useful workload-specific evidence than a generic Bell-pair check alone.

A null result or failure to beat a baseline is scientifically reportable and must not be hidden.

## 3. Workload episode and units of analysis

Define one workload episode as:

`E_i = (W_i, B_i, t_pred_i, t_exec_i, H_i, N_i, R_i)`

where:

- `W_i` is the source circuit and its actual transpiled workload, including physical mapping, ordered operations and measurement map;
- `B_i` is the backend or explicitly named simulator target and version;
- `t_pred_i` and `t_exec_i` are prediction and execution times, kept distinct;
- `H_i` is the calibration evidence available as of prediction time;
- `N_i` is the reference shot count and, where applicable, the per-block shot plan;
- `R_i` is the provenance record, including noise instance/seed or hardware job identifiers.

**Unit distinction:** a shot is one categorical measurement sample. A shot is not an independent workload episode. Repeated shots from one circuit execution, repeated circuits in the same calibration window, or probes paired to one target execution must not be counted as independent episodes. Statistical uncertainty for policy and recall claims must be computed over episodes and grouped by workload/time window where dependence is plausible.

All target/probe executions generated under the same synthetic noise instance remain paired and stay in the same data partition.

## 4. Scientific target and discrepancy labels

For a tractable benchmark with a known ideal distribution, define:

`D*(W,t) = TVD(P_ideal, P_device(. | W,t))`

`D_hat_N(W,t) = TVD(P_ideal, P_hat_N)`

`TVD(P,Q) = 0.5 * sum_z |P(z) - Q(z)|`

`D*` is the underlying discrepancy and is not directly observed. `D_hat_N` is an empirical finite-shot estimate. The target event is `D* > epsilon`; it is not a universal definition of quantum correctness.

### Proposed initial threshold and supported scope

For the initial small-circuit reference suite only, propose:

- `epsilon = 0.05` for full computational-basis distribution TVD;
- `alpha = 0.05` for a nominal 95% confidence level;
- initial full-distribution support of 1–4 measured qubits (`K = 2^n`, hence `K <= 16`);
- primary reference budget `N = 16,384` shots per episode.

The `0.05` threshold is a starting benchmark threshold used in the blueprint's finite-shot stress analysis, not a universal quantum-reliability threshold. Before a benchmark family is admitted, confirm that the same full-distribution metric and threshold have an appropriate scientific interpretation for that family. If not, define a separately named observable/proxy and separate label; never call a proxy full-distribution TVD.

### Conservative Weissman baseline

Use the blueprint's conservative radius as the first reference method:

`r_N = sqrt((ln(2^K - 2) + ln(1/alpha)) / (2N))`

`L_D = max(0, D_hat_N - r_N)`

`U_D = min(1, D_hat_N + r_N)`

The resulting interval is `[L_D, U_D]`. It is based on independent categorical shots from one stationary distribution and a known outcome alphabet. It must not be applied blindly to an execution that changes distribution over time. The method is deliberately conservative; label yield and indeterminate rate are first-class report fields.

### Label rule

| Label | Rule | Interpretation |
|---|---|---|
| `DEGRADED` | `L_D > epsilon` | Evidence supports discrepancy above threshold |
| `WITHIN_TOLERANCE` | `U_D <= epsilon` | Evidence supports discrepancy at or below threshold |
| `INDETERMINATE` | `L_D <= epsilon < U_D` | Available finite-shot evidence cannot resolve the threshold |

Never coerce `INDETERMINATE` into either binary class. Report its rate by benchmark, shot budget, distribution shape and noise scenario. For synthetic experiments, retain the exact generator-side `D* > epsilon` indicator separately from the finite-shot reference label so the label procedure itself can be evaluated.

## 5. Shot-feasibility decision

For `epsilon = 0.05` and `alpha = 0.05`, the sufficient shot count for the blueprint's conservative radius to be no greater than `epsilon/2` is:

`N >= 2 * (ln(2^K - 2) + ln(1/alpha)) / epsilon^2`

The proposed 1–4-qubit scope has `K = 2, 4, 8, 16`. Its maximum sufficient count is 11,269 at `K=16`; 16,384 primary shots provide a calculated radius of approximately 0.02074, below 0.025. This makes the proposed initial scope computationally tractable under the conservative baseline.

Five qubits (`K=32`) require 20,142 shots under the same sufficient-radius criterion. Six qubits (`K=64`) require 37,886. Those sizes are excluded from the initial primary full-distribution suite at 16,384 shots. The full table is generated in `reports/shot_feasibility.csv`.

Use `[1,024, 4,096, 16,384, 65,536]` as a **simulation/statistical stress grid**. The primary reference label uses 16,384 shots for the initial supported suite. A lower-budget run may be retained as a sensitivity experiment but does not replace the primary label. Do not translate these simulation budgets into a hardware promise; hardware shot limits and approved budget are backend-dependent and remain unset until Phase 11 planning.

## 6. Positive episode and recall definitions

For synthetic data, the ground-truth positive episode is the generator-defined event `D* > epsilon`. This is available because the synthetic distribution is known. Finite-shot `DEGRADED`/`WITHIN_TOLERANCE`/`INDETERMINATE` labels are evaluated separately against that known event.

For measured data, a confirmed positive reference episode requires an independently obtained, statistically valid reference label. Indeterminate reference episodes remain explicitly unresolved. Report the indeterminate fraction and do not make a high-recall claim by silently dropping unresolved cases. Where hardware reference ambiguity remains, provide conservative sensitivity bounds or withhold the recall claim.

The proposed target is:

`r0 = 0.90`

The binding policy metric is **end-to-end recall**:

`P(screen escalates AND selected qualified diagnostic flags | target degraded)`

Screening recall alone is not the project success metric. Do not multiply screening recall by probe sensitivity unless the corresponding conditional-independence/constant-sensitivity assumptions are supported. Estimate the joint event directly from paired held-out episodes.

Use a one-sided 95% lower confidence bound for the acceptance check. With zero misses among `n` independent degraded episodes, the exact one-sided 95% Clopper–Pearson lower bound is `0.05^(1/n)`. At least 29 independent positive episodes, all detected, are needed for this lower bound to exceed 0.90. This is a best-case minimum, not a powered sample-size plan. Correlation, missed detections, workload diversity and indeterminate labels increase the required evidence.

## 7. Benchmark and noise registry

The initial candidate benchmark families are listed in `configs/benchmark_noise_registry.yaml`:

- Bell pair (2 qubits);
- GHZ (3 qubits);
- parity/repetition (2–4 qubits);
- linear entangling (3–4 qubits);
- ring interactions (3–4 qubits);
- small QFT (2–4 qubits);
- small Grover (2–4 qubits);
- selected Clifford circuits (1–4 qubits).

These are candidates, not a claim that every circuit in every family has been implemented. Each registered circuit must preserve source circuit, compiled circuit, transpiler configuration/seed, actual physical operands, measurement map and ideal reference-generation method.

Retain scenario IDs from the blueprint:

- `S0` stable noise;
- `S1` gradual gate-error increase;
- `S2` sudden gate-error increase;
- `S3` one-coupler degradation;
- `S4` readout degradation;
- `S5` T1/T2 deterioration;
- `S6` multiple resources degraded;
- `S7` temporary spike followed by recovery.

Retain mechanism IDs `N1`–`N7`: independent depolarizing, readout, thermal relaxation, coherent over-rotation, localized edge degradation, context-dependent/crosstalk (only when the simulator/custom model supports it), and temporal drift. Record explicitly which mechanisms are implemented and which are held out. A simulator's absence of crosstalk support must be reported as unsupported, not approximated silently.

## 8. Data partition and leakage prevention

### Primary split

Use chronological contiguous windows, not a random row split:

- earliest 60% of eligible windows: training;
- next 20%: validation;
- latest 20%: locked final test.

All episodes sharing a target/probe noise instance, execution block, calibration window or other declared grouping unit must remain in one partition. The exact timestamp/window boundaries and grouping identifiers must be written to the signed pre-registration before data generation/evaluation. Do not shuffle rows across time.

### Threshold and model selection

Choose risk thresholds, model hyperparameters, calibration settings, feature variants and policy settings using training/validation data only. Freeze them before opening final-test labels. Any change after test inspection creates a new version and requires a new untouched test set.

### Separate challenge holdouts

In addition to the primary chronological test, create explicit holdouts for unseen noise parameters, noise mechanisms, workload families, physical mappings and later temporal windows. These challenge sets are separately named and not silently merged into the primary test score. If the chronological training period contains no positives, report insufficient positive-class support and do not claim learned degraded-class detection.

## 9. Hypothesis metrics and evaluation plan

### H1 — ranking and probability quality

Primary comparison: workload-aware risk against age-only and calibration-only baselines on the same held-out episodes. Report AUPRC, AUROC, Brier score, precision, recall and calibration plots. AUPRC is particularly important when degraded episodes are uncommon. Report performance by workload family, mapping, backend/simulator version and time window.

### H2 — selective verification

Primary requirements:

1. the one-sided 95% lower confidence bound for end-to-end recall is at least `r0=0.90`;
2. diagnostic shot saving is measured against a pre-frozen always-verify portfolio;
3. the complete cost vector is reported: `[N_shots, N_probe_circuits, N_jobs, T_execution, T_queue]`;
4. the same episode set, diagnostic definitions, shot-counting convention and portfolio denominator are used for all compared policies.

Primary shot-saving metric:

`Saving = 1 - N_shots(Q-SHIELD) / N_shots(B2 always-verify)`

Failed and canceled jobs still incur recorded cost and are not successful verification. Do not change the B2 denominator after test outcomes are visible.

### H3 — structure-matched versus Bell-only evidence

Pair target and probe episodes under the same declared noise instance. The proposed primary H3 outcome is the **paired difference in target-degradation sensitivity** between the structure-matched probe and Bell-only probe on the same held-out degraded target episodes at the same diagnostic-shot budget. Report a confidence interval for this difference using workload/time grouping where dependence exists. Specificity, inconclusive rate, evidence coverage, total cost and overlap of misses are secondary required outcomes. Do not assume independent misses or infer target validity from structural resemblance alone. Qualification is restricted to the workload/noise/backend domain in which held-out evidence supports it.

## 10. Baselines and primary always-verify portfolio

Freeze the following baseline definitions:

| ID | Baseline | Definition |
|---|---|---|
| B1 | Never verify | No diagnostic shots. Unsupported/out-of-domain episodes are still reported as abstentions rather than being converted into reliability passes. |
| B2 | Always verify | Fixed family-matched diagnostic panel on every in-scope episode: Bell ZZ and XX plus one predeclared structure-matched candidate. Fixed shot plan and cost convention. Workload replay is excluded from the primary routine portfolio because it may duplicate target-workload cost; it may be reported as a separate research-only cost comparison. |
| B3 | Age threshold | Fixed calibration-age threshold chosen on validation only, with identical evidence timing. |
| B4 | Calibration-only | Calibration history without workload feature set. |
| B5 | Full Q-SHIELD | Supported workload features, calibrated risk, qualified diagnostic selection and complete policy. |

For the initial simulation study, propose 4,096 shots for each Bell basis (ZZ and XX) and 4,096 shots for the structure-matched candidate. The resulting B2 panel is 12,288 diagnostic shots per supported episode, before any other costs. This is a proposed comparison convention, not a claim of optimal probe budgets. If the selected benchmark/probe needs a different valid measurement plan, document and freeze a versioned family-specific portfolio before final evaluation.

Episodes without a candidate structure-matched template are marked unsupported for that panel and counted in coverage reporting; do not silently substitute a different probe or count absent work as zero cost. An optional all-diagnostics portfolio including replay may be reported separately but cannot replace B2.

## 11. Temporal stability and multiple windows

Preserve batch- or block-level counts where possible. Report pooled aggregate output discrepancy and within-execution temporal variation separately. A pooled distribution may correctly estimate the aggregate mixture while hiding non-ideal constituent blocks.

For the initial multi-window stationarity study, predeclare the number of windows and apply a family-wise correction (Bonferroni is the conservative baseline: per-window `alpha = 0.05 / m` for `m` planned comparisons). Use stationary-i.i.d. Weissman intervals only within blocks whose sampling assumptions are defensible. Mark nonstationary or unresolved episodes explicitly.

## 12. Audit and sample-size feasibility

The evaluation must obtain reference outcomes independently of the policy's decision to verify. In simulation, retrospectively evaluate all candidate episodes. For physical hardware, randomly audit some workloads the policy would otherwise pass, preserve inclusion probabilities, and use sampling-weighted estimates where rates differ.

The blueprint's audit planning calculation estimates episodes needed for a 95% probability of observing at least 29 degraded episodes, assuming independent episodes and known prevalence:

| Assumed degraded prevalence | Audit episodes | Expected degraded episodes |
|---:|---:|---:|
| 1% | 3,834 | 38.34 |
| 5% | 763 | 38.15 |
| 10% | 379 | 37.90 |
| 20% | 187 | 37.40 |

This is not a complete power analysis and does not account for correlation, missed diagnoses, indeterminate labels, multiple workload families or changing prevalence. It exposes the likely scale of an adequately audited hardware study; it does not promise feasibility.

## 13. Claims policy

Permitted only when supported:

- controlled simulator response matches the specified synthetic perturbations;
- calibration forecasts achieve stated metrics on future snapshots;
- an individual probe has held-out target-workload qualification in a stated domain;
- end-to-end recall and cost satisfy the frozen held-out criteria;
- physical-backend results are backed by actual job records and appropriate uncertainty statements.

Not permitted:

- claiming all real QPU failure mechanisms are detected;
- treating good calibration forecasts as proof of circuit correctness;
- treating a Bell or structure-matched probe as a certificate for the full circuit;
- treating screening recall as end-to-end recall;
- treating Aer/synthetic results as hardware validation;
- treating a low risk probability as a guarantee;
- claiming recalibration, error correction, quantum advantage or guaranteed success.

## 14. Configuration and provenance requirements

Before the first experiment, freeze and version:

- experiment ID, benchmark suite, seeds, episode grouping, timestamps and split boundaries;
- backend/simulator identity, version, target and supported instructions;
- epsilon per benchmark/metric, confidence level, interval method, shot budgets, indeterminate rule and multiple-window correction;
- noise families, parameter ranges, temporal schedule, correlations/context assumptions and holdout assignments;
- feature/model version, training windows, hyperparameters and uncertainty methods;
- recall target, diagnostic portfolio, costs, freshness rule, abstention rules and post-test outcomes.

Preserve raw provider responses, raw counts, derived data lineage, explicit units, missingness, failed/canceled jobs, timestamps, random seeds, package versions, transpiler configuration and model/policy versions. Never replace raw records with normalized values.

## 15. Change control and sign-off

This protocol is a proposed v0.1 design until all team members review and sign `reports/PHASE0_GATE.md`. Any change to epsilon, label definition, benchmark scope, shot plan, split, positive episode, `r0`, B2 portfolio or primary metrics must be recorded with a rationale and a new protocol version before final-test inspection.

**Phase 0 exit gate:** every quantity, unit, label, threshold and evaluation unit is defined; sample-size and shot-feasibility analysis is documented; the three team members have approved the locked version. Until sign-off, Phase 0 is **prepared but not passed** and no later phase may treat these candidate values as frozen.
