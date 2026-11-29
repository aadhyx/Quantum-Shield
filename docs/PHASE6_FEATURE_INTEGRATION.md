# Phase 6 — Workload Sensitivity and Feature Integration

**Project:** Q-SHIELD 2.1 — *Workload-Aware Selective Verification for Reliability Assessment of Noisy Quantum Circuits*  
**Subtitle:** Quantum Stability and Hardware Integrity Evaluation through Lightweight Diagnostics  
**Team:** Ascendants — Aadhesh M N, Joshitha S S, K Sanjhana  
**Implementation version:** `phase6.1.0`  
**Evidence status:** Software implementation and dependency-independent tests executed; Qiskit/Aer and hardware verification remain open.

## 1. Scope and evidence boundaries

Phase 6 adds the feature representation

\[
 x(W,t)=[\phi(W),\psi(H_t),\Delta,S(W)]
\]

where \(\phi(W)\) is derived from the transpiled workload, \(\psi(H_t)\) is a backend- and resource-scoped calibration-history view, \(\Delta\) contains time/freshness evidence, and \(S(W)\) contains controlled synthetic-noise sensitivity evidence.

This implementation extends the supplied Phase 5 repository. It does not replace Phases 0–5, train a production risk model, or assert that the research hypothesis has been validated. The separate `QuantumShield.md` blueprint was not present in the delivered inputs; implementation was therefore mapped against the Phase 6 requirements in the execution prompt and the archived Phase 0–5 source/docs. A line-by-line comparison with that missing blueprint remains outstanding.

Evidence labels used in this document:

- **Implemented:** source code exists.
- **Unit-tested:** an isolated test was executed successfully.
- **Integration-tested:** Phase 6 was exercised across existing phase contracts using deterministic test doubles.
- **Simulator-verified:** an actual Qiskit Aer run was executed. This has **not** occurred in this environment.
- **Hardware-verified:** actual backend jobs/calibration evidence were collected and audited. This has **not** occurred.
- **Not evaluated:** no labeled research dataset was supplied; no empirical ablation result is claimed.

## 2. Architecture

```text
Phase 2 WorkloadSnapshot
        | (conservative adapter; final layout only)
        v
Phase 1 WorkloadRecord ----------------------+
        |                                     |
        v                                     v
workload.py: phi(W)                  Phase 3 CalibrationSnapshot
                                              |
                                              v
                                    calibration_asof_join(..., t)
                                              |
                                              v
                                    calibration.py: psi(H_t)
                                              |
Phase 3 ExecutionTiming ----------------------+----> freshness.py: Delta
        |                                     |
        +-- explicit information-availability timestamp required
                                              |
Phase 5 NoiseProfile + CircuitRunner          |
        |                                     |
        v                                     |
run_paired_episode + finite differences        |
        |                                     |
        v                                     |
Phase 6 sensitivity sweep --------------------+
        |
        v
features.pipeline.build_feature_vector
        |
        v
FeatureVector v1.0.0 (four families; no evaluation labels)
        |
        +--> deterministic JSON/fingerprint
        +--> grouped chronological ablation evaluator (labels separate)
        +--> serialized-vector leakage audit
```

Main implementation modules:

| Module | Responsibility |
|---|---|
| `qshield.features.schema` | Immutable feature records, family/status metadata, lineage, canonical JSON and fingerprints |
| `qshield.features.workload` | Transpiled workload features and Phase 2 snapshot adapter |
| `qshield.features.calibration` | Phase 3 as-of join integration, resource features, missingness and unit checks |
| `qshield.features.freshness` | Prediction/execution freshness and lifecycle availability gates |
| `qshield.simulation.sensitivity` | Paired finite-difference sweeps and exact replay comparison |
| `qshield.features.sensitivity` | Convert sweeps to mechanism-specific feature atoms |
| `qshield.features.pipeline` | Unified four-family `FeatureVector` generation |
| `qshield.features.ablation` | Grouped chronological evaluation and training-only normalization |

## 3. Versioned feature schema and lineage

Each `FeatureValue` contains:

- `name`, `family` (`workload`, `calibration`, `freshness`, `sensitivity`), `value`, `data_type`, and `unit`;
- `status` (`OBSERVED`, `MISSING`, `UNSUPPORTED`, `NOT_APPLICABLE`, or `NOT_AVAILABLE_AT_PREDICTION`);
- an explicit `missing_reason` for every non-observed feature;
- `source_refs`, `event_timestamp`, `information_available_at`, `extractor_version`, and `schema_version`.

