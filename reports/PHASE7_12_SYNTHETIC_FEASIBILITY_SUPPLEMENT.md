# Q-SHIELD 2.1 — Synthetic Feasibility Supplement for Phases 7–10

**Evidence class: SYNTHETIC ANALYTIC MONTE CARLO ONLY**  
**Study IDs:** `QSHIELD-ANALYTIC-TOY-PHASE7-10-001`  
**Seeds:** `20261129`, `20261201`  
**Research gate:** OPEN

## 1. Purpose and strict interpretation

This supplement records two executions of an analytic binary-parity toy process to exercise the Phase 7–10 software contracts. It uses the blueprint's parity-accumulation relation

\[
q_m=\frac{1-(1-2p)^m}{2}
\]

for independent binary error opportunities. It is **not** Qiskit, Qiskit Aer, a physical quantum-circuit simulation, an IBM backend, or hardware evidence. It cannot qualify an actual Bell circuit or structure-matched quantum probe, demonstrate QPU risk prediction, or close H1/H2/H3.

The local runtime lacked Qiskit, Qiskit Aer and Streamlit. An isolated installation attempt using the exact repository pins (`qiskit==2.6.2`, `qiskit-aer==0.18.4`) failed because DNS/network access to the package index was unavailable. No alternate package versions were substituted and no repository pins were changed.

## 2. Declared synthetic data-generating process

Each seed generated 1,800 workload episodes. The hidden error opportunity probability `p` was sampled log-uniformly on [0.0005, 0.03]; the opportunity count `m` was sampled uniformly from integers 1 to 80. The latent discrepancy was `D* = q_m`. A noisy calibration estimate `p_hat` was exposed to the feature layer; hidden `p` was never a model feature.

Reference labels used finite-shot Bernoulli counts and the K=2 Weissman radius at confidence level 95%, with `epsilon=0.05` and 32,768 shots per reference. Labels were assigned as:

- `DEGRADED` when the lower interval bound exceeded epsilon;
- `WITHIN_TOLERANCE` when the upper interval bound was at or below epsilon;
- `INDETERMINATE` otherwise.

Indeterminate records were retained in the generated dataset but excluded from binary risk-model training. One synthetic episode was defined as one independent `group_id` for this toy study. This independent-unit assumption is built into the generator and should not be copied to hardware analyses without justification.

The two diagnostic objects are deliberately named proxies:

- `bell_local_parity_proxy`: a one-opportunity Bernoulli parity check. It is **not** a prepared Bell state and does not implement ZZ and XX measurements.
- `structure_parity_proxy`: the analytic parity-accumulation model at target opportunity depth. It is **not** a compiled mirror/Clifford circuit and has no native-gate or physical-mapping evidence.

Both proxy outcomes use 32,768 Monte Carlo shots. The cost model counts only declared proxy shots/circuits/jobs; execution and queue time are missing, not fabricated.

## 3. Chronology and leakage controls

The definite-label examples were split by strictly ordered `group_id` time windows into train, calibration, validation and final-test partitions (50/15/15/20%). The feature transform was fitted on train only; Platt calibration used the separate calibration partition. H1 comparisons use a common final-test set. Paired H1 bootstrap resampling uses group IDs.

Diagnostic qualification uses only train plus calibration groups. Validation groups are excluded from qualification. H3 paired comparison uses the locked final-test groups only; validation probe outcomes are excluded from the H3 evaluation. The policy threshold is selected on validation and frozen before final-test evaluation. The Sentinel simulation audits every final-test episode independent of the policy's escalation decision.

The script emits `split_manifest.json`, `risk_training_examples.jsonl`, `probe_episode_records.jsonl`, raw generator truth, calibration snapshots, environment information, risk models and per-seed reports. Feature vectors do not contain target labels or hidden `p`.

## 4. Reference population and partitions

| Seed | Generated episodes | Degraded | Within tolerance | Indeterminate | Definite episodes | Train | Calibration | Validation | Final test |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20261129 | 1,800 | 1,214 | 427 | 159 | 1,641 | 820 | 246 | 246 | 329 |
| 20261201 | 1,800 | 1,198 | 462 | 140 | 1,660 | 830 | 249 | 249 | 332 |

## 5. Phase 7 — Risk estimation

Final-test metrics are below. These quantify performance on the declared analytic DGP only.

