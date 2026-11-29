# Q-SHIELD Frontend Integration

**Status: IMPLEMENTED — LOCAL PROTOTYPE**

The standalone TypeScript frontend is integrated with the canonical Python evidence model through a same-origin, loopback-only HTTP service. The service is an evidence viewer and validator. It does not run experiments, launch simulators, submit provider jobs, or access quantum hardware.

## Start the integrated application

From the repository root, with the project virtual environment active:

```bash
python scripts/serve_frontend.py
```

Open <http://127.0.0.1:4173>.

The server binds to `127.0.0.1` by default. Keep it on loopback; do not expose this unauthenticated prototype on a public interface.

The bundled analytic-toy report is loaded at startup, after validation using `qshield.reporting.evidence.EvidenceReport`. It is synthetic analytic Monte Carlo evidence only, not Qiskit/Aer or physical-hardware data.

## API routes

All routes are served on the same origin as the static frontend, avoiding cross-origin configuration.

| Route | Method | Contract |
|---|---|---|
| `/api/v1/health` | GET | Local API availability and backend version |
| `/api/v1/overview` | GET | Backend state, active report metadata, evidence class, schema validation state |
| `/api/v1/evidence/current` | GET | Active validated `EvidenceReport`, or an explicit empty state |
| `/api/v1/evidence/current` | POST | Validate and activate an uploaded JSON `EvidenceReport` |
| `/api/v1/evidence/sample` | POST | Reload the bundled analytic-toy example |
| `/api/v1/workloads` | GET | `workload_record`, if supplied by the active report |
| `/api/v1/calibrations` | GET | `calibration_evidence`, if supplied by the active report |
| `/api/v1/risk-assessments` | GET | `risk_assessment`, if supplied by the active report |
| `/api/v1/diagnostics` | GET | Qualifications, decision and diagnostic result, when present |
| `/api/v1/evidence-reports` | GET | Active report metadata and section provenance |
| `/api/v1/evidence/current/export.json` | GET | Canonical `EvidenceReport.to_json()` export |
| `/api/v1/evidence/current/export.csv` | GET | Canonical `EvidenceReport.to_csv()` export |

Collection responses use the shape:

```json
{
  "api_version": "v1",
  "records": [],
  "available": true,
  "source": "python-api",
  "message": "..."
}
```

An empty section is a valid state. The API does not derive missing workload, calibration, risk, or diagnostic values from unrelated fields. Section provenance is retained where the evidence model provides it.

## Validation and storage behaviour

- The upload endpoint accepts `application/json` and a maximum payload of 5 MiB.
- The server validates bytes with the canonical `EvidenceReport.model_validate_json` model.
- Schema-invalid uploads return HTTP 422 and do not replace the currently active report.
- The original client-provided filename is reduced to a basename before it is displayed.
- The active report is held in process memory only. It is not written to disk and is reset to the bundled example when the server restarts.
- The interface sends uploaded reports to `127.0.0.1` only; it does not send evidence to a remote/cloud service.
- The server does not implement experiment execution or any QPU operation.

## Frontend development

The `frontend/` directory remains independently maintainable. Node.js 20+ and npm are needed only when changing/building frontend sources:

```bash
cd frontend
npm install
npm test
```

The build output is committed under `frontend/dist/` so the integrated Python launcher can serve the frontend without requiring Node.js at runtime.

## Tests

Python API tests cover the local API, schema-valid report loading, schema-invalid upload rejection, preservation of the previously active report, collection extraction, and canonical exports. Frontend tests cover page rendering, upload constraints, adapter mapping, schema-validation errors, and backend-disconnected behaviour.