`FeatureVector` contains its schema/extractor version, workload and backend IDs, prediction timestamp and feature tuple. Feature names must be unique. Its validator rejects any observed feature whose event or information-availability timestamp is later than `prediction_time`. Extra fields are forbidden, so evaluation labels cannot be added to the vector. Labels belong in the ablation dataset envelope, not the input schema.

`FeatureVector.to_json()` emits canonical key-sorted JSON. `FeatureVector.fingerprint` is SHA-256 over that canonical representation. Missing values are represented as `null` plus an explicit status/reason; they are never silently replaced with zero in feature generation.

## 4. Workload features — `phi(W)`

Input: the existing immutable `qshield.contracts.models.WorkloadRecord`. The feature extractor does not accept a source `QuantumCircuit` as an alternate feature source; it derives physical interaction information from the transpiled record.

Extracted when supported by that record:

- backend name/version, target fingerprint (when explicitly recorded), instruction set;
- used physical-qubit IDs/count and final virtual-to-physical layout mapping;
- depth, two-qubit depth and two-qubit gate count;
- two-qubit gate fraction when ordered operations are present;
- per-instruction gate counts, operation count, and ordered instruction records including physical qargs and parameters;
- physical interaction edges, edge-use counts, edge reuse summaries and used-edge density;
- measurement count, measured physical qubits, classical-bit cardinality, and the original ordered physical-qubit-to-classical-bit mapping;
- scheduled duration, transpiler seed and settings reference when recorded.

Explicit limitations are preserved as feature statuses:

- `WorkloadRecord` has no independent source logical-qubit count. `mapped_virtual_qubit_count` may be calculated from a stored layout, but it is not relabeled as the full logical-qubit count.
- The record has no operation-to-layer assignment. Exact parallelism and two-qubit parallelism are `UNSUPPORTED`; operation order alone does not establish concurrency.
- A missing schedule duration is `MISSING`; it is not synthesized from depth or gate count.
- The target fingerprint remains missing unless a verified value was supplied. A hash of the instruction set is not passed off as a hardware target fingerprint.
- If the ordered operation sequence is not present, gate counts are not invented from an instruction-set name list.

### Phase 2 adapter

Phase 2's `extract_workload()` returns a `WorkloadSnapshot`; the common contract used by Phase 3 is `WorkloadRecord`. `workload_record_from_snapshot()` adapts the documented snapshot fields without importing Qiskit. It copies only the **final** layout to `WorkloadRecord.layout`; it does not call an initial layout a final mapping. The adapter verifies that two-qubit operation/edge-use counts reconcile. A zero-qubit-argument operation cannot be represented by the current `OperationRecord` contract and is rejected instead of assigned a fake qubit.

The snapshot adapter requires the caller to provide workload event time and provenance/availability time. These timestamps are not present in `WorkloadSnapshot`, so the adapter does not fabricate them.

## 5. Calibration-history features — `psi(H_t)`

Input: existing Phase 3 `CalibrationSnapshot` records. Feature extraction calls `calibration_asof_join(backend_name, workload, records, prediction_time, rolling_window=...)` and uses only the returned selected records and history features.

The current join's supported resource identifiers are exactly:

- `backend`;
- `qubit:<physical_index>` for physical qubits used by the transpiled workload;
- `edge:<lower_index>-<higher_index>` for used interaction edges.

Wrong-backend records and resources not touched by the workload do not contribute to the vector. Availability requires `retrieved_at <= prediction_time`; when `property_timestamp` exists it must also be no later than prediction time. Retrieval time remains the conservative information-availability timestamp.

For each selected resource/property series, the feature layer carries latest observed value, age, rolling mean, rolling population variance, absolute change, relative change, OLS trend per hour, observed/missing counts and whether the latest record was explicitly missing. Source snapshot/record/raw-payload references and timestamps are retained.

Additional safeguards:

