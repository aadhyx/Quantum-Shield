#!/usr/bin/env python3
"""Write a local reproducibility manifest without reading credentials or contacting providers."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from qshield.reproducibility import build_run_manifest, sha256_file


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--config", default="configs/model.yaml")
    parser.add_argument("--output", required=True)
    parser.add_argument("--seed", type=int, default=20261129)
    args = parser.parse_args()
    root = Path(args.root).resolve()
    config = root / args.config
    if not config.is_file():
        parser.error(f"configuration does not exist: {config}")
    manifest = build_run_manifest(seed=args.seed, config_path=config)
    include_roots = (
        "src/qshield/models", "src/qshield/qualification", "src/qshield/policy",
        "src/qshield/evaluation", "src/qshield/backend", "src/qshield/calibration",
        "src/qshield/contracts", "src/qshield/diagnostics", "src/qshield/reporting",
        "src/qshield/simulation", "experiments/phase7_12",
        "experiments/validation", "configs", "tests/unit", "dashboard", "artifacts/release",
        "docs/phase7_12", "artifacts/reports/validation", "examples",
    )
    tracked = []
    for relative_root in include_roots:
        directory = root / relative_root
        if directory.exists():
            for path in sorted(directory.rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts and path.suffix not in {".pyc"}:
                    tracked.append(path)
    blueprint = root / "research/blueprint/QSHIELD_2_1_Comprehensive_Research_and_Development_Blueprint.md"
    if blueprint.exists():
        tracked.append(blueprint)
    for relative_path in (
        "reports/PHASE7_12_GATE.md",
        "reports/PHASE7_12_SYNTHETIC_FEASIBILITY_SUPPLEMENT.md",
        "reports/PHASE11_IBM_ADAPTER_GATE.md",
        "reports/PHASE11_DEPENDENCY_INSTALL_ATTEMPT.txt",
        "reports/PHASE12_DASHBOARD_GATE.md",
        "reports/PHASE12_COMPLETION_VALIDATION.txt",
        "research/paper/QSHIELD_2_1_WORKING_MANUSCRIPT.md",
        "docs/PHASE7_12_REMAINING_PHASES.md",
        "README.md", "pyproject.toml", "requirements-direct-pins.txt",
        "RELEASE_STATUS.md",
    ):
        path = root / relative_path
        if path.exists():
            tracked.append(path)
    payload = {
        "manifest_version": "1.0.0",
        "run_manifest": {
            "created_at_utc": manifest.created_at_utc,
            "seed": manifest.seed,
            "python_version": manifest.python_version,
            "platform": manifest.platform,
            "primary_config_sha256": manifest.config_sha256,
            "package_versions": dict(manifest.package_versions),
        },
        "file_sha256": {
            str(path.relative_to(root)): sha256_file(path)
            for path in sorted(set(tracked))
        },
        "evidence_boundary": {
            "real_backend_jobs_included": False,
            "hardware_verified": False,
            "simulator_integration_executed_in_build_environment": False,
            "fixture_metrics_are_research_results": False,
        },
    }
    output = Path(args.output)
    if not output.is_absolute():
        output = root / output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
