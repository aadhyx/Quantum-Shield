# Q-SHIELD 2.1

## Comprehensive Research & Development Blueprint

**Workload-Aware Selective Verification for Reliability Assessment of Noisy Quantum Circuits**  
**Quantum Stability and Hardware Integrity Evaluation through Lightweight Diagnostics**

**Team Ascendants**  
Aadhesh M N | Joshitha S S | K Sanjhana  
Coimbatore, India

---

## Conversion and fidelity notes

- Source: the 34-page PDF supplied in this conversation.
- The selectable text from every page is retained below in page order, preserving line breaks and column spacing in text blocks.
- A high-resolution image of each original page is included immediately after its text. These page images preserve diagrams, charts, graphical labels, layout, and any material that is not represented in the PDF text layer.
- Tables and equations remain in their extracted text form and can be checked against the matching source-page image.
- Page headers and footers are retained as extracted from the original.

## Contents by source page

1. [Page 1](#page-01)
2. [Page 2](#page-02)
3. [Page 3](#page-03)
4. [Page 4](#page-04)
5. [Page 5](#page-05)
6. [Page 6](#page-06)
7. [Page 7](#page-07)
8. [Page 8](#page-08)
9. [Page 9](#page-09)
10. [Page 10](#page-10)
11. [Page 11](#page-11)
12. [Page 12](#page-12)
13. [Page 13](#page-13)
14. [Page 14](#page-14)
15. [Page 15](#page-15)
16. [Page 16](#page-16)
17. [Page 17](#page-17)
18. [Page 18](#page-18)
19. [Page 19](#page-19)
20. [Page 20](#page-20)
21. [Page 21](#page-21)
22. [Page 22](#page-22)
23. [Page 23](#page-23)
24. [Page 24](#page-24)
25. [Page 25](#page-25)
26. [Page 26](#page-26)
27. [Page 27](#page-27)
28. [Page 28](#page-28)
29. [Page 29](#page-29)
30. [Page 30](#page-30)
31. [Page 31](#page-31)
32. [Page 32](#page-32)
33. [Page 33](#page-33)
34. [Page 34](#page-34)

---

<a id="page-01"></a>
## Source page 1

### Extracted text

`````text
                                                  Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT




                   Q-SHIELD 2.1
  COMPREHENSIVE RESEARCH & DEVELOPMENT BLUEPRINT

    Workload-Aware Selective Verification for
Reliability Assessment of Noisy Quantum Circuits
  Quantum Stability and Hardware Integrity Evaluation through Lightweight Diagnostics


                              TEAM ASCENDANTS
                     Aadhesh M N | Joshitha S S | K Sanjhana
                                   Coimbatore, India




                TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 1
`````

### Original page image

![Q-SHIELD 2.1 - source page 1](QSHIELD_2_1_assets/page-01.jpg)

---

<a id="page-02"></a>
## Source page 2

### Extracted text

`````text
                                                                          Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT




Q-SHIELD 2.1 consolidated architecture. All stages are proposed components; no end-to-end implementation is claimed.

                              Prepared 28 November 2026 | Consolidation of the proposal and this chat




                                 TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 2
`````

### Original page image

![Q-SHIELD 2.1 - source page 2](QSHIELD_2_1_assets/page-02.jpg)

---

<a id="page-03"></a>
## Source page 3

### Extracted text

`````text
                                                                               Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT




Document status and evidence discipline
    Purpose of this document
    This is the consolidated implementation and research blueprint for Q-SHIELD. It combines the seven-page proposal supplied
    by Team Ascendants, the initial development roadmap, two rounds of adversarial review, the revised Q-SHIELD 2.0
    architecture, and the additional synthetic stress tests that produced Q-SHIELD 2.1 refinements.


    Evidence class                                                      Meaning in this document
                                                                        A statement or design already present in QuantumShield.pdf,
    Proposal baseline
                                                                        dated 26 November 2026.
                                                                        A proposed implementation decision developed during the
    Engineering recommendation
                                                                        planning discussion. It is not an experimental result.
                                                                        A reproducible mathematical / Monte Carlo result generated from
    Synthetic simulation result                                         specified artificial distributions or noise models. It is not IBM
                                                                        hardware evidence and not necessarily a Qiskit Aer experiment.
                                                                        A feature that is proposed but has not yet been implemented or
    Unverified capability
                                                                        validated.
                                                                        Only actual jobs and measurements from a physical backend. No
    Hardware evidence
                                                                        such jobs are claimed in this document.


    Important correction to the earlier simulation artifact
    During consolidation, the first policy-stress script was inspected and found to select its threshold from the same test episodes it
    evaluated. That is test-label leakage. Its reported policy numbers are superseded. The accompanying Q-SHIELD 2.1
    simulation package reruns the policy test with a distinct validation dataset and a frozen threshold. The corrected results are
    used here.




Executive summary
Q-SHIELD is a client-side, advisory decision-support framework intended to help a quantum workload owner decide
whether additional hardware verification is worth its QPU cost, and which diagnostic is relevant to a particular transpiled
workload. Its central contribution is the measured detection-versus-verification-cost trade-off, not the invention of
calibration drift detection, gate-error forecasting or Bell-state testing.
The original proposal combines circuit metadata, time-stamped calibration history, short-horizon risk estimates and
selectively scheduled diagnostics. The revised plan keeps that research question and the three original hypotheses, but
adds safeguards required for statistically defensible evidence: finite-shot-aware labels, execution-stationarity checks,
workload-sensitivity analysis, probe qualification, an independent Sentinel audit panel, end-to-end detection evaluation,
regime-change abstention and explicit post-diagnostic states.
The recommended development order is evidence-first. Build the statistical and diagnostic feasibility laboratory before the
main ML classifier or dashboard. The project should start with small, classically tractable circuits and one accessible
backend or a simulation-only development environment. Real-hardware claims must remain separate from Aer and other
synthetic results.


The most important design principle
    Evidence must bound the claim
    Never allow a downstream component to make a stronger claim than the evidence supplied by the upstream component.
    Calibration forecasting is not circuit correctness; a risk score is not fault diagnosis; a Bell-pair pass is not a full-circuit
    certificate; simulation is not proof of hardware generalization; and a dashboard must not convert missing evidence into a
    reliability claim.



Document map
      Part I - Original proposal baseline and research boundaries
      Part II - Evolution of the development plan and initial 12-phase roadmap
      Part III - Adversarial failure analysis and numerical stress tests
      Part IV - Q-SHIELD 2.1 architecture and corrected research methodology
      Part V - Detailed 13-phase implementation roadmap
      Part VI - Engineering contracts, repository, interfaces and experiment data
      Part VII - Team workstreams, validation gates, risks and immediate actions


                                    TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 3
`````

### Original page image

![Q-SHIELD 2.1 - source page 3](QSHIELD_2_1_assets/page-03.jpg)

---

<a id="page-04"></a>
## Source page 4

### Extracted text

`````text
                                                                             Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT




PART I - Original proposal baseline
1. Project identity and scope
    Item                                                              Proposal baseline
                                                                      Q-SHIELD: Workload-Aware Selective Verification for Reliability
    Title
                                                                      Assessment of Noisy Quantum Circuits
                                                                      Quantum Stability and Hardware Integrity Evaluation through
    Subtitle
                                                                      Lightweight Diagnostics
    Authors                                                           Aadhesh M N; Joshitha S S; K Sanjhana
    Team                                                              Ascendants
    Location                                                          Coimbatore, India
    Document date                                                     26 November 2026
                                                                      Research proposal and system-design paper; no experimental
    Document type
                                                                      results claimed.


The proposal describes a NISQ reliability problem: circuit execution quality depends on physical qubits, couplers, gate
errors, readout properties, decoherence and device conditions at execution time. These conditions may change between
hardware characterization and job execution.
A workload uses only part of the processor. Its exposure depends on mapped qubits, two-qubit interactions, depth, gate
sequence, measurement pattern and repeated use of particular edges. A stale metric on an unused qubit may be
irrelevant, whereas a modest change on a heavily used coupler may materially affect a workload.


1.1 Research question and hypotheses
    Research question
    Can a workload-aware policy use calibration history and lightweight, circuit-relevant diagnostics to reduce verification cost
    while retaining a pre-specified ability to detect degraded quantum-circuit executions?


    Hypothesis                                                        Original statement
                                                                      Combining calibration history with circuit-exposure features will
    H1                                                                rank risky workload-backend pairs better than calibration age
                                                                      alone.
                                                                      At a fixed target recall for degraded executions, selective
    H2                                                                verification will use fewer diagnostic shots than an always-verify
                                                                      policy.
                                                                      A structure-matched probe will provide more useful workload-
    H3                                                                specific evidence than relying exclusively on a generic Bell-pair
                                                                      check.



1.2 Scope boundaries from the proposal
        Q-SHIELD is a client-side research prototype and decision-support layer.
        It does not recalibrate hardware or change provider-level calibration settings.
        It does not override IBM or other provider safeguards.
        It does not guarantee that a quantum circuit will succeed.
        It does not claim quantum advantage, error correction, automatic recalibration or replacement of provider-side
         monitoring.
        Predicted calibration values must never be presented as measured values.
        A null result, including no improvement over persistence or age-based baselines, is scientifically informative and must
         be reported.

1.3 Research positioning
The proposal explicitly does not claim that temporal drift detection, calibration forecasting, workload-aware benchmarking
or verification circuits are individually new. It positions the contribution as their integration into a user-facing verification-
allocation policy that estimates workload-specific risk and uncertainty, selects a proportionate diagnostic when its
expected information justifies its cost, and reports the detection-overhead trade-off. A systematic literature search is
required before any priority or first-of-its-kind claim.




                                    TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 4
`````

### Original page image

![Q-SHIELD 2.1 - source page 4](QSHIELD_2_1_assets/page-04.jpg)

---

<a id="page-05"></a>
## Source page 5

### Extracted text

`````text
                                                                                          Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



 Prior-work area                                                                 Position adopted in the proposal
                                                                                 Proctor et al. (2020) established time-dependent error
 Temporal drift                                                                  detection/tracking. Q-SHIELD does not claim to introduce drift
                                                                                 detection.
                                                                                 IBM documentation describes frequent monitoring, dynamically
 Provider monitoring                                                             triggered calibration, benchmarking and Bell-related checks. Q-
                                                                                 SHIELD is not a replacement.
                                                                                 Rodríguez-Soriano et al. (2025) forecast two-qubit error rates from
 Calibration forecasting                                                         calibration history and informed noise-aware compilation. Prediction
                                                                                 itself is not claimed as novel.
                                                                                 An active research direction, including graph reinforcement learning
 Calibration-aware routing
                                                                                 and same-day calibration data.
                                                                                 Circuit mirroring and application-aware benchmarking motivate
 Circuit/application benchmarking                                                structure-aware probes, while warning that gate metrics and small
                                                                                 probes do not universally certify application behaviour.




2. Original mathematical formulation
Let W denote a logical workload after transpilation to backend B. Its physical mapping identifies the physical qubits and
couplers used by the circuit. Let C_t denote the latest available calibration snapshot at time t, and H_t = {C_(t-k), ..., C_t}
the time-ordered history.
                                                   x(W,t) = [ φ(W), ψ(H_t), Δ ]
                                             Equation (1) from the proposal. Δ = t_exec - t_snapshot.


The workload feature map φ(W) includes active physical qubits, mapped couplers, circuit depth, two-qubit gate count,
gate-type counts, approximate duration, measurement pattern and repeated edge use. ψ(H_t) summarizes recent
calibration levels, changes and variability for hardware elements actually used by W.
                   D(W) = TVD(P_ideal, P_meas) = 1/2 Σ_z |P_ideal(z) - P_meas(z)|
                                Equation (2) from the proposal; P_meas is an empirical finite-shot distribution.


For a chosen benchmark threshold ε, the proposal labels a run degraded when D(W) > ε. This is benchmark- and
threshold-specific, not a universal definition of quantum correctness. For larger workloads whose ideal output distribution
is unavailable or intractable, an application-specific observable or validated benchmark proxy is required.
                                            p_bad(W,t) = Pr[D(W) > ε | x(W,t)]
                                    Equation (3) from the proposal. The model also reports uncertainty u(W,t).


The target is a workload-specific degradation probability, not an exact prediction of every output bitstring or a claim of
universal circuit correctness.
                                    S_exposure(W) = Σ_(g in G(W)) w_g e_hat_g
                                     Equation (4), an initial heuristic feature. It is not a circuit-fidelity formula.


G(W) is the set of mapped operations; e_hat_g is the latest or predicted operation-error estimate; w_g is an occurrence or
empirically chosen sensitivity weight. The proposal itself warns that gate errors may be correlated, coherent, context-
dependent and affected by crosstalk.
    a(W) = proceed, if p_hat_bad < θ_p AND u < θ_u; otherwise run targeted probe
              Equation (5), the initial transparent threshold policy. Thresholds are selected on validation data, not final test data.


                              Saving = 1 - N_shots^QSHIELD / N_shots^always
                               Equation (6), meaningful only when the target recall is achieved on held-out data.




3. Original framework and diagnostic portfolio
The original pipeline feeds time-stamped calibration records and transpiled workload metadata into a classical feature
layer. A risk estimator generates a probability-like score and uncertainty. A policy either proceeds on existing evidence or
schedules a targeted diagnostic. A dashboard provides the evidence, test cost, recommendation and caveats.




                                      TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 5
`````

### Original page image

![Q-SHIELD 2.1 - source page 5](QSHIELD_2_1_assets/page-05.jpg)

---

<a id="page-06"></a>
## Source page 6

### Extracted text

`````text
                                                                          Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



3.1 Calibration and workload inputs
      Candidate calibration fields: readout errors, one- and two-qubit operation errors, T1, T2, timestamps and backend
       coupling map.
      Fields not exposed by a backend are omitted rather than inferred.
      Workload features are extracted from the transpiled circuit so actual physical qubits and couplers are explicit.
      Historical backend properties are used only where provider API and account availability permit; otherwise snapshots
       are collected regularly.

3.2 Risk estimation baselines
    Model                                                          Purpose
    Persistence                                                    Use the last observed calibration property value.
    Rolling mean                                                   Smooth recent property variation.
    Linear trend                                                   Extrapolate recent temporal changes.
    Small Random Forest                                            Nonlinear forecasting/classification where data volume justifies it.
                                                                   Initial uncertainty approximation; must be calibrated and
    Ensemble / quantile estimates
                                                                   validated.



3.3 Three diagnostic types

Tier 1 - Local Bell-pair probe
Prepare |Φ+> = (|00> + |11>)/√2 on a physical pair relevant to the workload. Measure in the computational Z⊗Z basis and
in the X⊗X basis by applying Hadamard operations before measurement. Ideally, both correlations equal +1. Testing only
the computational basis can miss phase errors. Deviations reveal aggregate issues along the preparation, entangling-
operation and readout path for that pair. The probe is not full state tomography, does not isolate a unique error source and
does not validate an entire multi-qubit circuit.
                                           C_ZZ = P(00) + P(11) - P(01) - P(10)


Tier 2 - Structure-matched probe
Construct a short probe with similar active qubits, two-qubit interaction pattern and approximate depth to the target
workload. Mirror or Clifford-like constructions are candidates. Their validity must be checked for the selected circuit family;
structural resemblance is not automatically predictive validity.

Tier 3 - Workload replay
For small circuits with known ideal distributions, repeat the target circuit with a predeclared shot budget and compare the
observed distribution with the ideal distribution. This is the most workload-specific proposed check, but it can consume the
most workload-specific QPU time. It may be research-only initially rather than a routine policy action.


4. Original experimental method

4.1 Data collection and chronological evaluation
      Collect time-stamped calibration snapshots for one accessible backend.
      Preserve backend identity, property timestamps, physical-qubit/coupler identifiers and missing-value indicators.
      Use earlier observations for training, subsequent observations for validation and latest observations for final testing.
      Associate executions with the nearest valid calibration evidence and actual submission/execution times when
       obtainable.
      Group repeated runs by circuit, physical mapping, backend and time window.
      If only simulation is available, report it explicitly; simulated noise is not evidence of real-device performance.

4.2 Evaluation phases
    Phase                                                          Purpose
                                                                   Use Qiskit Aer to introduce controlled gate, readout and
    Controlled simulation
                                                                   decoherence noise; test feature, label and policy behaviour.
                                                                   Forecast selected calibration properties with chronological splits
    Historical calibration evaluation                              and simple baselines; this assesses property prediction, not
                                                                   complete circuit reliability.




                                        TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 6
`````

### Original page image

![Q-SHIELD 2.1 - source page 6](QSHIELD_2_1_assets/page-06.jpg)

---

<a id="page-07"></a>
## Source page 7

### Extracted text

`````text
                                                                     Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



 Phase                                                        Purpose
                                                              If backend access and QPU budget permit, run repeated Bell
 Conditional hardware validation                              probes and a limited structure-matched set; keep hardware and
                                                              Aer evidence separate.



4.3 Original baselines and ablations
 ID                                                           Baseline
 B1                                                           Never verify.
 B2                                                           Always verify.
 B3                                                           Verify when calibration age exceeds a fixed threshold.
 B4                                                           Calibration-only prediction without circuit features.
 B5                                                           Full workload-aware Q-SHIELD policy.


Original ablations remove uncertainty estimates, remove workload features, or replace structure-matched probes with Bell-
only checks. The revised protocol retains these ablations and adds temporal, sensitivity and diagnostic-joint-performance
studies.

4.4 Original metrics
 Aspect                                                       Metrics and interpretation
                                                              MAE/RMSE for predicted calibration properties on future
 Forecasting
                                                              snapshots.
                                                              Precision, recall, F1, AUROC/AUPRC and Brier score for the
 Risk detection
                                                              degraded-run label.
                                                              TVD between ideal and measured output distributions for
 Circuit discrepancy
                                                              tractable benchmarks.
                                                              Diagnostic shots, number of probe circuits and observed QPU
 Verification cost
                                                              execution/queue time.
                                                              Shots saved and proportion of high-risk runs detected at fixed
 Policy efficiency
                                                              recall.
                                                              Performance across time windows, mappings, circuit families and
 Robustness
                                                              available backends.



5. Original implementation and integrity requirements
Proposed stack: Python, Qiskit, Qiskit Aer, NumPy, Pandas and scikit-learn; Qiskit Runtime for conditional hardware
access; Streamlit as a lightweight dashboard. The core analysis must run without the dashboard.
The original reproducibility record includes raw calibration snapshots, circuit source and transpiled forms, backend
name/version, transpiler settings/seeds, job IDs where available, shot counts, timestamps, random seeds, package
versions, model hyperparameters, chronological split boundaries and the threshold-selection procedure. Missing records
and failed jobs must not be silently discarded. Simulation and hardware data must be labelled separately.




                                   TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 7
`````

### Original page image

![Q-SHIELD 2.1 - source page 7](QSHIELD_2_1_assets/page-07.jpg)

---

<a id="page-08"></a>
## Source page 8

### Extracted text

`````text
                                                                        Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT




PART II - Development-plan history and design evolution
6. Initial 12-phase engineering roadmap
The first development plan translated the proposal into a sequential build. The final Q-SHIELD 2.1 plan retains its
engineering content but splits and expands statistical validation, diagnostic qualification and audit design.
 Initial phase                                                  Core work and deliverable
                                                                Freeze definitions, benchmark suite, threshold ε, recall target r0, shot
 0 - Research specification                                     budgets and chronological protocol. Deliver
                                                                QSHIELD_RESEARCH_SPEC.md.
                                                                Python/Qiskit/Aer/NumPy/Pandas/scikit-learn/Streamlit; modular
 1 - Environment and architecture
                                                                package, configuration, tests and pinned dependencies.
                                                                Circuit ingestion, transpilation, physical mapping, gate counts, depth,
 2 - Workload laboratory
                                                                measurement mapping, interaction graph and edge frequency.
                                                                Retrieve historical/current backend properties; store raw snapshots,
 3 - Calibration infrastructure
                                                                timestamps, resource IDs and missingness.
                                                                Join relevant qubits/couplers/gates with property histories; calculate
 4 - Workload-aware feature engine
                                                                temporal features and heuristic exposure.
                                                                Aer scenarios: stable, gradual drift, sudden changes, local edge
 5 - Controlled noise laboratory
                                                                degradation, readout, decoherence, multiple faults and recovery.
                                                                Persistence, rolling average, linear trend, Random Forest, classifier,
 6 - Risk model
                                                                ensemble/quantile uncertainty and probability evaluation.
                                                                Bell ZZ/XX, structure-matched probes and workload replay, with
 7 - Diagnostic engine
                                                                common result record.
                                                                Risk/uncertainty thresholds, diagnostic tier selection, five baselines,
 8 - Selective policy
                                                                shot accounting and later VOI extension.
                                                                Overview, workload mapping, calibration history, risk intelligence,
 9 - Dashboard
                                                                diagnostic centre and evidence report.
                                                                Chronological splits, H1/H2/H3, baselines, ablations, robustness,
 10 - Experimental evaluation
                                                                confidence intervals and optional hardware study.
                                                                Preserve code/data/configuration/provenance; document results and
 11 - Reproducibility
                                                                limitations; prepare final paper.



6.1 Initial repository structure
Q-SHIELD/
  README.md pyproject.toml .env.example .gitignore
  configs/ experiment.yaml backend.yaml model.yaml policy.yaml
  data/ raw/{calibration,circuits,hardware_runs}/ processed/ labels/
  src/qshield/
    backend/ calibration/ circuits/ workload/ features/
    simulation/ diagnostics/ models/ policy/ evaluation/
    reporting/ storage/
  dashboard/app.py
  tests/{unit,integration,regression}/
  experiments/{notebooks,simulation,forecasting,evaluation}/
  artifacts/{models,plots,reports}/



6.2 Initial ownership recommendation
 Team member                                                    Suggested primary workstream
                                                                Research architecture, specification, workload-risk features,
 Aadhesh M N                                                    forecasting, uncertainty, selective policy, integration and final
                                                                research analysis.
                                                                Quantum circuits, transpilation, physical mapping, interaction
 Joshitha S S                                                   graphs, Bell probes, structure-matched diagnostics and IBM
                                                                hardware integration.
                                                                Calibration data ingestion/storage, Aer noise scenarios,
 K Sanjhana                                                     experiment tracking, statistical plots, dashboard and reporting
                                                                integration.


These are proposed ownership assignments, not assumptions about existing skill levels. All members should understand
the full architecture. Research-critical modules should receive peer review from another team member. Thresholds,
methodology and final scientific claims should be reviewed by all three.




                                     TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 8
`````

### Original page image

![Q-SHIELD 2.1 - source page 8](QSHIELD_2_1_assets/page-08.jpg)

---

<a id="page-09"></a>
## Source page 9

### Extracted text

`````text
                                                                             Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



7. Initial build order
1.    Milestone 1: working quantum workload analysis - logical circuit enters, transpiles and produces verified physical
      features.
2.    Milestone 2: working hardware intelligence - calibration records join to workloads; controlled noise simulations are
      reproducible.
3.    Milestone 3: working quantum risk engine - risk and uncertainty are estimated; diagnostic tiers execute independently.
4.    Milestone 4: working decision system - policy selects a diagnostic and demonstrates measurable cost/detection
      behaviour.
5.    Milestone 5: complete dashboard and evidence report.
6.    Milestone 6: research validation, hardware validation where possible, reproducibility and paper.


PART III - Adversarial failure analysis and simulation evidence
8. Scope and limits of the stress tests
 Simulation honesty
 The calculations below are synthetic mathematical / Monte Carlo stress tests. They are not IBM Quantum jobs, not
 measurements of a physical backend, and not a claim that Q-SHIELD has been implemented. Some examples are exact
 statevector calculations or analytic stochastic models rather than Qiskit Aer runs.


The test suite is intended to attack assumptions in the design. A counterexample demonstrates that an assumption is
unsafe under the constructed conditions; it does not establish that a particular failure occurs on every IBM backend.


9. Failure model 1 - Finite-shot TVD falsely labels ideal execution
Empirical measurement frequencies fluctuate even when the underlying device distribution equals the ideal distribution. A
naive rule that labels a run degraded whenever empirical TVD exceeds ε therefore has a false-alarm probability that
depends on shot count and outcome-space size.




20,000 ideal multinomial simulations per (K, N) configuration; empirical degraded label if TVD > 0.05. Exact values below are generated
by the companion script.

 Outcomes K                                    Shots N                                       False degraded rate
 2                                             256                                           11.925%
 2                                             1024                                          0.125%
 2                                             4096                                          0.000%
 16                                            256                                           99.790%
 16                                            1024                                          39.820%
 16                                            4096                                          0.000%
 64                                            256                                           100.000%
 64                                            1024                                          100.000%


                                  TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 9
`````

### Original page image

![Q-SHIELD 2.1 - source page 9](QSHIELD_2_1_assets/page-09.jpg)

---

<a id="page-10"></a>
## Source page 10

### Extracted text

`````text
                                                                                Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



 Outcomes K                                     Shots N                                         False degraded rate
 64                                             4096                                            44.275%
 256                                            256                                             100.000%
 256                                            1024                                            100.000%
 256                                            4096                                            100.000%


Selected observations: K=2 and N=256 produces about 11.925% false degraded labels; K=16 and N=1,024 produces
39.820%; K=64 and N=4,096 produces 44.275%; K=256 and N=4,096 produces 100% in the 20,000-run Monte Carlo
experiment. A displayed 100% means all simulated trials crossed the threshold, not a universal probability theorem.
 Required fix
 Do not train on naive finite-shot binary labels. Distinguish the underlying device distribution from its empirical estimate, use
 validated uncertainty-aware labels, and retain an INDETERMINATE state.



10. Failure model 2 - Aggregate gate exposure misses coherent cancellation
A two-gate coherent rotation example shows why gate count and summed absolute angle-error magnitude do not
determine output discrepancy.
                                        Circuit A: Rx(π/2) then Rx(-π/2) = I

                                    Circuit B: Rx(π/2) then Rx(π/2) = Rx(π)

Apply a systematic 10% rotation-gain error to both operations. Both circuits contain two rotations and have the same total
absolute angle error, 0.314159 radians. The inverse rotations still cancel exactly. The same-direction rotations accumulate
error.




Exact single-qubit statevector calculation. Circuit A TVD = 0; Circuit B TVD = 0.0244717.
                                                                       Actual output probabilities
 Circuit                            Ideal output probabilities (0,1)                                       TVD
                                                                       (0,1)
 Inverse rotations                  (1, 0)                             (1, 0)                              0.000000
 Same-direction rotations           (approximately 0, 1)               (0.0244717, 0.9755283)              0.0244717


Improvement: retain the original exposure score only as a heuristic/debug feature. Add sequence-aware features and
workload-sensitivity experiments under specified noise models. Finite-difference sensitivity is not causal attribution and is
valid only for the simulated parameterization used.


11. Failure model 3 - Local probe passes while deep workload degrades
A simplified independent Pauli-X parity model has per-opportunity error probability p=0.01. A one-operation local test has
correlation 1-2p=0.98. For m independent opportunities, odd-error probability is q_m=[1-(1-2p)^m]/2, which is the binary
TVD in the example.
 Error opportunities m                          Single-probe correlation                        Workload TVD / odd-error probability
 1                                              0.980                                           0.010000


                                  TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 10
`````

### Original page image

![Q-SHIELD 2.1 - source page 10](QSHIELD_2_1_assets/page-10.jpg)

---

<a id="page-11"></a>
## Source page 11

### Extracted text

`````text
                                                                        Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT




At m=50 the single-operation correlation remains 0.98 in the model, while workload TVD reaches about 0.317915. This is
a simplified stochastic counterexample, not a physical processor model.
Crosstalk creates a second transfer failure: an isolated Bell probe can pass while simultaneous neighbouring operations in
the target workload induce context-dependent degradation.


12. Failure model 4 - Structural similarity is not predictive validity
Two probes may have similar qubits, couplers, gate family, counts and depth but different gate order, phase structure,
coherent error response, scheduling context or measured observable. Similarity is a candidate construction rule; it does
not prove that probe results predict target-workload degradation.
Required fix: pair every probe with its target workload under identical controlled noise conditions. Measure held-out target-
prediction sensitivity, specificity, inconclusive rate and cost. Qualify each probe only for the workload/noise domain where
it demonstrates predictive usefulness.


13. Failure model 5 - One scalar risk score cannot choose the correct diagnostic
Two workloads can have identical predicted risk and uncertainty but different risk sources. A localized high-use coupler
issue may justify a local Bell diagnostic; distributed readout or multi-edge problems may need a structure-matched probe
or replay. The risk model and action-selection policy must be separate.
The risk estimator should return a probability and uncertainty, plus resource-level features, missingness, model-domain
status and workload sensitivity where supported. The policy evaluates candidate diagnostics using qualified sensitivity,
specificity, coverage and cost.


14. Failure model 6 - Selective-label bias
If the policy only collects reference outcomes for workloads it selects for verification, the evaluation is biased. An
illustrative set of 100 episodes contains 10 degraded selected episodes and 90 unselected episodes, of which 45 are also
degraded. Verified-only records appear to show 100% screening recall, while true recall is 10/(10+45)=18.18%.
 Required fix - Sentinel Panel
 Select an independent audit sample, including workloads the policy would ordinarily pass. In simulation, evaluate every
 episode retrospectively. On hardware, randomize audit selection and retain known inclusion probabilities; use appropriate
 sampling-weighted estimates if inclusion rates differ.



15. Failure model 7 - Small test samples cannot substantiate high recall
For n independent degraded episodes, with all n detected and zero misses, the exact one-sided 95% Clopper-Pearson
lower bound is 0.05^(1/n).
 Independent degraded test
                                 Detected                        Observed recall                  One-sided 95% lower bound
 episodes
 10                              10                              100%                             74.11%
 20                              20                              100%                             86.09%
 29                              29                              100%                             90.19%
 30                              30                              100%                             90.50%
 50                              50                              100%                             94.18%
 100                             100                             100%                             97.05%


This bound assumes independent positive episodes. Repeated circuits in the same calibration window, shared noise
scenarios and temporal correlation reduce effective independence. Confidence intervals should be grouped by
workload/time window where appropriate.


16. Failure model 8 - Simulation-to-hardware domain shift
Two device conditions can have identical recorded calibration feature vectors but different unobserved context-dependent
behaviour, such as crosstalk during parallel operations. If x_A=x_B but target distributions differ, no classifier using only x
can distinguish them. Model complexity does not solve missing information.
Required fix: adversarial noise holdouts; richer scheduling/context features where available; explicit domain-support
checks; hardware-specific validation; independent Sentinel audits. Input-only out-of-distribution detection cannot
guarantee detection of a hidden variable that leaves recorded features unchanged.


                               TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 11
`````

### Original page image

![Q-SHIELD 2.1 - source page 11](QSHIELD_2_1_assets/page-11.jpg)

---

<a id="page-12"></a>
## Source page 12

### Extracted text

`````text
                                                                      Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



17. Failure model 9 - No post-diagnostic state machine
 Diagnostic outcome                                            Required policy response
                                                               Report evidence within the tested scope; withhold reliability claim;
 Anomaly detected
                                                               consider stronger qualified verification.
                                                               Report only that no anomaly was observed within tested and
 No anomaly observed
                                                               qualified coverage; do not automatically erase prior risk.
                                                               Escalate shots under a validated sequential procedure, use
 Inconclusive
                                                               another qualified diagnostic or abstain.
 Execution failed                                              Do not count it as successful verification.
 Evidence stale                                                Invalidate it for the current execution context and reassess.


A passing probe can update posterior workload risk only if its conditional detection performance is measured for the
relevant workload family and domain. Otherwise it is descriptive local evidence, not a calibrated risk update.


18. Failure model 10 - Workload replay can duplicate cost
If Q-SHIELD runs the target circuit as a diagnostic and the user then runs the same circuit again, the project may double
QPU cost. Replay should initially be used as a research-validation instrument. Operational pilot or incremental replay can
be considered later, but only if the pilot predicts later execution and a valid sequential measurement/stopping procedure is
defined.


19. Failure model 11 - Diagnostic evidence becomes stale
A probe can pass at one time and the target workload can run after relevant device properties or execution context
change. Record snapshot, probe and target execution timestamps separately. Freshness windows must be empirically
justified for a supported backend/domain; do not hardcode a universal duration.




                              TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 12
`````

### Original page image

![Q-SHIELD 2.1 - source page 12](QSHIELD_2_1_assets/page-12.jpg)

---

<a id="page-13"></a>
## Source page 13

### Extracted text

`````text
                                                                               Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT




PART IV - Additional Q-SHIELD 2.1 simulation findings
20. Conservative TVD confidence bounds can be impractical
The revised design introduced a distribution-free multinomial TVD interval using the Weissman L1 inequality. For K
possible outcomes and N independent shots, a conservative radius for TVD is:
                                 r_N = sqrt( [ ln(2^K - 2) + ln(1/α) ] / (2N) )

The interval around the observed TVD is [max(0, D_hat-r_N), min(1,D_hat+r_N)]. The interval follows from the metric
triangle inequality. Its assumptions are independent categorical shots from one stationary distribution. It is conservative
and can become impractical as K grows.
For ε=0.05, α=0.05, the sufficient shot count for a radius no greater than ε/2 is N ≥ 2[ln(2^K-2)+ln(1/α)]/ε².




Conservative sufficient shot counts; not minimum sample complexity and not a universal operational budget.
 Qubits                            K outcomes                        Sufficient shots                    Radius with 100,000 shots
 1                                 2                                 2,952                               0.0043
 2                                 4                                 4,508                               0.0053
 3                                 8                                 6,827                               0.0065
 4                                 16                                11,269                              0.0084
 5                                 32                                20,142                              0.0112
 6                                 64                                37,886                              0.0154
 8                                 256                               144,354                             0.0300
 10                                1,024                             570,223                             0.0597
 12                                4,096                             2,273,702                           0.1192
 16                                65,536                            36,343,272                          0.4766
 20                                1,048,576                         581,456,395                         1.9063


Recommendation: use full-distribution TVD for small tractable benchmarks where shot feasibility permits. For larger or
intractable workloads, use a separately named, validated application-specific observable/proxy. Do not describe a proxy
as full TVD. Compare multiple statistically valid confidence methods; do not narrow intervals using an unvalidated
bootstrap merely for convenience.

20.1 Weissman simulation coverage and label yield
 K                  Shots                True TVD          Interval coverage     Within           Degraded            Indeterminate
 2                  1024                 0.0               99.40%                36.1%            0.0%                63.9%
 2                  4096                 0.0               99.50%                100.0%           0.0%                0.0%
 16                 1024                 0.0               99.90%                0.0%             0.0%                100.0%
 16                 4096                 0.0               100.00%               0.0%             0.0%                100.0%
 16                 16384                0.0               99.95%                100.0%           0.0%                0.0%
 64                 4096                 0.0               100.00%               0.0%             0.0%                100.0%




                                 TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 13
`````

### Original page image

![Q-SHIELD 2.1 - source page 13](QSHIELD_2_1_assets/page-13.jpg)

---

<a id="page-14"></a>
## Source page 14

### Extracted text

`````text
                                                                               Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT


 K                  Shots              True TVD            Interval coverage    Within              Degraded             Indeterminate
 64                 65536              0.0                 100.00%              100.0%              0.0%                 0.0%
 64                 4096               0.14765625          100.00%              0.0%                100.0%               0.0%


The confidence study used 2,000 repetitions per configuration. Empirical coverage across the 24 tested configurations
ranged from 99.2% to 100%. That is consistent with a conservative 95% bound, but finite simulation repetitions do not
replace the mathematical guarantee under assumptions. The large indeterminate rates show the practical price of
conservatism.


21. Temporal pooling can hide within-execution changes
A synthetic two-block example uses ideal P=(0.5,0.5). Block A uses P_A=(0.6,0.4), and block B uses P_B=(0.4,0.6). Each
block has true TVD 0.1 from ideal, but their equal-weight pooled distribution equals ideal.




50,000 shots per block; underlying block TVD = 0.1 each; pooled underlying TVD = 0.
 Window                     Shots                      Counts                       Empirical TVD              Underlying TVD
 Block A                    50,000                     29,968 / 20,032              0.09936                    0.10000
 Block B                    50,000                     19,884 / 30,116              0.10232                    0.10000
 Pooled                     100,000                    49,852 / 50,148              0.00148                    0.00000


This is not a statistical error in the pooled estimate: it correctly estimates the aggregate mixture distribution. The failure
occurs if aggregate quality is mistaken for temporal stability. Q-SHIELD must report both job-level pooled output quality
and within-job temporal variation. Predefine time blocks and account for multiple-window testing. The stationary-shot
Weissman interval must not be applied blindly across a drifting execution.


22. Screening recall is not end-to-end detection recall
A second-round policy test was corrected to choose the screening threshold from a separate validation dataset. The
validation set contained 100,000 synthetic episodes; the frozen threshold was evaluated on 200,000 independent
synthetic test episodes.




                                TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 14
`````

### Original page image

![Q-SHIELD 2.1 - source page 14](QSHIELD_2_1_assets/page-14.jpg)

---

<a id="page-15"></a>
## Source page 15

### Extracted text

`````text
                                                                               Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT




Synthetic illustration. Diagnostic sensitivity 82% and specificity 96% are assumed inputs, not measured probe performance.
 Quantity                                                             Corrected synthetic test result
 Validation episodes                                                  100,000
 Held-out test episodes                                               200,000
 Degraded test episodes                                               20,137
 Threshold selected on validation only                                0.426192
 Screening recall                                                     94.761%
 Escalation rate                                                      28.236%
 Assumed diagnostic sensitivity / specificity                         82% / 96%
 End-to-end detection recall                                          77.067%
 95% Wilson interval for end-to-end recall                            76.481% to 77.643%
 Shot saving vs running same probe on every episode                   71.764%


The example demonstrates that a screening recall of about 94.76% combined with a probe sensitivity assumption of 82%
yields end-to-end recall of about 77.07%. The test CI is conditional on the synthetic data-generating model and assumed
diagnostic operating characteristics. It does not estimate real Q-SHIELD performance.
 Correction to earlier code
 The first policy-stress artifact in the chat selected its threshold from the test positives. That leaks test labels. This consolidated
 report discards that result and uses the corrected independent-validation rerun above. The companion Q-SHIELD 2.1
 simulation package contains the corrected script and output files.



23. Two diagnostics may have correlated misses
Two probes with marginal sensitivity 82% can have very different joint sensitivity depending on whether their failures
overlap. Under conditional independence of misses, the probability that at least one detects is 1-(0.18)^2=96.76%. Under
shared hard cases that defeat both, combined sensitivity remains approximately 82%.
 Assumption                                                           Simulated combined sensitivity
 Conditional independent misses                                       96.723%
 Shared hard cases defeat both                                        81.916%


The test used 500,000 synthetic degraded cases. The result requires joint diagnostic qualification; do not assume
conditional independence or combine sensitivities by formula without evidence.


24. Random split can conceal temporal regime shift
A deliberately abrupt synthetic regime-change test used 100 temporal windows and 100 episodes per window. The feature
increased linearly; degraded labels began only after the feature exceeded 0.82. A random row split gave 100% accuracy
and 100% degraded recall because future-regime examples appeared in training. An 80-window chronological training
split contained no positives; the final 20 windows contained 90% positives, and the model obtained 10% accuracy and 0%
degraded recall.




                                    TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 15
`````

### Original page image

![Q-SHIELD 2.1 - source page 15](QSHIELD_2_1_assets/page-15.jpg)

---

<a id="page-16"></a>
## Source page 16

### Extracted text

`````text
                                                                                     Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



 Evaluation                           Accuracy                              Degraded recall                         Train/test positive fractions
 Random split                         100%                                  100%                                    Mixed by random sampling
 Chronological split                  10%                                   0%                                      Train 0%; test 90%


This is an intentionally severe synthetic regime shift, not a forecast of IBM hardware. It demonstrates why chronological
validation and a regime-change/abstention mechanism are necessary. If the training interval contains no degraded
examples, the model cannot learn the positive class; it must report insufficient training support rather than imply capability.


25. Audit sample size planning
For a 95% chance of observing at least 29 degraded episodes when the true prevalence is assumed known and episodes
are independent, the binomial planning calculation gives:
 Assumed degraded prevalence                     Audit episodes needed                                 Expected degraded episodes
 1%                                              3,834                                                 38.34
 5%                                              763                                                   38.15
 10%                                             379                                                   37.90
 20%                                             187                                                   37.40


This is only a probability-of-observing-29 calculation. It is not a complete power analysis, does not account for correlation,
diagnostic misses, indeterminate labels, multiple workload families or nonstationary prevalence. It is included to expose
the possible scale of a hardware audit, not to promise that such a sample is feasible.


26. First-round selective-label example
An illustrative 100-episode population had 10 degraded cases selected for verification and 90 unselected cases, of which
45 were degraded. Verified-only records appear to show 10/10 detections (100%), while the true screening recall is
10/(10+45)=18.18%. This is a constructed example, not measured data.


27. Additional engineering and experimental failure modes
 Failure risk                                    Why it matters                                        Protection
                                                 Diagnostic may compile to different operations        Inspect and persist the actual transpiled probe
 Native-gate mismatch
                                                 than assumed.                                         and physical operands.
                                                 Wrong classical-register interpretation changes       Preserve measurement maps and unit-test bit
 Measurement mapping mismatch
                                                 outcome distributions.                                ordering.
                                                                                                       Keep explicit missingness; omit unavailable
 Missing calibration properties                  Missing can be misread as zero/healthy.
                                                                                                       properties.
                                                 Old feature/model assumptions may no longer           Version-key models, targets, instruction sets and
 Backend/version change
                                                 apply.                                                calibration schema.
                                                                                                       Use workload/time groups as experimental units
 Insufficient independent episodes               Shots are not independent workload examples.
                                                                                                       and cluster uncertainty estimates.
                                                 Repeated interim tests inflate false-alarm rates if   Use fixed budgets initially; later use valid
 Adaptive shot stopping
                                                 not corrected.                                        confidence sequences or alpha-spending.
                                                 Shot-saving can be manipulated by different           Lock a common portfolio and costing convention
 Unclear always-verify baseline
                                                 probe portfolios.                                     before the final test.
                                                 Same recorded inputs may accompany different          Add context features where exposed, random
 Hidden context variable
                                                 hardware behaviour.                                   audits, abstention and honest limitations.




                                     TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 16
`````

### Original page image

![Q-SHIELD 2.1 - source page 16](QSHIELD_2_1_assets/page-16.jpg)

---

<a id="page-17"></a>
## Source page 17

### Extracted text

`````text
                                                                               Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT




PART V - Q-SHIELD 2.1 architecture and technical
specification
28. Consolidated architecture




The statistical evidence engine and diagnostic qualification engine are independent layers. The final action policy uses both risk and
probe evidence.


29. Evidence and data contracts
 Object                                                                Core fields
                                                                       snapshot_id, backend_name, backend_version, property_name,
 CalibrationSnapshot                                                   resource_id, value, property_timestamp, snapshot_timestamp,
                                                                       retrieved_at, missing_status, provenance




                                  TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 17
`````

### Original page image

![Q-SHIELD 2.1 - source page 17](QSHIELD_2_1_assets/page-17.jpg)

---

<a id="page-18"></a>
## Source page 18

### Extracted text

`````text
                                                                             Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT


    Object                                                           Core fields
                                                                     workload_id, source_circuit, transpiled_circuit, layout, target/instruction set,
    WorkloadRecord                                                   physical_qubits, edges, ordered operations, parameters, depth,
                                                                     schedule/timing where available, measurement map, seeds
                                                                     episode_id, workload_id, noise_profile/backend, job_id,
    ReferenceExecution                                               submission/execution/completion times, shots, raw counts, per-block
                                                                     counts, distribution, discrepancy interval, label status, uncertainty method
                                                                     assessment_id, workload_id, prediction_time, p_bad,
    RiskAssessment                                                   measurement_uncertainty, model_uncertainty, domain_status,
                                                                     model_version, input evidence ids
                                                                     probe_family, supported_workload_domain, exact transpiled probe,
    DiagnosticQualification                                          resource coverage, noise domain, sensitivity, specificity, inconclusive rate,
                                                                     cost vector, validation interval, status
                                                                     probe_id, episode_id, physical operands, circuit, measurement bases,
    DiagnosticResult
                                                                     shots, counts, metrics, timestamps, job id, outcome status, evidence scope
                                                                     report_id, assessment_id, selected_action, action reason, qualified
    DecisionReport
                                                                     evidence ids, cost vector, post-test status, caveats, policy/model version




29.1 Provenance and immutable records
       Every object has a unique ID and schema version.
       Raw provider responses and raw measurement counts are preserved; normalized data are derived, not replacements.
       Record measurement time, retrieval time, prediction time, submission time, execution time and completion time
        separately.
       Never silently discard missing properties, failed jobs, canceled jobs or indeterminate outcomes.
       Use explicit units and gate/property identifiers.
       Store random seeds, package versions, backend target/version and transpiler settings.

29.2 Illustrative workload feature record
{
     "workload_id": "W001",
     "backend": "selected_backend",
     "active_physical_qubits": [4, 5, 6],
     "used_edges": [[4, 5], [5, 6]],
     "two_qubit_depth": 8,
     "two_qubit_gate_count": 12,
     "edge_usage": {"4-5": 7, "5-6": 5},
     "calibration_coverage": 0.92,
     "feature_timestamp": "recorded_prediction_time"
}

The values are placeholders illustrating the schema, not actual backend observations. Coverage is a derived completeness indicator and
must have a documented denominator.


30. Statistical evidence engine

30.1 Underlying target versus estimate
                                    D*(W,t) = TVD(P_ideal, P_device(. | W,t))

                                      D_hat_N(W,t) = TVD(P_ideal, P_hat_N)

D* is the unknown underlying distribution discrepancy; D_hat is an empirical finite-shot estimate. The prediction target is
the event D* > ε, where ε is benchmark/application-specific. It is not a universal correctness criterion.

30.2 Conservative Weissman interval
                                    r_N = sqrt( [ln(2^K - 2) + ln(1/α)] / (2N) )

                              L_D = max(0, D_hat - r_N);           U_D = min(1, D_hat + r_N)

Assumptions: K-category independent shots from one stationary categorical distribution; known outcome alphabet;
confidence level 1-α. The interval is conservative. If the execution changes distribution over time, analyze time blocks or
use a method appropriate to nonstationarity; do not treat the pooled observations as i.i.d. from a single fixed distribution
without checking.




                                   TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 18
`````

### Original page image

![Q-SHIELD 2.1 - source page 18](QSHIELD_2_1_assets/page-18.jpg)

---

<a id="page-19"></a>
## Source page 19

### Extracted text

`````text
                                                                        Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



30.3 Three evidence labels
 Label                                     Rule                                          Interpretation
                                                                                         Evidence supports discrepancy above
 DEGRADED                                  L_D > ε
                                                                                         threshold.
                                                                                         Evidence supports discrepancy at or
 WITHIN TOLERANCE                          U_D ≤ ε
                                                                                         below threshold.
                                                                                         Available finite-shot evidence cannot
 INDETERMINATE                             L_D ≤ ε < U_D
                                                                                         resolve the threshold.


Multiple temporal windows require multiplicity-aware treatment. The system should report pooled aggregate quality and
temporal stability separately. For higher-dimensional or intractable workloads, select an explicitly defined and validated
observable/proxy; do not relabel it as full-distribution TVD.

30.4 Statistical method comparison
Use Weissman as a conservative baseline. Investigate sharper multinomial confidence regions or estimators only with
coverage validation across dense, sparse and structured distributions. A bootstrap may be reported as an exploratory
estimate, but must not replace a valid coverage method without a coverage study. The method-selection record must
include coverage, interval width, indeterminate-label rate and shot cost.


31. Workload intelligence and sensitivity

31.1 Required feature groups
 Feature group                                                  Examples
                                                                Active physical qubits, initial/final layouts, mapped couplers and
 Mapping
                                                                physical operands.
                                                                Ordered native instructions, gate types, gate parameters, repetitions,
 Instruction sequence
                                                                inverse patterns.
 Topology                                                       Interaction graph, edge frequency, connectivity pattern.
                                                                Total and two-qubit depth, parallel layers, simultaneous operations,
 Depth/context
                                                                idle windows where scheduled.
                                                                Measured qubits, measurement basis, classical-register mapping and
 Measurement
                                                                output alphabet.
                                                                Instruction durations and approximate circuit duration only where
 Timing
                                                                actually available.
                                                                Latest relevant property values, property ages, rolling changes,
 Calibration exposure
                                                                variability, missingness.
                                                                Response to controlled perturbations under explicitly named
 Sensitivity
                                                                simulation noise models.



31.2 Sensitivity method
                             S_e(W; η, δ) ≈ [D(W; η_e + δ) - D(W; η_e)] / δ

Evaluate multiple δ magnitudes and noise mechanisms. This is a model-conditioned finite-difference sensitivity, not a
universal physical derivative or causal fault attribution. Keep stochastic, coherent, readout, thermal and crosstalk
sensitivity features separately identified. The original edge-hotspot heuristic R(e)=f(e) e_hat_e may still rank candidate
local probes, but must not replace measured workload sensitivity or diagnostic qualification.


32. Calibration intelligence and temporal validity
Maintain per-property timestamps and the backend-level update timestamp separately. Use as-of joins: a prediction at
time t can only use records available by t. Compute relevant-property age, rolling mean/variance, absolute and relative
change where defined, trend, missingness and calibration update age. Do not assume all backends expose all fields or
the same native instructions.
 Freshness status                                               Meaning
                                                                Evidence age is within a backend/workload-specific empirically
 CURRENT_WITHIN_VALIDATED_WINDOW
                                                                supported horizon.
 STALE                                                          Evidence exceeds the supported freshness horizon.
                                                                The execution-time horizon or relevant property timestamps are
 UNKNOWN_FRESHNESS
                                                                unavailable.




                               TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 19
`````

### Original page image

![Q-SHIELD 2.1 - source page 19](QSHIELD_2_1_assets/page-19.jpg)

---

<a id="page-20"></a>
## Source page 20

### Extracted text

`````text
                                                                                 Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



No universal 30-minute or one-hour validity period is assumed. Estimate supported freshness from observations. Keep
prediction time and actual execution time separate; queue delays may invalidate an earlier risk assessment.


33. Risk estimation and model support

33.1 Separate models
                               Calibration forecast: e_hat_g(t+Δ) = f_g(H_t)

                        Workload risk: p_hat_bad(W,t) = f(φ(W), ψ(H_t), Δ, S(W))

Start with persistence, rolling mean and linear trend for properties; compare with a small Random Forest where data
support it. For workload risk, use age-only, calibration-only, basic workload-aware and full supported workload-aware
configurations. Logistic Regression is a simple reference; Random Forest is an initial nonlinear candidate.

33.2 Three uncertainty dimensions
    Uncertainty                                Meaning                                              Potential evidence
                                               Uncertainty in reference/diagnostic
                                                                                                    Confidence intervals, valid multinomial
    Measurement                                measurements caused by finite shots and
                                                                                                    procedures, per-window uncertainty.
                                               sampling.
                                               Uncertainty due to limited training support          Bootstrap ensemble, quantile models, held-
    Model
                                               and model disagreement.                              out calibration.
                                                                                                    Version checks, feature-range support,
                                               Whether input workload/backend/noise
    Domain                                                                                          workload-family support, missingness and
                                               context lies outside validated support.
                                                                                                    drift monitors.


An ensemble standard deviation is not automatically a calibrated confidence interval. Input-only OOD detection cannot
guarantee detection of unobserved hidden context. Domain monitoring and independent audit observations are
complementary.


34. Diagnostic portfolio and qualification
    Diagnostic                    Measured output                       Qualification condition                 Limit
                                                                        Correct native physical pair; target-
                                  Two correlation estimates and their   workload predictive performance         Local aggregate evidence only; not
    Bell ZZ/XX
                                  finite-shot uncertainty.              measured under held-out                 tomography or full-workload proof.
                                                                        conditions.
                                                                        Paired with target workload under       Structural resemblance alone does
                                  Probe output/observable and
    Structure-matched                                                   same controlled noise; qualification    not ensure behavioural
                                  measured discrepancy.
                                                                        per workload family/domain.             equivalence.
                                  Target-workload                       Predeclared shot budget and             Can consume the workload's own
    Workload replay               distribution/observable               statistically qualified reference       QPU budget; future execution may
                                  discrepancy.                          comparison.                             differ.




34.1 Bell implementation requirements
      Prepare |Φ+> on the intended physical pair.
      Measure ZZ directly and XX by basis rotation on both qubits.
      Calculate C_ZZ = P00+P11-P01-P10 and corresponding C_XX.
      Preserve separate counts and shot budgets for each basis.
      Inspect the actual transpiled diagnostic to confirm physical operands and native gate implementation.
      Report preparation, entangling and readout as aggregate contributing paths; do not attribute a unique fault.

34.2 Probe qualification statuses
    Status                                                              Meaning
                                                                        Held-out evidence supports use within a stated
    QUALIFIED
                                                                        workload/noise/backend domain.
                                                                        Use is restricted to specified workload families, mappings or
    CONDITIONALLY_QUALIFIED
                                                                        noise regimes.
    NOT_QUALIFIED                                                       Predictive performance or evidence quality is inadequate.
    NOT_TESTED                                                          No qualification evidence yet.




                                TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 20
`````

### Original page image

![Q-SHIELD 2.1 - source page 20](QSHIELD_2_1_assets/page-20.jpg)

---

<a id="page-21"></a>
## Source page 21

### Extracted text

`````text
                                                                        Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



Record marginal and joint probe performance. Do not assume independent misses when combining Bell and structure-
matched tests. Qualification datasets must be separated from final locked policy evaluation.


35. Decision policy and post-diagnostic state machine
The initial proposal threshold rule remains the first screening baseline. The revised system adds a separate diagnostic-
selection layer and makes end-to-end detection performance the binding research criterion.
     End-to-end recall = P(screen escalates AND selected diagnostic flags | target
                                      degraded)

The product of screening recall and diagnostic sensitivity is only valid under the corresponding
conditional-independence/constant-sensitivity assumptions. In general, estimate the joint probability directly from paired
held-out episodes.

35.1 Candidate-action evaluation
                                    a* = argmin_a ExpectedCost(a,W)

                            subject to LCB_95%(EndToEndRecall(a)) ≥ r0

If no qualified action meets the predeclared constraint, abstain/withhold the reliability claim. Candidate actions include
proceed on stated evidence, Bell probe, structure-matched probe, workload replay, probe combination, or abstention.
Candidate probes have workload-specific sensitivity, specificity, coverage, inconclusive rate and cost. A later value-of-
information extension may compare expected decision-loss reduction against diagnostic shots and queue-time cost; keep
the first policy transparent and threshold-based.

35.2 Cost vector
              C(a) = [N_shots, N_probe_circuits, N_jobs, T_execution, T_queue]

Retain the original shot-saving formula as the primary proposal metric. Also report the broader cost vector. Fix the always-
verify portfolio and counting convention before the final test; do not change the denominator to favour Q-SHIELD.

35.3 Post-diagnostic states
 State                                                          Meaning / action
 ANOMALY                                                        Evidence of a problem within qualified scope; withhold claim.
                                                                No anomaly observed within the diagnostic's tested/qualified scope;
 NO_ANOMALY_OBSERVED_WITHIN_SCOPE
                                                                does not certify the whole circuit.
 INCONCLUSIVE                                                   Evidence insufficient; escalate under valid procedure or abstain.
 EXECUTION_FAILED                                               No valid verification result; do not count as pass.
 STALE                                                          Evidence is no longer valid for current execution context.
                                                                Model/probe does not support the workload/backend/noise domain;
 OUT_OF_DOMAIN
                                                                abstain.




                              TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 21
`````

### Original page image

![Q-SHIELD 2.1 - source page 21](QSHIELD_2_1_assets/page-21.jpg)

---

<a id="page-22"></a>
## Source page 22

### Extracted text

`````text
                                                                               Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT




PART VI - Detailed Q-SHIELD 2.1 implementation roadmap
The 13 phases below are the final recommended build sequence. Some data collection, circuit work and simulator
development can proceed in parallel, but the acceptance gates must be satisfied in dependency order. The dashboard is
intentionally late.


Phase 0 - Research specification and pre-registration
Objective: Freeze the scientific target, workload episode definition, label method, thresholds, evaluation split, shot budget
and claims policy.
Prerequisites: Original proposal and red-team findings.

Work packages
      Define workload episode E_i=(W_i,B_i,t_i,H_t,N_i); distinguish shots from independent episodes.
      Define D* and D_hat; choose application-specific ε and measurement/observable for each benchmark family.
      Choose confidence level, false-alarm control, shot budgets and the INDETERMINATE rule.
      Predeclare recall target r0 (90% may be a candidate, subject to feasibility analysis); define the positive episode unit.
      Define baseline portfolios and cost accounting.
      Write a power/sample-size feasibility plan and freeze train/validation/test procedures.

Deliverables
      QSHIELD_RESEARCH_PROTOCOL.md
      Benchmark and noise-scenario registry
      Pre-registration record for thresholds, splits and metrics
    Exit gate
    Every quantity, unit, label, threshold and evaluation unit is defined; the sample-size and shot-feasibility analysis is
    documented.



Phase 1 - Engineering foundation and data contracts
Objective: Create modular code, versioned schemas, reproducible configuration and tests before substantive experiments.
Prerequisites: Phase 0 specification.

Work packages
      Create Python package and pin a mutually compatible Qiskit/Aer/Runtime/scientific stack at install time.
      Create YAML configs for experiment, backend, labels, noise, models and policy.
      Implement immutable, versioned records for calibration, workload, reference execution, risk, diagnostic qualification,
       diagnostic result and decision.
      Set deterministic seeds where possible; preserve package versions and configs.
      Keep credentials in environment secrets; never commit API keys.
      Keep core analysis independent of Streamlit.

Deliverables
      Importable qshield package
      Schema definitions and validation
      Unit/integration test scaffolding
      Dependency lock and .env.example
    Exit gate
    A clean environment can import the package and run tests without IBM hardware credentials.



Phase 2 - Quantum workload laboratory
Objective: Extract the actual physical implementation of each supported transpiled circuit.
Prerequisites: Phase 1; backend target or simulator target.




                                    TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 22
`````

### Original page image

![Q-SHIELD 2.1 - source page 22](QSHIELD_2_1_assets/page-22.jpg)

---

<a id="page-23"></a>
## Source page 23

### Extracted text

`````text
                                                                             Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



Work packages
      Ingest predefined circuits, QuantumCircuit objects and later QASM/QPY files.
      Transpile against the chosen backend/target and preserve source, compiled form, optimization level and seed.
      Extract actual physical operands, layout, gate sequence, parameters, counts, depth, two-qubit depth, measurements
       and classical mapping.
      Build physical interaction graph and edge-use frequency.
      Extract scheduling, parallel layers, duration and idle-time information only where available.
      Test bit ordering, measurement mappings, layout changes, SWAP insertion and native instruction translation.
      Retain original exposure heuristic as a debugging feature.

Deliverables
      Benchmark circuit library: Bell, GHZ, parity/repetition, linear/ring entanglers, small QFT, small Grover and selected
       Clifford circuits
      Transpiled-workload record and interaction graph
      Mapping/measurement regression tests
    Exit gate
    Extracted physical operands match the actual transpiled operations; tests cover routed and nontrivial mappings.



Phase 3 - Calibration intelligence and temporal provenance
Objective: Collect and normalize current/historical backend evidence without inventing unavailable properties.
Prerequisites: Backend access where available; otherwise recorded snapshots.

Work packages
      Collect T1/T2, readout, one-/two-qubit gate errors, coupling data and property timestamps where exposed.
      Store raw provider response, normalized values, backend identity/version, resource IDs and missingness.
      Preserve property timestamp, snapshot timestamp, retrieved time and backend update time separately.
      Create as-of temporal joins for predictions; block future information.
      Compute property age, rolling level/variance, changes and trends.
      Track submission, execution and completion timestamps separately.

Deliverables
      Calibration collector
      Raw and normalized calibration store
      Temporal join and missingness tests
    Exit gate
    No property is silently inferred; no future record enters a prediction; timestamps can be traced to source records.



Phase 4 - Statistical evidence and label-generation laboratory
Objective: Create finite-shot-aware reference outcomes before any ML training.
Prerequisites: Phases 2 and 3; small ideal benchmark circuits.

Work packages
      Generate ideal multinomial null samples for each benchmark/shot budget.
      Implement empirical TVD and a conservative Weissman interval baseline.
      Compare sharper validated multinomial methods only after checking coverage.
      Classify as DEGRADED, WITHIN_TOLERANCE or INDETERMINATE.
      Validate interval coverage and false-alarm behaviour on dense, sparse and nonuniform distributions.
      Create shot-feasibility table by outcome alphabet K and ε.
      For proxy observables, define their own label/interpretation; do not call them TVD.

Deliverables
      Statistical evidence module
      Reference-label pipeline
      Coverage and false-alarm report
      Shot-feasibility report


                                   TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 23
`````

### Original page image

![Q-SHIELD 2.1 - source page 23](QSHIELD_2_1_assets/page-23.jpg)

---

<a id="page-24"></a>
## Source page 24

### Extracted text

`````text
                                                                         Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



    Exit gate
    Under the specified stationary sampling assumptions, the selected method demonstrates the declared coverage/false-alarm
    control on the supported domain; label yield and indeterminate rate are reported.



Phase 4B - Execution stationarity and drift monitoring
Objective: Detect when pooled measurements hide changes within an execution or across time blocks.
Prerequisites: Phase 4; batch-level timestamped measurement counts.

Work packages
      Preserve shot batches or execution blocks rather than only pooled counts.
      Report aggregate job TVD and per-block TVD separately.
      Test for distribution changes between blocks using a predeclared method.
      Control multiple comparisons across windows.
      Mark nonstationary episodes; do not apply stationary-i.i.d. confidence bounds blindly.
      Keep temporal stability distinct from aggregate output quality.

Deliverables
      Execution stationarity monitor
      Per-window measurement store
      Drift/instability report
    Exit gate
    The system reproduces the counterexample where two non-ideal blocks pool to an ideal mixture and flags within-execution
    variation.



Phase 5 - Adversarial quantum noise simulation laboratory
Objective: Generate paired workload/probe episodes under controlled perturbations, including mechanisms withheld from
model training.
Prerequisites: Phases 2-4B; Aer or other explicitly documented simulator.

Work packages
      Build ideal and noisy circuit execution pipelines.
      Implement depolarizing, readout, T1/T2, coherent over-rotation, localized edge degradation, crosstalk/context,
       correlated errors and temporal drift scenarios as supported by simulator/custom model.
      Include gradual drift, sudden degradation, spikes, recovery and combined perturbations.
      Generate paired target and probe executions under the same underlying noise instance.
      Create parameter, mechanism and workload-family holdouts.
      Separate synthetic simulator profiles from hardware calibration profiles.

Deliverables
      Noise scenario generator
      Paired experiment dataset
      Adversarial holdout report
    Exit gate
    Controlled conditions and reference outputs are reproducible; the dataset records precisely which noise mechanisms were
    represented and withheld.



Phase 6 - Workload sensitivity and feature integration
Objective: Combine physical workload, calibration and model-specific sensitivity evidence.
Prerequisites: Phases 2-5.

Work packages
      Construct φ(W), ψ(H_t), Δ and supported sensitivity features.


                                 TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 24
`````

### Original page image

![Q-SHIELD 2.1 - source page 24](QSHIELD_2_1_assets/page-24.jpg)

---

<a id="page-25"></a>
## Source page 25

### Extracted text

`````text
                                                                             Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



      Perturb noise parameters at several magnitudes and calculate response curves.
      Separate sensitivity to stochastic, coherent, readout, thermal and context-dependent mechanisms.
      Document assumptions for every feature and preserve missing values.
      Run feature ablations and leakage tests.

Deliverables
      Versioned feature pipeline
      Feature dictionary and data lineage
      Sensitivity maps/curves for supported families
    Exit gate
    The features distinguish known workload differences under their stated simulation assumptions and remain temporally valid.



Phase 7 - Risk estimation and uncertainty
Objective: Predict calibration properties and workload degradation as separate tasks.
Prerequisites: Qualified reference labels and feature pipeline from Phases 4-6.

Work packages
      Implement persistence, rolling mean, linear trend and optional Random Forest for calibration properties.
      Implement age-only, calibration-only, basic workload-aware and full workload-aware classifiers.
      Use Logistic Regression as reference and small Random Forest as initial nonlinear model.
      Estimate measurement, model and domain uncertainty separately.
      Evaluate probability calibration, Brier score, AUROC/AUPRC, precision/recall and calibration plots.
      Add backend/version, feature-range, workload-family and missingness support checks.
      If no positives or no relevant regime exists in training, report insufficient support rather than predicting confidently.

Deliverables
      Calibration forecast models
      Workload-risk model
      Model card and validation report
      Domain-status checker
    Exit gate
    Chronological/grouped held-out results are reported; probabilities are calibrated; unsupported inputs trigger an
    uncertainty/abstention status.



Phase 8 - Diagnostic qualification laboratory
Objective: Prove that each diagnostic predicts target-workload degradation within a defined domain before operational
use.
Prerequisites: Paired noise scenarios and independently qualified target-workload labels.

Work packages
      Implement Bell ZZ and XX with actual target physical pair and inspect compiled native gate.
      Implement structure-matched candidates for selected workload families; inspect actual compiled structure.
      Implement workload replay with predeclared shots and statistically qualified reference comparison.
      Measure sensitivity, specificity, inconclusive rate, cost and evidence coverage for each probe.
      Measure joint outcome dependence between probes; do not assume independent misses.
      Split qualification and final evaluation datasets.
      Assign QUALIFIED, CONDITIONALLY_QUALIFIED, NOT_QUALIFIED or NOT_TESTED.

Deliverables
      Three diagnostic implementations
      Diagnostic qualification registry
      Joint diagnostic performance report
    Exit gate
    Only probes with held-out target-prediction evidence can be selected by the policy; unqualified probes remain research-only.



                                   TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 25
`````

### Original page image

![Q-SHIELD 2.1 - source page 25](QSHIELD_2_1_assets/page-25.jpg)

---

<a id="page-26"></a>
## Source page 26

### Extracted text

`````text
                                                                              Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



Phase 9 - Selective policy and post-diagnostic state machine
Objective: Optimize diagnostic actions against end-to-end detection and cost, not screening recall alone.
Prerequisites: Validated risk estimates and qualified probe records.

Work packages
      Implement original transparent risk threshold as screening baseline.
      Separate risk screening from diagnostic selection.
      Evaluate each candidate action using workload-specific coverage, sensitivity, specificity, inconclusive rate and full
       cost.
      Constrain the policy by a lower confidence bound on end-to-end recall.
      Compare combinations using measured joint outcomes.
      Implement proceed, run diagnostic and withhold actions.
      Implement anomaly, no-anomaly-within-scope, inconclusive, failed, stale and out-of-domain post-test states.
      Do not lower risk after a pass without a validated conditional probability model.

Deliverables
      Versioned policy engine
      Decision trace and action cost records
      Post-diagnostic state machine
    Exit gate
    All actions are traceable; no policy is called successful unless end-to-end recall and cost pass held-out criteria.



Phase 10 - Independent Sentinel audit and evaluation
Objective: Obtain reference outcomes independently of the selective policy and evaluate the frozen complete system.
Prerequisites: Phases 4-9; predeclared test protocol.

Work packages
      Create a fixed Sentinel workload panel.
      In simulation, evaluate all candidate probes and target workloads on held-out episodes.
      On hardware, randomly audit a portion of policy-bypassed workloads; preserve inclusion probabilities.
      Use weighted estimates where audit sampling rates differ.
      Use chronological, workload-family, mapping and noise-mechanism holdouts.
      Evaluate H1/H2/H3, B1-B5, ablations, per-tier diagnostic performance, end-to-end recall, confidence bounds and cost
       vector.
      Conduct sample-size/power feasibility assessment; group uncertainty by workload/time window.

Deliverables
      Independent audit dataset
      H1/H2/H3 evaluation report
      Baseline/ablation/robustness results
      Confidence intervals and sample-size report
    Exit gate
    No performance claim depends only on workloads selected by the policy; final test is frozen and includes independent audit
    outcomes.



Phase 11 - Conditional IBM Quantum hardware validation
Objective: Assess how far simulation findings transfer to an accessible physical backend.
Prerequisites: Phases 0-10; credentials, backend availability and approved QPU budget.

Work packages
      Select and document one accessible backend.
      Collect calibration and property timestamps.
      Transpile benchmark circuits and store actual mapping/instruction set.
      Generate pre-execution predictions and record anticipated windows.


                                   TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 26
`````

### Original page image

![Q-SHIELD 2.1 - source page 26](QSHIELD_2_1_assets/page-26.jpg)

---

<a id="page-27"></a>
## Source page 27

### Extracted text

`````text
                                                                          Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



      Execute reference panel, qualified Bell probes and limited structure-matched probes.
      Randomly audit some workloads the policy would pass.
      Record job IDs, submission/execution/completion times, shot counts and subsequent calibration.
      Report hardware results separately; do not claim broad hardware validation with an underpowered sample.

Deliverables
      Hardware experiment archive
      Backend-specific validation report
      Domain-transfer assessment
    Exit gate
    Every hardware claim traces to actual job records and a sample-size/confidence statement; simulation and hardware are not
    pooled.



Phase 12 - Dashboard, reproducibility and final paper
Objective: Expose evidence clearly and package the research so that another researcher can reproduce it.
Prerequisites: Stable interfaces and evaluated computational pipeline.

Work packages
      Build six Streamlit sections: overview; workload mapping; calibration intelligence; risk intelligence; diagnostic centre;
       evidence report.
      Show measured/predicted/simulated/derived provenance separately.
      Display temporal stability and aggregate distribution quality separately.
      Export JSON/CSV evidence reports; PDF export is optional.
      Preserve all code, data, configurations, seeds, models, package versions, backend and job records.
      Prepare final paper with null results and limitations.

Deliverables
      Working dashboard
      Python package and tests
      Reproducibility bundle
      Final research report/paper
    Exit gate
    All claims are tied to evidence; another researcher can reconstruct documented experiments from archived code, data and
    configuration.




                                 TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 27
`````

### Original page image

![Q-SHIELD 2.1 - source page 27](QSHIELD_2_1_assets/page-27.jpg)

---

<a id="page-28"></a>
## Source page 28

### Extracted text

`````text
                                                                     Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT




PART VII - Engineering implementation blueprint
36. Final repository layout
Q-SHIELD/
  README.md pyproject.toml uv.lock or requirements.lock
  .env.example .gitignore
  configs/
    experiment.yaml backend.yaml label_policy.yaml
    noise_scenarios.yaml model.yaml decision_policy.yaml
  data/
    raw/calibration/ raw/circuits/ raw/hardware_runs/
    processed/ reference/ audit/
  src/qshield/
    backend/          # provider adapters and target capabilities
    calibration/      # snapshot collection and normalization
    circuits/         # circuit ingestion and benchmark library
    workload/         # transpilation, layout and instruction extraction
    features/         # temporal, topology, sequence and sensitivity features
    statistics/       # TVD, confidence bounds, stationarity and labels
    simulation/       # controlled/adversarial noise scenarios
    labels/            # reference episode creation
    models/            # calibration forecasting and workload risk
    diagnostics/       # Bell, structure-matched and replay
    qualification/     # probe qualification and joint outcomes
    policy/            # action selection and post-test state machine
    evaluation/        # baselines, audits, metrics and intervals
    reporting/         # evidence reports and exports
    storage/           # versioned schemas and persistence
  dashboard/app.py
  tests/unit/ tests/integration/ tests/regression/
  experiments/
    null_tests/ noise_tests/ sensitivity_tests/
    diagnostic_tests/ model_tests/ policy_tests/ hardware_tests/
  artifacts/models/ artifacts/plots/ artifacts/reports/




37. End-to-end orchestration contract
def assess_workload(circuit, backend, prediction_time):
    compiled = compile_and_preserve(circuit, backend)
    workload = extract_physical_workload(compiled)
    evidence = calibration_asof_join(backend, workload, prediction_time)

    preflight = evidence_and_domain_preflight(workload, evidence)
    if not preflight.supported:
        return withhold_report(preflight.reason)

    features = build_features(workload, evidence)
    risk = predict_calibration_and_workload_risk(features)

    candidates = qualified_diagnostics_for(workload, backend, risk.domain_status)
    decision = policy_select_action(risk, candidates, preflight)

    if decision.action == "PROCEED_WITH_EVIDENCE":
        result = None
    elif decision.action == "RUN_DIAGNOSTIC":
        result = execute_selected_diagnostic(decision)
        result = evaluate_post_diagnostic_state(result, decision)
    else:
        result = None

    return build_traceable_evidence_report(
        compiled, workload, evidence, risk, decision, result
    )


This is orchestration pseudocode. It is not a completed implementation. Direct provider actions must remain behind explicit
authorization and job-budget controls.

37.1 Illustrative Qiskit integration pattern
from qiskit.transpiler import generate_preset_pass_manager

pass_manager = generate_preset_pass_manager(
    backend=backend,
    optimization_level=1,
    seed_transpiler=42,
)
transpiled_circuit = pass_manager.run(original_circuit)




                              TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 28
`````

### Original page image

![Q-SHIELD 2.1 - source page 28](QSHIELD_2_1_assets/page-28.jpg)

---

<a id="page-29"></a>
## Source page 29

### Extracted text

`````text
                                                                              Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT


# Hardware service/backend discovery is a separate adapter concern.
# Pin and test a compatible SDK/Runtime combination before use.

The pattern illustrates the required ordering: compile against the selected backend/target, then extract the actual compiled physical
operations. API details can vary by installed SDK/Runtime version; pin and test the specific compatible environment rather than copying
old examples uncritically.


38. Standard module interfaces
# Workload
compile_circuit(circuit, target, transpiler_config) -> CompiledWorkload
extract_workload(compiled_workload) -> WorkloadRecord

# Calibration
collect_snapshot(backend) -> CalibrationSnapshot
asof_calibration(backend, workload, prediction_time) -> EvidenceBundle

# Statistics
estimate_tvd_interval(ideal, counts, alpha, method) -> DiscrepancyInterval
label_episode(interval, epsilon) -> LabelStatus
check_stationarity(block_counts, plan) -> StationarityResult

# Models
forecast_properties(history, horizon) -> CalibrationForecast
estimate_workload_risk(features) -> RiskAssessment
check_domain_support(features, model_card) -> DomainStatus

# Diagnostics
run_bell_probe(workload, pair, shot_plan) -> DiagnosticResult
run_structure_probe(workload, qualified_template, shot_plan) -> DiagnosticResult
run_workload_replay(workload, shot_plan) -> DiagnosticResult

# Qualification and policy
qualify_probe(target_episodes, probe_episodes) -> QualificationRecord
select_action(risk, qualified_probes, cost_model) -> DecisionRecord
post_diagnostic_state(result, qualification) -> PostTestState

# Evaluation
run_sentinel_audit(episodes, sampling_plan) -> AuditDataset
compare_policies(test_episodes, frozen_policies) -> EvaluationReport




39. Configuration requirements
 Config file                                                          Parameters that must be versioned
                                                                      Experiment ID, benchmark suite, random seeds, episode grouping,
 experiment.yaml
                                                                      timestamps and split boundaries.
                                                                      Backend identity, version, instruction/target constraints, collection
 backend.yaml
                                                                      frequency where scheduled.
                                                                      ε per benchmark/metric, confidence level, interval method, shot
 label_policy.yaml
                                                                      budgets, indeterminate rule, multiple-window correction.
                                                                      Noise family, parameter ranges, temporal schedule,
 noise_scenarios.yaml
                                                                      correlated/context assumptions, train/holdout assignment.
                                                                      Feature version, model class, hyperparameters, calibration method,
 model.yaml
                                                                      training window and uncertainty method.
                                                                      r0, qualified probe constraints, action cost vector, freshness horizon,
 decision_policy.yaml
                                                                      abstention rules and post-test outcomes.




40. Required automated tests
 Test                                                                 Expected behaviour
 Ideal Bell                                                           ZZ and XX correlations approach +1 within finite-shot uncertainty.
 Phase-flipped Bell                                                   ZZ remains +1 while XX becomes -1 in ideal mathematics.
 Identical-distribution TVD                                           TVD is zero.
 Finite-shot null                                                     Empirical TVD labels obey the validated false-alarm/coverage method.
                                                                      Inverse over-rotations and same-direction rotations produce different
 Coherent cancellation
                                                                      outputs despite equal aggregate absolute angle error.
 Parity accumulation                                                  Independent error parity follows q_m=[1-(1-2p)^m]/2.
                                                                      Unrelated edge changes do not create automatic exposure for a workload
 Unused-edge degradation
                                                                      that does not use that edge.
                                                                      Workload features/sensitivity reflect relevant perturbation under the
 Used-edge degradation
                                                                      declared noise model.
 Mapping fidelity                                                     Extracted physical operands match compiled circuit.




                                 TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 29
`````

### Original page image

![Q-SHIELD 2.1 - source page 29](QSHIELD_2_1_assets/page-29.jpg)

---

<a id="page-30"></a>
## Source page 30

### Extracted text

`````text
                                                                                             Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT


    Test                                                                            Expected behaviour
    Measurement ordering                                                            Classical-bit and register ordering are correct.
    Missing calibration                                                             Unavailable property remains missing; never substituted with zero.
    Temporal as-of join                                                             Future properties are excluded.
    Temporal pooling                                                                Within-block drift is not hidden by a pooled-only report.
                                                                                    Unsupported regime triggers abstention/monitoring rather than a confident
    Regime shift
                                                                                    out-of-domain prediction.
                                                                                    Thresholds are selected on validation only; final test data cannot affect
    Threshold leakage
                                                                                    them.
    Selective audit                                                                 Bypassed workloads can receive independent reference labels.
    Joint probes                                                                    Combined sensitivity is measured; independence is not assumed.
    Failed diagnostic                                                               Failed job never becomes a pass.
    Stale evidence                                                                  Stale data triggers re-evaluation or abstention.
    Shot accounting                                                                 Every selected diagnostic shot/circuit/job is counted consistently.




PART VIII - Team organization and research management
41. Suggested team workstreams
    Member                                              Primary ownership                                      Shared review responsibilities
                                                        Research specification; architecture;
                                                        workload-risk features; calibration                    Review statistical labels, diagnostic
    Aadhesh M N
                                                        forecasting; uncertainty; policy; model                qualification and final claims.
                                                        integration; final analysis.
                                                        Circuit construction; Qiskit transpilation;
                                                        physical layout and graph; Bell and structure          Review model input validity, probe mapping
    Joshitha S S
                                                        probes; hardware adapter and job                       and hardware evidence.
                                                        experiments.
                                                        Calibration data pipeline; data
                                                        schemas/storage; noise scenarios;                      Review evaluation reproducibility, data
    K Sanjhana
                                                        reference/audit datasets; statistical plots;           provenance and cost accounting.
                                                        dashboard/report integration.


Ownership is a proposed division of labour. Everyone should be able to explain the full Q-SHIELD system. Pair-review is
required for research-critical code. No team member should independently alter thresholds after final-test results are
visible.


42. Research meeting and change-control discipline
       Maintain a decision log for ε, shot budgets, benchmark inclusion, data splits, noise models and policy thresholds.
       Version every change to features, labels, models, probes and policy.
       Before changing a threshold after validation, create a new model/policy version and a new untouched test set.
       Record negative findings and failed experiments.
       Use a weekly integration review to compare code behaviour against the research protocol.
       Keep implementation status separate from proposed or future capabilities.

43. Final evaluation matrix
    Claim / hypothesis                                  Primary measurement                                    Required comparison or control
                                                                                                               Age-only and calibration-only; workload/mapping
    H1: workload features improve ranking               AUPRC/AUROC, Brier, recall/precision
                                                                                                               holdouts.
    H2: selective verification saves shots at target                                                           B1-B5; independent Sentinel outcomes;
                                                        End-to-end recall, shot saving, cost vector
    detection                                                                                                  common always-verify portfolio.
                                                        Target-workload sensitivity/specificity,               Paired target/probe episodes under same noise;
    H3: structure probe is more useful than Bell-only
                                                        inconclusive rate, cost                                held-out families/mechanisms.
                                                        Coverage and false-alarm rate; indeterminate           Ideal null simulations; known synthetic
    Label validity
                                                        share                                                  distributions; finite-shot stress.
    Temporal robustness                                 Per-window metrics, drift flags, stale abstentions     Chronological and regime-change holdouts.
                                                                                                               Measured paired outcomes; no independence
    Diagnostic combinations                             Joint sensitivity, specificity, overlap of misses
                                                                                                               assumption.
                                                        Backend-specific metrics and confidence                Separate physical-device archive; no pooling
    Hardware transfer
                                                        intervals                                              with simulator results.




                                          TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 30
`````

### Original page image

![Q-SHIELD 2.1 - source page 30](QSHIELD_2_1_assets/page-30.jpg)

---

<a id="page-31"></a>
## Source page 31

### Extracted text

`````text
                                                                                        Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT



44. Baseline definitions and fairness
    Baseline                                                                   Frozen definition needed
                                                                               No diagnostic shots; define whether it simply proceeds or
    B1 Never verify
                                                                               abstains on unsupported inputs.
                                                                               Predefine the same diagnostic portfolio, shot budget and cost rule
    B2 Always verify
                                                                               for every episode.
                                                                               Fixed threshold selected on validation; same calibration evidence
    B3 Age threshold
                                                                               timing.
    B4 Calibration-only                                                        Uses calibration history but no workload feature set.
                                                                               Uses supported workload features, calibrated risk, qualified
    B5 Full Q-SHIELD
                                                                               diagnostics and full policy.


For fairness, also report an all-diagnostics portfolio as an optional upper-cost comparison if useful, but do not silently
substitute it for B2. The primary always-verify denominator must be frozen before test evaluation.


45. Research acceptance gates
    Gate                                                                       Pass condition
                                                                               Finite-shot label method demonstrates declared coverage/false-alarm
    G1 Statistical validity
                                                                               behaviour on supported benchmark distributions.
                                                                               Controlled perturbations show that feature/sensitivity layers
    G2 Workload sensitivity
                                                                               distinguish workload responses within stated model assumptions.
                                                                               Each deployed probe has held-out target-workload predictive
    G3 Diagnostic validity
                                                                               qualification and explicit coverage.
                                                                               Risk model beats or meaningfully complements relevant baselines on
    G4 Predictive validity                                                     untouched temporal/domain holdouts and reports
                                                                               calibration/uncertainty.
                                                                               Independent audit shows end-to-end detection and cost at the
    G5 Decision validity
                                                                               predeclared target with confidence intervals.
                                                                               Any real-device claims trace to actual backend jobs and adequate,
    G6 Hardware validity
                                                                               honestly described sample sizes.




PART IX - Limitations, claims discipline and immediate work
46. Known limitations that remain even after revision
       Calibration values remain indirect indicators of circuit behaviour; property forecasting does not guarantee workload-
        risk prediction.
       Full-distribution TVD becomes shot-expensive as outcome space grows; proxy observables change the target and
        require separate validation.
       Confidence intervals based on i.i.d. categorical shots are not valid unchanged under temporal drift or correlated
        sampling.
       Bell-pair correlations aggregate multiple error sources and cannot certify deep circuits or isolate a unique fault.
       Structure-matched diagnostics may still fail to predict target circuits under coherent, context-dependent or unmodelled
        errors.
       Simulators cannot guarantee faithful representation of all physical hardware effects.
       Independent hardware audit sample sizes may be infeasible for strong recall guarantees; hardware claims may need
        to remain preliminary.
       Input-only domain-shift detection cannot see hidden variables that do not affect recorded features.
       Queue time, scheduling and backend changes can invalidate a diagnostic between probe and target execution.
       Workload replay may consume the same resources as the target job and must be justified economically.
       Null outcomes are valid scientific findings; the project may not outperform age-based or persistence baselines.

47. Claims matrix
    May be claimed only when...                                                Do not claim...
    Controlled simulator response matches specified synthetic perturbations.   That the system detects all real QPU failure mechanisms.
    Calibration forecast metrics are validated on future snapshots.            That good calibration forecasts prove circuit correctness.
    A probe has held-out target-workload qualification.                        That a small Bell or structure probe certifies the full circuit.
    End-to-end recall and cost pass independent held-out evaluation.           That screening recall alone is detection recall.
    Real backend jobs and appropriate sample evidence exist.                   That Aer results are hardware validation.
    Confidence interval and domain assumptions are disclosed.                  That a low probability score guarantees success.
    A reliability claim is bounded to the measured workload/condition.         That Q-SHIELD recalibrates, corrects or guarantees quantum hardware.



                                         TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 31
`````

### Original page image

![Q-SHIELD 2.1 - source page 31](QSHIELD_2_1_assets/page-31.jpg)

---

<a id="page-32"></a>
## Source page 32

### Extracted text

`````text
                                                                              Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT




48. Immediate implementation sequence
The first milestone should be the Q-SHIELD Statistical and Diagnostic Feasibility Lab. The team should not begin with the
main Random Forest classifier, complex front-end or advanced ML architecture.
 Priority                                    Task                                               Completion evidence
                                                                                                Null false-alarm and confidence coverage
 1                                           Finite-shot TVD and label testing
                                                                                                report.
                                                                                                Compiled circuit record with verified physical
 2                                           Workload extractor and mapping tests
                                                                                                operands and measurement mapping.
                                             Controlled stochastic/coherent noise               Reproducible reference outcomes and
 3
                                             experiments                                        perturbation labels.
                                                                                                Traceable target workload outcomes with
 4                                           Independent reference episode dataset
                                                                                                statistical label status.
                                                                                                Paired probe/target experiments and
 5                                           Bell/structure diagnostic qualification harness
                                                                                                qualification metrics.
                                                                                                Held-out probability and uncertainty
 6                                           Only then: main risk model
                                                                                                validation.
                                                                                                End-to-end recall/cost and evidence-report
 7                                           Policy, audit and dashboard
                                                                                                validation.


 Recommended next coding milestone
 Build the finite-shot statistical test harness, workload extractor and paired diagnostic qualification harness. A model should be
 trained only after the reference labels and diagnostic evidence are trustworthy.



49. Final engineering principle
Q-SHIELD should be designed to abstain when it lacks evidence. “Insufficient evidence to make this claim” is a correct
and valuable output for a reliability-assessment system. The project succeeds scientifically only if it can show, with
reproducible experiments, when selective verification is informative and when it is not.


APPENDIX A - Mathematical and statistical reference
 Quantity                                                             Definition / interpretation
 TVD                                                                  TVD(P,Q)=0.5 Σ_z |P(z)-Q(z)|; bounded from 0 to 1.
                                                                      D*=TVD(P_ideal,P_device); unknown and estimated from finite
 Underlying discrepancy
                                                                      samples.
 Empirical discrepancy                                                D_hat_N=TVD(P_ideal,P_hat_N).
                                                                      r=sqrt([ln(2^K-2)+ln(1/α)]/(2N)) for the stated i.i.d. multinomial
 Weissman radius
                                                                      assumptions.
 Discrepancy interval                                                 [max(0,D_hat-r), min(1,D_hat+r)].
 Label                                                                Degraded if L>ε; within tolerance if U≤ε; otherwise indeterminate.
 Screening recall                                                     P(policy escalates | target degraded).
                                                                      P(probe flags | target degraded, probe run), within qualification
 Diagnostic sensitivity
                                                                      domain.
                                                                      P(policy escalates AND selected probe flags | target degraded),
 End-to-end recall
                                                                      estimated jointly.
 Shot saving                                                          1 - Q-SHIELD diagnostic shots / always-verify diagnostic shots.
                                                                      For n independent positive cases all detected, one-sided 95% CP
 Zero-miss exact lower bound
                                                                      lower bound is 0.05^(1/n).
                                                                      q_m=[1-(1-2p)^m]/2 for m independent identical bit-flip opportunities
 Parity accumulation example
                                                                      in the specified binary parity model.




APPENDIX B - Detailed simulation record
The companion simulation package contains the Python source, README, CSV result tables and JSON summary. It uses
NumPy, Pandas, SciPy, scikit-learn and statsmodels. Fixed per-test random seeds are in the source. The tests are
synthetic mathematical/Monte Carlo tests, not Qiskit Aer or hardware jobs.




                                TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 32
`````

### Original page image

![Q-SHIELD 2.1 - source page 32](QSHIELD_2_1_assets/page-32.jpg)

---

<a id="page-33"></a>
## Source page 33

### Extracted text

`````text
                                                                                Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT


 Experiment                                 Method                                               Key result
                                            20,000 multinomial repetitions per K/N; ideal        False degraded labels rise sharply with K and
 Naive empirical TVD
                                            uniform distribution; ε=0.05.                        low N; see full CSV.
                                                                                                 Empirical interval coverage 99.2%-100% across
                                            2,000 repetitions per K/N/delta; K=2,16,64;
 Weissman interval                                                                               24 configurations; high indeterminate rates for
                                            N=1,024 to 65,536; α=.05.
                                                                                                 large K/low N.
                                                                                                 Inverse rotations TVD=0; same-direction
                                            Exact 2x2 RX matrix statevector calculation;
 Coherent rotation                                                                               rotations TVD=0.0244717; same summed
                                            10% angle-gain error.
                                                                                                 absolute angle error.
                                            p=.01 independent error opportunity;                 Binary discrepancy rises to 0.317915 at m=50
 Parity accumulation
                                            m=1,5,10,20,50.                                      while one-opportunity correlation stays 0.98.
                                            50,000 multinomial shots per block; P_A=(.6,.4),     Per-block TVD≈.1; pooled empirical TVD=.00148
 Temporal pooling
                                            P_B=(.4,.6), ideal=(.5,.5).                          and pooled true TVD=0.
                                            100,000 validation episodes; 200,000
                                                                                                 Screen recall=94.761%; escalation=28.236%;
                                            independent test episodes; synthetic score
 Policy stress                                                                                   end-to-end recall=77.067%; shot
                                            distributions; threshold frozen on validation;
                                                                                                 saving=71.765% vs same probe always.
                                            assumed Se=.82, Sp=.96.
                                                                                                 Combined sensitivity 96.723% under
                                            500,000 synthetic degraded cases; both probes
 Probe dependence                                                                                independent misses; 81.916% under shared
                                            marginal sensitivity=.82.
                                                                                                 hard cases.
                                                                                                 Random split 100% accuracy/recall;
                                            100 windows x 100 episodes; label transition at
 Temporal regime shift                                                                           chronological test 10% accuracy/0% recall
                                            feature>.82.
                                                                                                 because training had no positives.
                                            Binomial calculation for 95% chance of at least      At assumed prevalences 1%, 5%, 10%, 20%:
 Audit sample size
                                            29 positives.                                        3,834; 763; 379; 187 episodes.




APPENDIX C - Simulation reproducibility
# From the companion package directory:
python -m pip install numpy pandas scipy scikit-learn statsmodels
python qshield_2_1_simulations.py

# Outputs:
results/naive_tvd_false_alarms.csv
results/weissman_confidence_study.csv
results/weissman_shot_scaling.csv
results/coherent_rotation.csv
results/parity_accumulation.csv
results/temporal_pooling.csv
results/audit_sample_size.csv
results/summary.json


The policy stress-test implementation explicitly generates validation and test samples from separate random seeds. The
threshold is selected using validation positives only and then frozen for held-out test. The synthetic diagnostic sensitivity
and specificity are assumptions chosen to expose the difference between screening recall and end-to-end recall.


APPENDIX D - Suggested benchmark and noise registry
The first development plan also named a controlled scenario series: S0 stable noise; S1 gradual gate-error increase; S2
sudden gate-error increase; S3 one-coupler degradation; S4 readout degradation; S5 T1/T2 deterioration; S6 multiple
resources degraded; and S7 temporary spike followed by recovery. These scenario labels are retained as experiment IDs,
while N1-N7 below identify mechanism families.
 Registry                                                              Initial supported cases
                                                                       Bell, GHZ, parity/repetition, linear entangling, ring interactions, small
 Circuit families
                                                                       QFT, small Grover, selected random/Clifford circuits.
 Noise N1                                                              Independent depolarizing noise.
 Noise N2                                                              Readout noise.
 Noise N3                                                              Thermal relaxation / T1 / T2.
 Noise N4                                                              Coherent over-rotation.
 Noise N5                                                              Localized physical-edge degradation.
                                                                       Parallel-operation/context-dependent crosstalk where a custom model
 Noise N6
                                                                       supports it.
                                                                       Temporal drift: gradual, abrupt, spike, recovery and combined
 Noise N7
                                                                       changes.
                                                                       Unseen parameters, noise mechanisms, workload families, physical
 Holdouts
                                                                       mappings and later time windows.




                               TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 33
`````

### Original page image

![Q-SHIELD 2.1 - source page 33](QSHIELD_2_1_assets/page-33.jpg)

---

<a id="page-34"></a>
## Source page 34

### Extracted text

`````text
                                                                       Q-SHIELD 2.1 | RESEARCH & DEVELOPMENT BLUEPRINT




APPENDIX E - Glossary
 Term                                                          Meaning
                                                               The quantum processor and its associated
 Backend
                                                               target/instruction/calibration context.
 Calibration snapshot                                          Time-stamped set of available hardware characterization properties.
                                                               Physical interaction connection between qubits in the backend
 Coupler / edge
                                                               coupling graph.
 NISQ                                                          Noisy intermediate-scale quantum.
 QPU                                                           Quantum processing unit.
                                                               Coherence-related time constants as exposed by backend
 T1 / T2
                                                               characterization.
 TVD                                                           Total variation distance between probability distributions.
                                                               A particular compiled workload evaluated in a specific
 Workload episode
                                                               backend/time/evidence context.
                                                               Independent audit workload collection used to label examples the
 Sentinel Panel
                                                               policy may otherwise bypass.
                                                               Withholding a reliability claim because evidence or model support is
 Abstention
                                                               insufficient.
                                                               Held-out evidence that a diagnostic predicts target-workload
 Probe qualification
                                                               outcomes within a defined domain.




APPENDIX F - References reproduced from the original
proposal
The following bibliography is transcribed from QuantumShield.pdf. Bibliographic details and current availability should be
independently checked before final publication; this consolidation does not claim a fresh bibliographic audit.
[1] T. Proctor, M. Revelle, E. Nielsen, K. Rudinger, D. Lobser, P. Maunz, R. Blume-Kohout, and K. Young, “Detecting and
     tracking drift in quantum information processors,” Nature Communications, vol. 11, Art. no. 5396, 2020, doi:
     10.1038/s41467-020-19074-4.
[2] L. Rodríguez-Soriano, F. Garcia-Herrero, and C. G. Almudéver, “Predicting the temporal variability of error rates in
     superconducting quantum processors: Mitigating error accuracy loss in queue-based quantum computing platforms,”
     IEEE Software, vol. 42, no. 5, pp. 90-97, Sep./Oct. 2025, doi: 10.1109/MS.2025.3572982.
[3] IBM Quantum, “Monitor, calibrate, and benchmark,” IBM Quantum Documentation, accessed Nov. 26, 2026.
     https://quantum.cloud.ibm.com/docs/en/guides/calibration-jobs
[4] IBM Quantum, “View backend details,” IBM Quantum Documentation, accessed Nov. 26, 2026.
     https://qiskit.qotlabs.org/docs/guides/qpu-information
[5] T. Proctor, K. Rudinger, K. Young, E. Nielsen, and R. Blume-Kohout, “Measuring the capabilities of quantum
     computers,” Nature Physics, vol. 18, pp. 75-79, 2022, doi: 10.1038/s41567-021-01409-7.
[6] J. Harris and P. K. Schuhmacher, “Application-aware benchmarking on NISQ hardware using expectation value
     fidelities,” arXiv:2410.01505, version 2, Mar. 2025.
[7] A. Hashim et al., “Practical introduction to benchmarking and characterization of quantum computers,” PRX Quantum,
     vol. 6, Art. no. 030202, 2025, doi: 10.1103/PRXQuantum.6.030202.
[8] Y. V. Tomar, D. Peddireddy, and V. Aggarwal, “Graph reinforcement learning for calibration-aware quantum circuit
     routing,” arXiv:2606.12816, 2026.




                              TEAM ASCENDANTS • INTERNAL PROJECT BLUEPRINT • PAGE 34
`````

### Original page image

![Q-SHIELD 2.1 - source page 34](QSHIELD_2_1_assets/page-34.jpg)

---
