# Q-SHIELD Frontend — Integration and Validation Report

## Result

The independent TypeScript frontend is integrated into the Q-SHIELD Python repository under `frontend/`. A same-origin local API connects the UI to the canonical `EvidenceReport` Pydantic model without changing the quantum research algorithms.

## Integrated architecture

- `src/qshield/api/server.py` provides the loopback-only HTTP API and static frontend server using Python's standard library; no additional Python runtime dependency was introduced.
- `scripts/serve_frontend.py` starts the integrated application at `http://127.0.0.1:4173`.
- `frontend/src/adapters/PythonApiAdapter.ts` is the frontend's only network boundary.
- The API validates uploads using `EvidenceReport.model_validate_json`.
- The active report is held in memory only; invalid uploads are rejected without replacing the active report.
- Canonical `EvidenceReport.to_json()` and `.to_csv()` implementations power exports.
- The bundled sample report is loaded on server startup and remains explicitly classified as synthetic analytic Monte Carlo evidence.
- No experiment, Aer simulator, IBM Runtime, or hardware execution endpoint is exposed.

## UI sections

| Section | Integrated behaviour |
|---|---|
| Overview | Live local API state, evidence class, report status, canonical schema validation state |
| Workload Mapping | Displays `workload_record` when present; otherwise explains the missing field |
| Calibration Intelligence | Displays `calibration_evidence` when present; no forecast is inferred |
| Risk Intelligence | Displays `risk_assessment` when present; risk remains an estimate, not a diagnosis |
| Diagnostic Centre | Displays qualifications, decision, and diagnostic result with section provenance |
| Evidence Report | JSON upload to localhost, Pydantic schema validation, provenance inspection, canonical JSON/CSV exports |

## Tests and checks

| Check | Result |
|---|---:|
| Original Python backend tests | 154 passed, 2 skipped |
| Python tests after integration | 159 passed, 2 skipped |
| Frontend tests before integration | 9 passed, 0 failed |
| Frontend tests after integration | 13 passed, 0 failed |
| TypeScript build | Passed |
| Python API health and overview | Covered by local HTTP integration tests |
| Schema-valid upload | Covered by API integration test |
| Schema-invalid upload and preservation of active report | Covered by API integration test |
| Canonical JSON and CSV export routes | Covered by API integration test |
| Live HTTP smoke check (UI root, health, overview) | HTTP 200 |
| Python wheel import check (including `qshield.api`) | Passed |

The two skipped Python tests require optional Qiskit/Aer integration packages and were not treated as passed quantum integration tests.

## Scope limitations

- The frontend is a local evidence viewer, not an experiment runner.
- The service binds to loopback and has no authentication; it must not be publicly exposed.
- The active report is in-memory only and resets to the bundled sample on restart.
- Only records actually represented in the active `EvidenceReport` are shown. The sample does not contain every optional section.
- Browser visual QA in a real desktop browser should still be performed before external release; headless Chromium did not complete in the build container. The tests are unit and HTTP integration tests, not a full browser automation suite.
- There is no authenticated GitHub push or external project-submission confirmation in this report.
