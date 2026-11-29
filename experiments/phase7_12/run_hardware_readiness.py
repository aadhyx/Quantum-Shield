#!/usr/bin/env python3
"""Generate a Phase 11 hardware readiness checklist; does not connect or submit jobs."""
from __future__ import annotations
import argparse, json
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", required=True)
    parser.add_argument("--authorization-reference", required=True)
    parser.add_argument("--max-jobs", type=int, required=True)
    parser.add_argument("--max-shots", type=int, required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    if args.max_jobs < 1 or args.max_shots < 1:
        parser.error("--max-jobs and --max-shots must be positive")
    manifest = {
        "phase": "11",
        "status": "READINESS_MANIFEST_ONLY_NOT_AUTHORIZATION",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "backend_name": args.backend,
        "authorization_reference": args.authorization_reference,
        "proposed_budget": {"maximum_jobs": args.max_jobs, "maximum_total_shots": args.max_shots},
        "required_before_execution": [
            "A named reviewer explicitly approves the exact backend, job budget and shot budget.",
            "Provider account authentication is configured outside the repository.",
            "Backend target/version and calibration timestamps are archived.",
            "Benchmark circuits and physical mappings are reviewed before submission.",
            "Sentinel audit sampling and independent reference-label protocol are predeclared.",
            "Job ID, submission, execution-start and completion timestamps are preserved.",
            "Hardware results are stored separately from synthetic/simulator results.",
        ],
        "execution_performed": False,
        "warning": "This manifest does not authenticate, contact a provider, authorize QPU spend, or submit a job.",
    }
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
