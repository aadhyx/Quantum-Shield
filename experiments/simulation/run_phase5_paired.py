"""Generate one reproducible paired Phase 5 episode with Qiskit Aer."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from qshield.circuits.library import build_benchmark
from qshield.simulation.aer_runner import AerRunner
from qshield.simulation.noise import scenario_catalog
from qshield.simulation.paired import append_episode, run_paired_episode


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", default="S1_GRADUAL_GATE")
    parser.add_argument("--target", default="ghz")
    parser.add_argument("--probe", default="bell")
    parser.add_argument("--shots", type=int, default=16384)
    parser.add_argument("--seed", type=int, default=20261129)
    parser.add_argument("--step", type=int, default=10)
    parser.add_argument("--output", type=Path, default=Path("data/synthetic/phase5_episodes.jsonl"))
    args = parser.parse_args()
    scenarios = scenario_catalog()
    if args.scenario not in scenarios:
        parser.error(f"Unknown scenario. Choose from {sorted(scenarios)}")
    target = build_benchmark(args.target, n=3) if args.target in {"ghz", "parity_repetition", "linear_entangler", "ring_entangler", "small_qft", "small_grover"} else build_benchmark(args.target)
    probe = build_benchmark(args.probe)
    episode = run_paired_episode(runner=AerRunner(), target_circuit=target, probe_circuit=probe,
        profile=scenarios[args.scenario], episode_id=f"{args.scenario}-step{args.step}",
        workload_family=args.target, shots=args.shots, root_seed=args.seed, time_step=args.step)
    append_episode(args.output, episode)
    print(json.dumps({"episode_id": episode["episode_id"], "evidence_class": episode["evidence_class"],
                      "noise_mechanism": episode["noise_mechanism"], "profile_fingerprint": episode["noise_profile_fingerprint"],
                      "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
