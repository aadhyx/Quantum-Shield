"""Build a reproducible paired synthetic dataset and explicit domain holdouts.

Requires Qiskit Aer. All generated records are simulator evidence only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from qshield.circuits.library import build_benchmark
from qshield.simulation.aer_runner import AerRunner
from qshield.simulation.noise import NoiseMechanism, mechanism_catalog, scenario_catalog
from qshield.simulation.paired import append_episode, build_holdout_manifest, run_paired_episode


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots", type=int, default=4096)
    parser.add_argument("--seed", type=int, default=20261129)
    parser.add_argument("--output-dir", type=Path, default=Path("data/synthetic/phase5"))
    parser.add_argument("--smoke", action="store_true", help="Run a small smoke design, not the full benchmark matrix")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    runner = AerRunner()
    scenarios = scenario_catalog()
    scenarios.update(mechanism_catalog())
    families = ["bell", "ghz", "linear_entangler", "ring_entangler", "selected_clifford"]
    if args.smoke:
        families = ["bell", "ghz"]
        scenarios = {k: scenarios[k] for k in ("S0_STABLE", "S1_GRADUAL_GATE", "S4_READOUT", "N4_COHERENT_HELDOUT", "N6_CORRELATED_HELDOUT")}
    records = []
    for scenario_id, profile in scenarios.items():
        for family_index, family in enumerate(families):
            kwargs = {"n": 3} if family in {"ghz", "linear_entangler", "ring_entangler"} else {}
            target = build_benchmark(family, **kwargs)
            probe = build_benchmark("bell")
            episode_id = f"{scenario_id}__{family}__v1"
            episode = run_paired_episode(runner=runner, target_circuit=target, probe_circuit=probe,
                profile=profile, episode_id=episode_id, workload_family=family,
                shots=args.shots, root_seed=args.seed + family_index, time_step=10)
            episode["scenario_id"] = scenario_id
            records.append(episode)
            append_episode(args.output_dir / "episodes.jsonl", episode)
    manifest = build_holdout_manifest(records,
        heldout_mechanisms={NoiseMechanism.COHERENT.value, NoiseMechanism.CORRELATED.value},
        heldout_workload_families={"ring_entangler"},
        heldout_parameter_values={"p": {0.02, 0.04}},
        heldout_time_step_after=15)
    (args.output_dir / "holdout_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    summary = {"evidence_class": "synthetic_simulator", "episodes": len(records),
               "scenarios": list(scenarios), "workload_families": families,
               "holdout_counts": manifest["counts"], "shots_per_execution": args.shots,
               "root_seed": args.seed, "not_hardware_evidence": True}
    (args.output_dir / "design_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
