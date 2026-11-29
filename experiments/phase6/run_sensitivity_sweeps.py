#!/usr/bin/env python3
"""Run a Phase 6 paired noise-parameter sensitivity sweep with Qiskit Aer."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from qshield.simulation.aer_runner import AerRunner, UnsupportedAerMechanism
from qshield.simulation.noise import NoiseMechanism, make_profile
from qshield.simulation.sensitivity import run_sensitivity_sweep, unsupported_sensitivity_result


def _load_qpy(path: str):
    try:
        from qiskit import qpy
    except ImportError as exc:
        raise SystemExit("Qiskit is unavailable. Install `uv sync --extra quantum --extra dev`.") from exc
    with Path(path).open("rb") as stream:
        circuits = qpy.load(stream)
    if len(circuits) != 1:
        raise ValueError(f"expected exactly one circuit in {path}, found {len(circuits)}")
    return circuits[0]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/phase6_features.yaml")
    parser.add_argument("--profile", required=True, help="Name under sensitivity.profiles")
    parser.add_argument("--target-qpy", required=True)
    parser.add_argument("--probe-qpy", help="Optional probe circuit; target is reused if omitted")
    parser.add_argument("--workload-id", required=True)
    parser.add_argument("--shots", type=int)
    parser.add_argument("--replicates", type=int)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--time-step", type=int)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    sensitivity = config["sensitivity"]
    entry = sensitivity["profiles"][args.profile]
    profile = make_profile(
        NoiseMechanism(entry["mechanism"]),
        profile_id=f"phase6-{args.profile}",
        physical_edge=entry.get("physical_edge"),
        temporal=entry.get("temporal", {}),
        **entry.get("parameters", {}),
    )
    target = _load_qpy(args.target_qpy)
    probe = _load_qpy(args.probe_qpy) if args.probe_qpy else target
    parameter = str(entry["parameter"])
    run_config = {
        "shots": args.shots or int(sensitivity["shots_per_execution"]),
        "replicates": args.replicates or int(sensitivity["replicates"]),
        "root_seed": args.seed if args.seed is not None else int(sensitivity["root_seed"]),
        "time_step": args.time_step if args.time_step is not None else int(sensitivity["time_step"]),
    }
    try:
        result = run_sensitivity_sweep(
            runner=AerRunner(), workload_id=args.workload_id,
            target_circuit=target, probe_circuit=probe, profile=profile,
            parameter=parameter, deltas=entry["deltas"], **run_config,
        )
    except UnsupportedAerMechanism as exc:
        result = unsupported_sensitivity_result(
            workload_id=args.workload_id, profile=profile, parameter=parameter,
            reason=str(exc), config={"profile": entry, **run_config},
        )

    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(destination), "status": result["status"],
                      "sweep_id": result["sweep_id"], "config_fingerprint": result["config_fingerprint"]}, indent=2))


if __name__ == "__main__":
    main()
