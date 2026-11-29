#!/usr/bin/env python3
"""Generate one Phase 6 feature vector from existing Phase 2/3 records."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
from types import SimpleNamespace

import yaml

from qshield.contracts.models import EvidenceOrigin, EvidenceProvenance, WorkloadRecord
from qshield.features.pipeline import build_feature_vector
from qshield.features.workload import workload_record_from_snapshot
from qshield.storage.calibration import load_calibration_jsonl


def _timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise argparse.ArgumentTypeError("timestamp must include a timezone")
    return parsed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workload-json", required=True, help="WorkloadRecord or Phase 2 snapshot JSON")
    parser.add_argument("--workload-format", choices=("record", "phase2-snapshot"), default="record")
    parser.add_argument("--workload-created-at", type=_timestamp,
                        help="Required for phase2-snapshot input: workload event timestamp")
    parser.add_argument("--workload-available-at", type=_timestamp,
                        help="Required for phase2-snapshot input: when snapshot became available")
    parser.add_argument("--workload-source-system", default="phase2-snapshot-json")
    parser.add_argument("--workload-origin", choices=[x.value for x in EvidenceOrigin],
                        default=EvidenceOrigin.ENGINEERING_FIXTURE.value)
    parser.add_argument("--target-fingerprint", help="Optional verified target fingerprint")
    parser.add_argument("--calibration-jsonl", help="Phase 3 normalized CalibrationSnapshot JSONL")
    parser.add_argument("--prediction-time", required=True, type=_timestamp, help="ISO-8601 with timezone")
    parser.add_argument("--config", default="configs/phase6_features.yaml")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    raw = json.loads(Path(args.workload_json).read_text(encoding="utf-8"))
    if args.workload_format == "record":
        workload = WorkloadRecord.model_validate(raw)
    else:
        if args.workload_created_at is None or args.workload_available_at is None:
            parser.error("--workload-created-at and --workload-available-at are required for phase2-snapshot")
        provenance = EvidenceProvenance(
            origin=EvidenceOrigin(args.workload_origin),
            source_system=args.workload_source_system,
            source_record_id=str(raw.get("workload_id", "phase2-snapshot")),
            collected_at=args.workload_available_at,
        )
        workload = workload_record_from_snapshot(
            SimpleNamespace(**raw), created_at=args.workload_created_at,
            provenance=provenance, target_fingerprint=args.target_fingerprint,
        )

    calibration = load_calibration_jsonl(args.calibration_jsonl) if args.calibration_jsonl else ()
    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    vector = build_feature_vector(
        workload,
        prediction_time=args.prediction_time,
        calibration_records=calibration,
        rolling_window=int(config.get("calibration", {}).get("rolling_window", 5)),
    )
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(vector.to_json() + "\n", encoding="utf-8")
    print(json.dumps({"output": str(destination), "feature_count": len(vector.features),
                      "fingerprint": vector.fingerprint, "schema_version": vector.schema_version}, indent=2))


if __name__ == "__main__":
    main()