| Seed | Model | AUROC | AUPRC | Brier |
|---|---|---:|---:|---:|
| 20261129 | Age only | 0.4751 | 0.7331 | 0.1917 |
| 20261129 | Calibration only | 0.8459 | 0.9365 | 0.1451 |
| 20261129 | Basic workload-aware | 0.9324 | 0.9720 | 0.0802 |
| 20261129 | Full workload-aware | 0.9532 | 0.9813 | 0.0684 |
| 20261129 | Random Forest candidate | 0.9755 | 0.9911 | 0.0548 |
| 20261201 | Age only | 0.4930 | 0.7506 | 0.1908 |
| 20261201 | Calibration only | 0.8486 | 0.9458 | 0.1387 |
| 20261201 | Basic workload-aware | 0.9546 | 0.9836 | 0.0742 |
| 20261201 | Full workload-aware | 0.9639 | 0.9869 | 0.0666 |
| 20261201 | Random Forest candidate | 0.9660 | 0.9867 | 0.0595 |

Paired group-bootstrap AUPRC differences for full workload-aware versus baseline were positive in both seeds:

| Seed | Comparison | Mean delta | 95% bootstrap interval | Replicates |
|---|---|---:|---:|---:|
| 20261129 | Full − age-only | +0.2481 | [0.1986, 0.3132] | 100 |
| 20261129 | Full − calibration-only | +0.0433 | [0.0198, 0.0693] | 100 |
| 20261129 | Full − basic workload-aware | +0.0091 | [0.0039, 0.0144] | 100 |
| 20261201 | Full − age-only | +0.2325 | [0.1694, 0.2834] | 100 |
| 20261201 | Full − calibration-only | +0.0425 | [0.0258, 0.0600] | 100 |
| 20261201 | Full − basic workload-aware | +0.0034 | [0.0010, 0.0057] | 100 |

**Interpretation limit:** the feature `model_conditioned_predicted_parity_discrepancy` is derived from the declared synthetic model using `p_hat` and `m`. It closely matches the toy DGP by construction. These results demonstrate model/feature-pipeline operation and sensitivity to workload context, not a real-device H1 result or evidence that the same feature will transfer to QPU behavior. Only 100 bootstrap replicates were used for this smoke-level uncertainty summary.

## 6. Phase 8 — Probe qualification proxies

Qualification was based only on train plus calibration groups; each seed provided over 1,000 independent toy groups to the qualification routine.

| Seed | Proxy | Status | Sensitivity (estimate; lower bound) | Specificity (estimate; lower bound) | Inconclusive rate | Resource coverage |
|---|---|---|---|---|---:|---:|
| 20261129 | Local one-opportunity parity | NOT_QUALIFIED | 0.000; 0.000 | 1.000; 0.986 | 0.000 | 1.000 |
| 20261129 | Depth-matched parity | QUALIFIED* | 0.995; 0.987 | 0.985; 0.962 | 0.0075 | 1.000 |
| 20261201 | Local one-opportunity parity | NOT_QUALIFIED | 0.000; 0.000 | 1.000; 0.988 | 0.000 | 1.000 |
| 20261201 | Depth-matched parity | QUALIFIED* | 0.999; 0.993 | 0.981; 0.960 | 0.0065 | 1.000 |

`QUALIFIED*` means only that the code-level qualification criteria passed in the artificial `iid_binary_parity_errors` domain for the analytic proxy. It does not qualify physical Bell, mirror, Clifford, or replay circuits. The local proxy result is a useful counterexample: a local, one-opportunity signal failed to detect the accumulated parity degradation in this constructed model.

## 7. Phase 9 — Selective policy and B1–B5

The policy target was a 90% end-to-end detection recall with a one-sided 95% group-level lower confidence bound. Threshold selection occurred on validation only. Shot saving is reported only when the final-test lower bound meets the target.

| Seed | Baseline | End-to-end recall | One-sided 95% lower bound | Shot saving | Target met? |
|---|---|---:|---:|---:|---|
| 20261129 | B1 never verify | 0.0000 | 0.0000 | — | No |
| 20261129 | B2 always verify | 0.9959 | 0.9807 | 0.0% | Reference |
| 20261129 | B3 age threshold | 0.9385 | 0.9069 | 5.78% | Yes |
| 20261129 | B4 calibration only | 0.9467 | 0.9166 | 12.77% | Yes |
| 20261129 | B5 full Q-SHIELD | 0.9221 | 0.8878 | Not reported | **No** |
| 20261201 | B1 never verify | 0.0000 | 0.0000 | — | No |
| 20261201 | B2 always verify | 0.9960 | 0.9811 | 0.0% | Reference |
| 20261201 | B3 age threshold | 0.9438 | 0.9135 | 5.72% | Yes |
| 20261201 | B4 calibration only | 0.9598 | 0.9328 | 10.24% | Yes |
| 20261201 | B5 full Q-SHIELD | 0.9799 | 0.9582 | 19.28% | Yes |

