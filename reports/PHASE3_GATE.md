# Phase 3 gate — Calibration intelligence and temporal provenance

**Status: IMPLEMENTATION CANDIDATE — GATE OPEN**

| Gate condition | Status | Evidence / remaining work |
|---|---|---|
| Preserve raw provider response | Implemented for adapter payloads | SHA-256-addressed JSON raw archive |
| Normalize exposed calibration fields | Implemented against explicit interchange schema | Provider-specific field mapping not yet implemented |
| Preserve property / snapshot / retrieval / backend-update timestamps | Implemented in contract | Backend update remains optional when not exposed |
| Preserve missingness; never invent values | Implemented and tested | Provider adapters must map provider missing states correctly |
| As-of join blocks future records | Implemented and tested | Uses retrieval time and property timestamp |
| Workload-resource relevance | Implemented for explicit `backend`, `qubit:N`, `edge:A-B` IDs | Provider mapping must be verified against selected backend |
| Rolling level, variance, changes and trend | Implemented descriptively | Five-record default is not a validated model choice |
| Submission / execution / completion separation | Contract implemented and tested | Real job lifecycle adapter not yet implemented |
| Real backend collection | **Not verified** | No credentials/backend access in build environment |

The phase exit gate is not passed. No hardware calibration or provider compatibility is claimed.
