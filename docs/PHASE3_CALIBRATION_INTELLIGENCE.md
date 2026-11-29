# Phase 3 — Calibration intelligence and temporal provenance

## Scope from the blueprint

Phase 3 collects and normalizes backend calibration evidence without inventing unavailable
properties. Required provenance layers are property timestamp, snapshot timestamp, retrieval
time, and backend update time. It also requires leakage-resistant as-of joins, rolling level /
variance, changes / trends, explicit missingness, and separate submission, execution-start,
and completion times.

## Implemented

- `CalibrationSnapshot.backend_updated_at` now preserves backend-level update time separately.
- `qshield.calibration.collector` defines a provider adapter boundary, writes the exact raw
  JSON response once (content-addressed by SHA-256), then writes normalized JSONL records.
- Normalization accepts an explicit interchange schema; it does not introspect arbitrary SDK
  objects or guess provider property layouts.
- Missing values are represented by `MissingStatus`; absent values are never converted to 0.
- `calibration_asof_join` filters by backend, workload resources, retrieval availability time,
  and property timestamp. It reports excluded future and wrong-backend records.
- Descriptive features include latest value, age, rolling mean / population variance, absolute
  and relative change, OLS trend per hour, and observed / missing counts.
- `ExecutionTiming` stores submission, execution-start, completion, and shot count separately.
- JSONL round-trip persistence and deterministic fixture tests are included.

## Interchange payload contract

A provider adapter must return a JSON-compatible mapping with `backend_name`, `properties`,
and optional `backend_version`, `snapshot_id`, `snapshot_timestamp`, `backend_updated_at`,
`source_system`, and `source_record_id`. Each property has `property_name`, `resource_id`,
optional `value`, `unit`, `property_timestamp`, and `missing_status`. If `value` is absent,
normalization marks it `NOT_EXPOSED`; a provider adapter should supply a more specific status
when it knows the reason. Resource IDs are explicit (`backend`, `qubit:4`, `edge:4-5`); the
join never infers which physical elements a property describes.

## Important limits / evidence boundary

- No live provider adapter is implemented or authenticated. No hardware calibration was
  collected in this phase.
- The current collector is a tested provider-neutral boundary plus recorded-payload importer;
  IBM Runtime/provider field extraction remains an adapter-specific task after SDK/API version
  confirmation.
- `backend_updated_at` is optional because many provider responses may not expose it.
- The rolling feature window is a descriptive default of the most recent five records, not a
  validated forecast horizon or freshness threshold.
- Trend estimates are descriptive OLS slopes, not causal drift attribution.
- The as-of join uses `retrieved_at` as conservative availability time and also rejects
  property timestamps after prediction time. Records with no property timestamp remain usable
  only if retrieved by prediction time; their feature age falls back to snapshot timestamp.
- Freshness states such as CURRENT_WITHIN_VALIDATED_WINDOW / STALE / UNKNOWN_FRESHNESS are
  intentionally not assigned because no empirically supported validity horizon exists.

## Validation

Run `uv run pytest -q`. Tests use deterministic engineering fixtures and do not establish
provider compatibility or hardware behavior. Phase 2's Qiskit integration tests remain
unverified until run in the team's pinned quantum environment.

## Exit gate

**Implementation candidate; gate open.** The unit tests establish explicit missingness,
timestamp preservation, raw/normalized persistence, backend/resource filtering, and rejection
of future information in as-of joins. The gate cannot close until a real supported backend
adapter is implemented and its source fields/timestamps are independently verified, plus
hardware/recorded snapshots demonstrate end-to-end traceability.

Configuration reference: `configs/calibration.yaml`. Its five-record descriptive window is a
provisional engineering default; no stale/current threshold is configured.

Configuration reference: `configs/calibration.yaml`. Its five-record descriptive window is a
provisional engineering default; no stale/current threshold is configured.
