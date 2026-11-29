"""Reproduce the Phase 4 Monte Carlo and shot-feasibility reports.

Run from the repository root after installing the core package:
    python experiments/evaluation/run_phase4_study.py
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

# Support direct execution from a source checkout without requiring editable install.
REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "src"))

from qshield.statistics.study import run_coverage_study, shot_feasibility_table


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repetitions", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20261129)
    parser.add_argument("--output", type=Path, default=Path("reports"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    rows = run_coverage_study(repetitions=args.repetitions, seed=args.seed)
    write_csv(args.output / "phase4_coverage_false_alarm.csv", rows)
    feasibility = shot_feasibility_table((2, 4, 8, 16, 32, 64, 256, 1024))
    write_csv(args.output / "phase4_shot_feasibility.csv", feasibility)

    null_rows = [row for row in rows if row["scenario"] == "null"]
    degraded_rows = [row for row in rows if row["scenario"] == "degraded"]
    summary = {
        "configurations": len(rows),
        "repetitions_per_configuration": args.repetitions,
        "minimum_coverage": min(float(row["coverage"]) for row in rows),
        "maximum_coverage": max(float(row["coverage"]) for row in rows),
        "maximum_null_false_alarm_rate": max(float(row["false_alarm_rate"]) for row in null_rows),
        "maximum_null_false_alarm_wilson95_upper": max(
            float(row["degraded_rate_wilson95_high"]) for row in null_rows
        ),
        "minimum_degraded_detection_rate": min(
            float(row["degraded_detection_rate"]) for row in degraded_rows
        ),
        "maximum_indeterminate_rate": max(float(row["indeterminate_rate"]) for row in rows),
        "minimum_indeterminate_rate": min(float(row["indeterminate_rate"]) for row in rows),
        "seed": args.seed,
        "alpha": 0.05,
        "epsilon": 0.05,
        "degraded_true_tvd": 0.15,
    }
    (args.output / "phase4_study_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
