"""Run the Phase 4B temporal-pooling regression/example from the blueprint."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from qshield.statistics.stationarity import (
    MeasurementBlock,
    persist_measurement_blocks,
    run_temporal_pooling_counterexample,
)

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports"
TEMPORAL_DATA = ROOT / "data" / "processed" / "temporal"


def main() -> None:
    report = run_temporal_pooling_counterexample()
    result = report["result"]
    blocks = [
        MeasurementBlock.from_mapping(row)
        for row in result["block_results"]
    ]
    store_path = TEMPORAL_DATA / "phase4b_blueprint_counterexample.jsonl"
    record_ids = persist_measurement_blocks(
        store_path,
        blocks,
        episode_id="phase4b-blueprint-page14",
        backend_id="not_applicable_synthetic_fixture",
        workload_id="temporal-pooling-counterexample",
        source_type="synthetic_fixture",
    )
    report["measurement_store"] = {
        "path": str(store_path.relative_to(ROOT)),
        "record_ids": record_ids,
        "source_type": "synthetic_fixture",
    }

    REPORTS.mkdir(parents=True, exist_ok=True)
    json_path = REPORTS / "phase4b_temporal_pooling_report.json"
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    csv_path = REPORTS / "phase4b_per_window_metrics.csv"
    columns = ["block_id", "start_time", "end_time", "shots", "empirical_tvd", "label"]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in result["block_results"]:
            writer.writerow({key: row[key] for key in columns})

    print(f"Stationarity status: {result['status']}")
    print(f"Aggregate shots: {result['aggregate_shots']}")
    print(f"Aggregate empirical TVD: {result['aggregate_empirical_tvd']:.5f}")
    for row in result["block_results"]:
        print(f"{row['block_id']}: TVD={row['empirical_tvd']:.5f}, shots={row['shots']}")
    for row in result["comparisons"]:
        print(
            f"{row['left_block_id']} -> {row['right_block_id']}: "
            f"p_raw={row['p_value_raw']}, log_p_raw={row['log_p_value_raw']}, "
            f"p_holm={row['p_value_holm']}, status={row['status']}"
        )
    print(f"Wrote {json_path.relative_to(ROOT)}")
    print(f"Wrote {csv_path.relative_to(ROOT)}")
    print(f"Stored per-window counts in {store_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
