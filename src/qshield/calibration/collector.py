"""Calibration ingestion with explicit raw-payload and normalized-record provenance.

Provider-specific SDK calls belong in adapters implementing ``fetch_calibration``. This
module deliberately does not guess provider object layouts or fill absent properties.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from qshield.contracts.models import (
    CalibrationSnapshot,
    EvidenceOrigin,
    EvidenceProvenance,
    MissingStatus,
    ProvenanceEntry,
)


class CalibrationAdapter(Protocol):
    """Small provider boundary; adapters return a JSON-compatible raw response."""

    def fetch_calibration(self) -> dict[str, Any]: ...


def _aware(value: str | datetime | None, *, fallback: datetime | None = None) -> datetime | None:
    if value is None:
        return fallback
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else value
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("calibration timestamps must include a timezone")
    return parsed.astimezone(timezone.utc)


def _canonical_json(payload: Any) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")


def normalize_calibration_payload(
    payload: dict[str, Any], *, retrieved_at: datetime | None = None,
    raw_payload_ref: str | None = None, origin: EvidenceOrigin = EvidenceOrigin.RECORDED_EXTERNAL,
) -> tuple[CalibrationSnapshot, ...]:
    """Normalize the documented Q-SHIELD interchange shape, not arbitrary SDK objects.

    Expected keys: backend_name, optional backend_version/backend_updated_at/snapshot_id,
    and properties: [{property_name, resource_id, value, unit, property_timestamp,
    missing_status}]. A missing value must carry an explicit missing_status.
    """
    now = _aware(retrieved_at, fallback=datetime.now(timezone.utc))
    assert now is not None
    required = {"backend_name", "properties"}
    if not required.issubset(payload):
        raise ValueError(f"calibration payload missing keys: {sorted(required - set(payload))}")
    if not isinstance(payload["properties"], list):
        raise ValueError("properties must be a list")
    backend = str(payload["backend_name"])
    snapshot_time = _aware(payload.get("snapshot_timestamp"), fallback=now)
    backend_updated = _aware(payload.get("backend_updated_at"))
    digest = hashlib.sha256(_canonical_json(payload)).hexdigest()
    snapshot_id = str(payload.get("snapshot_id") or digest[:16])
    provenance = EvidenceProvenance(
        origin=origin,
        source_system=str(payload.get("source_system") or "recorded-calibration-payload"),
        source_record_id=str(payload.get("source_record_id") or snapshot_id),
        raw_payload_ref=raw_payload_ref,
        collected_at=now,
        package_versions=(ProvenanceEntry(key="normalizer", value="qshield-calibration-v1"),),
    )
    records: list[CalibrationSnapshot] = []
    for index, item in enumerate(payload["properties"]):
        if not isinstance(item, dict):
            raise ValueError(f"properties[{index}] must be a mapping")
        status = MissingStatus(item.get("missing_status", "OBSERVED" if item.get("value") is not None else "NOT_EXPOSED"))
        value = item.get("value")
        if value is not None:
            value = float(value)
        records.append(CalibrationSnapshot(
            snapshot_id=snapshot_id,
            backend_name=backend,
            backend_version=payload.get("backend_version"),
            backend_updated_at=backend_updated,
            property_name=str(item["property_name"]),
            resource_id=str(item.get("resource_id", "backend")),
            value=value,
            unit=item.get("unit"),
            property_timestamp=_aware(item.get("property_timestamp")),
            snapshot_timestamp=snapshot_time,
            retrieved_at=now,
            missing_status=status,
            provenance=provenance,
        ))
    return tuple(records)


def collect_snapshot(
    adapter: CalibrationAdapter, *, raw_dir: str | Path, normalized_dir: str | Path,
    retrieved_at: datetime | None = None,
    origin: EvidenceOrigin = EvidenceOrigin.RECORDED_EXTERNAL,
) -> tuple[CalibrationSnapshot, ...]:
    """Fetch once, persist exact raw JSON, then persist normalized property records."""
    payload = adapter.fetch_calibration()
    if not isinstance(payload, dict):
        raise TypeError("adapter.fetch_calibration() must return a mapping")
    raw_bytes = _canonical_json(payload)
    digest = hashlib.sha256(raw_bytes).hexdigest()
    raw_path = Path(raw_dir) / f"{digest}.json"
    normalized_path = Path(normalized_dir) / f"{digest}.jsonl"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    normalized_path.parent.mkdir(parents=True, exist_ok=True)
    if not raw_path.exists():
        raw_path.write_bytes(raw_bytes + b"\n")
    records = normalize_calibration_payload(
        payload, retrieved_at=retrieved_at, raw_payload_ref=str(raw_path),
        origin=origin,
    )
    with normalized_path.open("w", encoding="utf-8") as stream:
        for record in records:
            stream.write(record.model_dump_json() + "\n")
    return records