**Important result:** B5 failed the predeclared bound in one of two seeds. No averaged result is used to mask the failure. The B4 baseline passed in both seeds. This is not stable support for H2; it is evidence that threshold/policy outcomes are sensitive to a small synthetic experiment and warrant larger, independently generated validation studies.

## 8. Phase 10 — Sentinel and H3 proxy comparison

The Sentinel mode `simulation_all` audits every final-test episode, including those the policy bypasses. The generator supplies reference labels regardless of policy action.

| Seed | Audited final-test episodes | Screening recall | Screening precision | Bypassed episodes | Bypassed degraded |
|---|---:|---:|---:|---:|---:|
| 20261129 | 329 | 0.9262 | 0.9417 | 89 | 18 |
| 20261201 | 332 | 0.9839 | 0.9142 | 64 | 4 |

This is a synthetic audit of the generator-known toy population; it does not substitute for independent reference measurements from a policy-bypassed hardware sample.

Paired H3 proxy results use final-test rows only:

| Seed | Final-test pairs | Degraded pairs | Local parity proxy sensitivity | Depth-matched parity proxy sensitivity | 95% group bootstrap interval for difference |
|---|---:|---:|---:|---:|---:|
| 20261129 | 329 | 244 | 0.0000 | 0.9959 | [0.9877, 1.0000] |
| 20261201 | 332 | 249 | 0.0000 | 0.9960 | [0.9880, 1.0000] |

This is a comparison of two mathematical proxies deliberately constructed to represent local versus accumulated parity exposure. It is **not empirical H3 evidence** and must not be cited as Bell-versus-structure-probe performance.

## 9. Calibration forecast baselines and domain support

The synthetic calibration time series contains 90 observations with a gradual trend and Gaussian observation noise. Forecasts were generated as-of each prediction time and compared with 65 later synthetic observations per seed.

| Seed | Method | MAE | RMSE |
|---|---|---:|---:|
| 20261129 | Persistence | 0.000196 | 0.000247 |
| 20261129 | Rolling mean | 0.000167 | 0.000207 |
| 20261129 | Linear trend | 0.000198 | 0.000246 |
| 20261201 | Persistence | 0.000155 | 0.000193 |
| 20261201 | Rolling mean | 0.000152 | 0.000195 |
| 20261201 | Linear trend | 0.000151 | 0.000192 |

These forecast errors only describe the chosen synthetic series. Domain tests returned `OUT_OF_DOMAIN` with no `p_bad` for unseen backend and unseen workload family; feature-range excursions returned `LIMITED_SUPPORT`; excessive missingness returned `OUT_OF_DOMAIN` with no `p_bad`.

## 10. Reproducibility and files

Run from the repository root:

```bash
PYTHONPATH=src python experiments/validation/run_analytic_toy_feasibility.py \
  --episodes 1800 --bootstrap-repetitions 100 --seed 20261129 \
  --outdir artifacts/reports/validation/analytic_toy_seed20261129

PYTHONPATH=src python experiments/validation/run_analytic_toy_feasibility.py \
  --episodes 1800 --bootstrap-repetitions 100 --seed 20261201 \
  --outdir artifacts/reports/validation/analytic_toy_seed20261201
```

Each study directory includes the exact synthetic episodes and feature vectors, separated risk examples, probe records, split manifest, calibration snapshots, model JSON, policy/H1/H3/Sentinel reports, forecast metrics, domain checks, environment record and summary.

## 11. Formal gate decision

| Gate | Status after this supplement |
|---|---|
| Phase 7 model pipeline: dependency-independent synthetic feasibility | **EXECUTED — SYNTHETIC ONLY** |
| Phase 8 actual Bell/structure/replay circuit qualification | **NOT MET** — proxy-only study; no Qiskit compilation or execution |
| Phase 9 policy software and threshold-leakage controls | **EXECUTED — SYNTHETIC ONLY**; B5 target not stable across two seeds |
| Phase 10 synthetic all-episode Sentinel path | **EXECUTED — SYNTHETIC ONLY**; real independent audit not run |
| H1/H2/H3 research hypotheses | **NOT ACCEPTED** — no project-dataset or hardware evidence |
| Phase 11 IBM Quantum hardware validation | **NOT ATTEMPTED** — no authenticated backend, approval or QPU budget |
| Phase 12 interactive Streamlit runtime and final paper | **PARTIAL** — manuscript/dashboard source exists; Streamlit unavailable and paper not empirical/submission-ready |

The Q-SHIELD blueprint's final roadmap phase is Phase 12; it defines no Phase 13. The remaining blockers are evidence and authorization gates, not additional roadmap phases. Do not close the overall research gate based on these analytic toy studies.
