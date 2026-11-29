#!/usr/bin/env python3
"""Audit serialized feature vectors for lineage, time and label leakage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from qshield.features.schema import FeatureVector


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features-jsonl", required=True, help="One serialized FeatureVector per line")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    checked = 0
    findings: list[dict[str, str]] = []
    with Path(args.features_jsonl).open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                vector = FeatureVector.model_validate_json(line)
                for item in vector.features:
                    if "label" in item.name.lower() or "ground_truth" in item.name.lower():
                        findings.append({"line": str(line_number), "feature": item.name,
                                         "issue": "evaluation-label-like feature name"})
                    if item.information_available_at and item.information_available_at > vector.prediction_time:
                        findings.append({"line": str(line_number), "feature": item.name,
                                         "issue": "information available after prediction_time"})
                    if item.event_timestamp and item.event_timestamp > vector.prediction_time:
                        findings.append({"line": str(line_number), "feature": item.name,
                                         "issue": "future event timestamp"})
                checked += 1
            except Exception as exc:
                findings.append({"line": str(line_number), "feature": "<record>", "issue": str(exc)})

    result = {
        "schema_version": "1.0.0",
        "vectors_checked": checked,
        "findings": findings,
        "status": "PASS" if checked and not findings else "FAIL",
        "scope_note": "Serialized-vector audit only; backend/resource filtering is also covered by unit tests against Phase 3 joins.",
    }
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if result["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
