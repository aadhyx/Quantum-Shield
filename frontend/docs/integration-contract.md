# Q-SHIELD Frontend ↔ Python Backend Integration Contract

**Status: IMPLEMENTED — LOCAL PROTOTYPE.** The implemented API is documented in [`../../docs/FRONTEND_INTEGRATION.md`](../../docs/FRONTEND_INTEGRATION.md). The route surface below is live in `src/qshield/api/server.py` and is consumed by `PythonApiAdapter`.

## Topology

```text
Browser UI (framework-free TypeScript)
        │
        ▼
PythonApiAdapter (only frontend network boundary)
        │ same-origin HTTP on 127.0.0.1
        ▼
qshield.api.server (stdlib HTTP server)
        │
        ▼
qshield.reporting.evidence.EvidenceReport
        │
        ▼
Existing Q-SHIELD research outputs and report serializers
```

The Python package remains the system of record. The frontend does not import Python, duplicate the Pydantic model, or infer missing values.

## Implemented routes

| Endpoint | Method | Behaviour |
|---|---|---|
| `/api/v1/health` | GET | API status and package version |
| `/api/v1/overview` | GET | Backend/report status and evidence metadata |
| `/api/v1/evidence/current` | GET | Current report envelope |
| `/api/v1/evidence/current` | POST | Canonical schema validation and in-memory activation |
| `/api/v1/evidence/sample` | POST | Reload bundled sample report |
| `/api/v1/workloads` | GET | `workload_record`, if present |
| `/api/v1/calibrations` | GET | `calibration_evidence`, if present |
| `/api/v1/risk-assessments` | GET | `risk_assessment`, if present |
| `/api/v1/diagnostics` | GET | qualifications, decision, diagnostic result when present |
| `/api/v1/evidence-reports` | GET | Active report metadata and provenance |
| `/api/v1/evidence/current/export.json` | GET | `EvidenceReport.to_json()` |
| `/api/v1/evidence/current/export.csv` | GET | `EvidenceReport.to_csv()` |

## Schema and data integrity

`EvidenceReport` in `src/qshield/reporting/evidence.py` is authoritative. The frontend sends the uploaded JSON to the local API and only displays it as schema-validated after the Pydantic model accepts it. A schema-invalid upload returns HTTP 422 and does not replace the active report.

Report fields are mapped conservatively:

- `workload_record` → workload collection
- `calibration_evidence` → calibration collection
- `risk_assessment` → risk collection
- `qualifications`, `decision`, and `diagnostic_result` → diagnostics collection
- `section_provenance` remains attached to diagnostic records and is retained in the full report

When a field is absent, the API returns an empty collection and explains that the report does not supply that section. It does not synthesize values or derive one section from another.

The UI keeps the report-wide `evidence_class` and section-level provenance visible. The bundled sample is `SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL`; it is not a quantum simulator or physical-device measurement.

## Operational and security contract

- HTTP service binds to `127.0.0.1` by default and serves UI and API from one origin.
- Maximum accepted report payload is 5 MiB.
- Uploads are validated in memory and are not persisted to disk.
- The bundled example is loaded at startup; a newly uploaded report replaces it only for the current server process.
- No experiment execution, simulator control, provider authentication, QPU job submission, or hardware access is exposed.
- This prototype has no authentication and must not be exposed on a public interface.

## Remaining scope

The integration is suitable for a local evidence-viewer prototype. It is not a full experiment-control console, a production multi-user service, or a hardware execution interface. Those capabilities require separate reviewed API contracts, persistence/security design, and independent tests.
