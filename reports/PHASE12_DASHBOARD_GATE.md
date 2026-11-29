# Phase 12 — Dashboard and evidence contract gate

**Implementation status:** COMPLETE FOR OFFLINE EVIDENCE VIEWER
**Streamlit runtime status:** NOT EXECUTED IN THIS BUILD ENVIRONMENT
**Research reproducibility gate:** OPEN

## Implemented

- Six sections from the Q-SHIELD blueprint: Overview, Workload Mapping, Calibration Intelligence, Risk Intelligence, Diagnostic Centre, and Evidence Report.
- Read-only upload of archived `EvidenceReport` JSON. No provider connection, credential loading, measurement generation, or job submission path exists in the dashboard.
- Per-section provenance labels: `MEASURED_HARDWARE`, `SIMULATED`, `PREDICTED`, `DERIVED`, `RECORDED_EXTERNAL`, and `ENGINEERING_FIXTURE`.
- Separate `aggregate_quality` and `temporal_stability` evidence fields and separate displays. These axes are never inferred from one another.
- JSON and CSV exports through the validated `EvidenceReport` model.
- Pinned optional dependency `streamlit==1.67.0`; core dependencies remain free of Streamlit.
- Sample report `examples/qshield_analytic_toy_seed20261129_evidence.json`, clearly labelled as synthetic analytic toy-model evidence.

## Tests executed

- Valid report parsing and provenance validation.
- Rejection of malformed JSON and unknown provenance labels.
- Six-tab rendering contract using a headless Streamlit test double.
- JSON export parseability and CSV field coverage.
- Empty upload state and invalid upload early exit.
- Full repository suite: **154 passed, 2 skipped**; skips are the Qiskit/Aer optional integration tests.
- Core package wheel built successfully and passed an isolated-target import / EvidenceReport construction smoke test.

The headless tests are not represented as a real Streamlit/browser integration test. The pinned Streamlit wheel could not be installed here because the environment's package-index DNS resolution failed. The browser launch remains an external verification step.

## Remaining Phase 12 exit work

The final-paper deliverable cannot truthfully be completed as a results paper until simulator-backed physical probe studies and independently labelled evaluation datasets exist. The current working manuscript remains a methods/software draft. Any synthetic results remain in the separately labelled feasibility supplement and sample dashboard report.

The overall project exit gate therefore remains OPEN: another researcher can reproduce the implemented software and synthetic feasibility study, but cannot yet reproduce physical diagnostic qualification, hardware transfer or real-data H1/H2/H3 claims because those data do not exist in the archive.
