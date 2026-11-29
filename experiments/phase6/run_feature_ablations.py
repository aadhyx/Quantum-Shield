#!/usr/bin/env python3
"""Run fixed Phase 6 feature-family ablations on a labeled JSONL dataset."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from qshield.features.ablation import load_evaluation_jsonl, run_feature_ablations


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True,
                        help="JSONL: episode_id, group_id, timestamp, label, feature_vector")
    parser.add_argument("--output", required=True)
    parser.add_argument("--iterations", type=int, default=500)
    args = parser.parse_args()

    rows = load_evaluation_jsonl(args.dataset)
    result = run_feature_ablations(rows, iterations=args.iterations)
    result["input_dataset"] = str(args.dataset)
    result["input_episode_count"] = len(rows)
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(destination), "episodes": len(rows),
                      "split_counts": result["split_counts"], "ablations": list(result["ablations"])}, indent=2))


if __name__ == "__main__":
    main()