- missing values are not replaced by zero;
- variance is marked missing unless at least two observed readings exist (the Phase 3 helper's singleton zero sentinel is not presented as an estimated variance);
- changes/trends require sufficient history;
- histories with conflicting units are not combined into a numeric rolling statistic;
- the default rolling window is five records as in Phase 3, not a validated forecasting horizon or freshness threshold.

The feature vector does not include counts of future records excluded by an as-of join. Those counts depend on seeing future data and are therefore not model inputs.

## 6. Temporal freshness — `Delta`

Two distinct quantities are retained:

\[
\Delta_{\mathrm{prediction}}=t_{\mathrm{prediction}}-t_{\mathrm{snapshot}}
\]

\[
\Delta_{\mathrm{execution}}=t_{\mathrm{execution\ start}}-t_{\mathrm{snapshot}}
\]

`freshness.delta_prediction_seconds` uses the newest relevant selected snapshot timestamp, and a per-resource version is also emitted (`freshness.<resource_id>.delta_prediction_seconds`). Retrieval age at prediction is separate from snapshot age.

`delta_execution` is not substituted for `delta_prediction`. It is emitted only when:

1. an `ExecutionTiming` record is supplied;
2. the caller supplies `execution_timing_available_at` (the time that lifecycle information became available);
3. that availability timestamp is no later than prediction time;
4. the execution-start event itself is no later than prediction time.

A resource-specific execution delta is calculated against that resource's latest selected snapshot. Submission, execution-start and completion timestamps are retained as datetime-valued features only when both the record and the event were known by prediction time. Queue latency and execution duration are similarly gated. Future lifecycle timestamps are represented only as `NOT_AVAILABLE_AT_PREDICTION`, without exposing their future values.

`ExecutionTiming` in the earlier contract does not contain an ingestion/availability timestamp. Phase 6 therefore requires the caller to provide it separately; otherwise lifecycle inputs are withheld.

## 7. Workload sensitivity — `S(W)`

For a mechanism-conditioned parameter \(\eta_e\), workload \(W\), and perturbation \(\delta\), the sweep estimates the forward finite difference:

\[
S_e(W;\eta_e,\delta)\approx
\frac{D(W;\eta_e+\delta)-D(W;\eta_e)}{\delta}.
\]

The baseline profile is first resolved at the specified Phase 5 temporal step. Each positive or negative nonzero delta is then applied to the selected parameter and revalidated through `make_profile()`.

### Execution and discrepancy definition

The sweep calls Phase 5's `run_paired_episode()` for every baseline and perturbed point. That preserves the paired profile, target/probe records, deterministic role-specific seed derivation and full simulator output records. For a given replicate, the same root seed/episode ID is reused across all perturbations (common random-number pairing).

For this implementation, \(D\) is the empirical TVD between the target's finite-shot ideal-run counts and its finite-shot noisy-run counts:

\[
\widehat D=\frac12\sum_{z\in\mathcal A}
\left|\widehat P_{\mathrm{ideal}}(z)-\widehat P_{\mathrm{noisy}}(z)\right|,
\]

where \(\mathcal A\) is the union of outcomes present in the two returned count maps. It is a finite-shot simulator estimate, not an exact statevector probability and not a Phase 4 hardware reference label. Finite-shot reference variability contributes to the estimated response variability.

### Preserved evidence

The result retains:

- baseline and every perturbed paired episode, including full returned counts;
- mechanism ID, parameter, baseline value at the selected time step and every delta/value pair;
- per-replicate discrepancy and slope, full response curve, mean/standard deviation/standard error and a descriptive normal-approximation interval when at least two replicates exist;
- circuit identity/fingerprint, profile and resolved-profile fingerprints, per-role seeds, shots, time step, runner class, package versions and configuration fingerprint;
- a replay fingerprint and `verify_exact_replay()` comparison.

The interval is descriptive over repeated replicate slopes; it is not claimed as a distribution-free confidence guarantee. At one replicate, variability and interval fields remain null. The code does not assume monotonic response curves and stores the entire curve rather than only one scalar.

### Mechanism coverage and limits

The sweep is generic over Phase 5 `NoiseProfile` and `CircuitRunner` interfaces. Actual simulator coverage is bounded by the runner:

| Mechanism | Phase 5 adapter status | Phase 6 interpretation |
|---|---|---|
| Depolarizing | Aer translation implemented | Sweep path implemented; Aer execution unverified here |
| Asymmetric readout | Aer translation implemented | Sweep path implemented; Aer execution unverified here |
| Thermal T1/T2 | Aer translation implemented with `T2 <= 2*T1` | Sweep path implemented; units must be consistent; execution unverified here |
| Coherent over-rotation | Aer RZZ channel on CX-family gates | Sweep path implemented; this adapter-specific error is not universal coherent noise; execution unverified here |
| Localized edge degradation | Aer two-qubit edge channel | Circuit/simulator edge indices must match the transpiled physical mapping; execution unverified here |
| Correlated/context | Correlated ZZ Pauli channel is implemented | It is **not** proof of context-dependent crosstalk |
| Crosstalk | Stock Aer adapter raises `UnsupportedAerMechanism` for `crosstalk_p` | Explicitly unsupported; use an independently validated context-aware custom runner before claiming support |
| Temporal drift | Phase 5 deterministic profile schedule (`at_step`) | Sweep can compare sensitivity at an explicitly declared temporal step; it is a synthetic schedule, not observed hardware drift |

Every sweep is tagged `synthetic_simulator`. These derivatives are model-conditioned simulation responses, not universal physical sensitivities, root-cause attribution, or evidence of hardware susceptibility.

## 8. Unified pipeline and I/O

Primary API:

```python
from qshield.features import build_feature_vector

vector = build_feature_vector(
    workload_record,
    prediction_time=prediction_time,
    calibration_records=calibration_snapshots,
    execution_timing=execution_timing,  # optional
    execution_timing_available_at=timing_record_available_at,  # required to use timing
    sensitivity_evidence=((sweep_result, sweep_available_at),),
)

payload = vector.to_json()
fingerprint = vector.fingerprint
```

The pipeline accepts no `ReferenceExecution`, `ReferenceLabel`, or target label. Sensitivity evidence is rejected if its information-availability timestamp is after prediction time. Feature-family schemas are stable and versioned; changing their meaning requires an extractor/schema version change.

### CLI feature extraction

For an existing `WorkloadRecord` JSON:

```bash
python experiments/phase6/run_feature_extraction.py \\
  --workload-json data/processed/workload.json \\
  --workload-format record \\
  --calibration-jsonl data/processed/calibration/snapshots.jsonl \\
  --prediction-time 2026-11-29T12:00:00+05:30 \\
  --output data/processed/features/vector.json
```

For the Phase 2 `WorkloadSnapshot` JSON, pass `--workload-format phase2-snapshot` and also provide `--workload-created-at` and `--workload-available-at`. The latter two are required because Phase 2 snapshot metadata does not carry event/availability timestamps.

## 9. Feature ablation and validation

The ablation evaluator accepts a JSONL envelope with fields `episode_id`, `group_id`, `timestamp`, `label` (0/1), and `feature_vector`. The label is parsed outside the strict `FeatureVector` model and is only supplied to the evaluator.

The split unit is the declared group. Groups are ordered by their time interval, kept intact, and placed into contiguous approximately 60/20/20 train/validation/locked-test partitions. Overlapping group intervals are rejected; aggregate correlated episodes into predeclared chronological windows before running the ablation. At least three groups are required.

Predeclared ablations:

1. Workload only.
2. Calibration only.
3. Temporal/freshness only.
4. Sensitivity only.
5. Workload + calibration.
6. Workload + calibration + freshness.
7. Full representation.

A fixed, lightweight L2 logistic-regression baseline is used. Numeric/boolean scalar features are included; categorical encoding is not implemented. Numeric-column selection, median imputation, missingness indicators, means and scales are learned using **training rows only**. The threshold is fixed at 0.5 and is not tuned on test labels. AUPRC, AUROC, Brier score, precision and recall are reported where mathematically defined. No confidence intervals are currently produced by the ablation script.

No project dataset or held-out labels were included in the supplied Phase 5 archive. Therefore, the ablation script and test-fixture execution are implemented, but **no research ablation result or performance improvement is claimed**.

## 10. Leakage/integrity controls

Automated checks cover:

1. future calibration retrieval/property times are excluded by Phase 3 as-of logic;
2. other-backend records are excluded;
3. unused qubit/edge resources do not enter the join;
4. missing calibration values remain missing;
5. prediction and execution deltas are not conflated; lifecycle values require event and availability gates;
6. measurement map ordering is retained;
7. physical mapping comes from the final transpiled layout/physical operands;
8. sensitivity sweeps replay with identical seeds/configuration/output;
9. mechanism IDs and profile fingerprints remain separated;
10. reference labels are not accepted by feature-vector schema/pipeline;
11. ablation preprocessing is fitted on train only;
12. chronological groups are disjoint and strictly ordered.

The standalone `run_leakage_audit.py` checks serialized vectors for invalid future timestamps and label-like feature names. It complements, but does not replace, join-level unit tests. It cannot certify that external timestamps supplied by an adapter are truthful.

## 11. Reproducibility and commands

Core/dependency-independent checks:

```bash
pytest -q
python -m compileall -q src/qshield experiments/phase6
```

Optional Qiskit/Aer checks (not run in the current environment):

```bash
uv sync --extra quantum --extra dev
uv run pytest -q
uv run python experiments/phase6/run_sensitivity_sweeps.py \\
  --profile depolarizing_gate \\
  --target-qpy artifacts/workloads/<target>.qpy \\
  --workload-id <workload-id> \\
  --output artifacts/reports/phase6_sensitivity.json
```

Other experiments:

```bash
python experiments/phase6/run_feature_ablations.py \\
  --dataset data/processed/phase6_labeled_examples.jsonl \\
  --output reports/phase6_ablations.json

python experiments/phase6/run_leakage_audit.py \\
  --features-jsonl data/processed/phase6_feature_vectors.jsonl \\
  --output reports/phase6_leakage_audit.json
```

The Aer sweep CLI loads exactly one QPY circuit per input path. When no probe QPY is supplied, it uses the target circuit as the probe; this is a reproducibility convenience, not a structure-matched probe qualification. A family-specific probe must be supplied for a scientific target/probe comparison.

## 12. Known limitations and next evidence required

- `QuantumShield.md` was not part of the delivered inputs; perform a blueprint line-by-line audit when it is supplied.
- Qiskit and Qiskit Aer are not installed in the validation environment; no Phase 2 or Phase 5 Aer integration test ran.
- No real backend adapter, hardware calibration, hardware execution, or QPU run was available.
- Phase 2 `WorkloadSnapshot` lacks event/availability timestamps and a generally exposed target fingerprint. The adapter requires caller-supplied timestamps and optional fingerprint.
- `WorkloadRecord` does not retain logical-qubit count, layer-level parallelism, or operation-level classical operands. The separate ordered measurement map is retained; unsupported features are not invented.
- Phase 3 currently selects `backend`, `qubit:N`, and `edge:A-B` resource IDs. Although the temporal module's docstring mentions `gate:*` as an example, the executable selector does not currently include those IDs; Phase 6 follows the executable contract and does not silently widen the join.
- Phase 3 `ExecutionTiming` lacks an information-availability timestamp. Callers must provide it separately to the Phase 6 API.
- Aer channel mappings need analytic/reference validation, especially thermal units, coherent gate attachment and localized-edge physical index semantics.
- Correlated ZZ noise is not context-dependent crosstalk.
- Sweep estimates use finite-shot ideal counts rather than exact ideal probabilities. More replicates/shot budgets and an exact reference strategy should be preregistered before benchmark claims.
- The ablation baseline is numeric-only and intentionally simple. No model selection, category encoder, uncertainty calibration or research performance claim is included.
- No sensitivity/ablation results from a real project dataset were generated.

**Phase 6 software implementation status:** implemented and dependency-independent tests passed. **Research/validation gate:** open.
## 11. Reproducibility and verification commands

Run commands from the repository root after installing the project's pinned base and development dependencies:

```bash
python -m pip install -e ".[dev]"
pytest -q
python -m compileall -q src/qshield/features src/qshield/simulation/sensitivity.py experiments/phase6
python - <<'PY'
from pathlib import Path
import yaml
config = yaml.safe_load(Path("configs/phase6_features.yaml").read_text(encoding="utf-8"))
assert isinstance(config, dict) and config
print("Phase 6 config OK")
PY
```

For simulator integration, install the repository's existing optional quantum extra without changing its version pins, then run the optional integration tests:

```bash
python -m pip install -e ".[dev,quantum]"
pytest -q tests/integration/test_phase5_aer.py tests/integration/test_workload_lab_qiskit.py
```

The final CLI smoke checks generated a 43-feature vector from a deterministic test `WorkloadRecord`; ran all seven ablations on ten synthetic examples with a 6/2/2 chronological split; and audited one serialized vector with zero findings. These are executable-path checks, not project-data research metrics.

The sensitivity experiment records `root_seed`, derived replicate seeds, perturbation list, profile and circuit fingerprints, shot count, runner class, package versions, resolved temporal step, raw paired episode outputs and replay fingerprint. Keep the same QPY circuit files, package environment, profile configuration and invocation to reproduce a sweep. `verify_exact_replay(first, replayed)` checks exact recorded-result equality.

No simulator integration command is reported as executed in the present environment: Qiskit/Aer were absent. Hardware runs require separately configured provider access and must be recorded as hardware-origin evidence; synthetic profiles are not calibration snapshots.
