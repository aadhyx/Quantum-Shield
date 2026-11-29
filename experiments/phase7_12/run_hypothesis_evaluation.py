#!/usr/bin/env python3
"""Run H1 risk-model comparison and optional paired H3 probe comparison.

Risk model partitions are grouped and chronological. H3 rows must already be from a
locked final_test partition; the command never qualifies probes using those rows.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from qshield.contracts.models import DiagnosticOutcome, ReferenceLabel
from qshield.evaluation.hypotheses import (
    compare_h3_paired_probe_episodes,
    evaluate_h1_models,
    paired_group_bootstrap_delta,
    train_h1_model_set,
)
from qshield.features.schema import FeatureVector
from qshield.models.risk import RiskExample, chronological_four_way_split
from qshield.qualification.core import ProbeEpisode


def load_risk_examples(path: Path) -> tuple[RiskExample, ...]:
    rows = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
                # Exclude indeterminate/unevaluated labels at the boundary. The JSONL schema
                # may encode a definite label as the enum name or as a 0/1 integer.
                raw_label = item["label"]
                if raw_label in ("INDETERMINATE", "NOT_EVALUATED"):
                    continue
                if isinstance(raw_label, str):
                    if raw_label not in ("DEGRADED", "WITHIN_TOLERANCE"):
                        raise ValueError(f"unsupported reference label {raw_label!r}")
                    label = 1 if raw_label == "DEGRADED" else 0
                elif type(raw_label) is int and raw_label in (0, 1):
                    label = raw_label
                else:
                    raise ValueError("label must be DEGRADED/WITHIN_TOLERANCE or integer 0/1")
                rows.append(RiskExample(
                    episode_id=item["episode_id"], group_id=item["group_id"],
                    workload_family=item["workload_family"], backend_version=item.get("backend_version"),
                    timestamp=datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00")),
                    label=label,
                    feature_vector=FeatureVector.model_validate(item["feature_vector"]),
                    measurement_uncertainty=float(item.get("measurement_uncertainty", 0.0)),
                ))
            except Exception as exc:
                raise ValueError(f"invalid risk row {line_number}: {exc}") from exc
    return tuple(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--risk-jsonl", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--h3-jsonl", help="Optional paired Bell/structure final_test ProbeEpisode JSONL")
    parser.add_argument("--seed", type=int, default=20261129)
    parser.add_argument("--bootstrap-repetitions", type=int, default=1000)
    args = parser.parse_args()

    examples = load_risk_examples(Path(args.risk_jsonl))
    split = chronological_four_way_split(examples)
    models = train_h1_model_set(split.train, split.calibration, seed=args.seed)
    h1 = evaluate_h1_models(models, split.test)
    deltas = {
        "full_vs_age_auprc": paired_group_bootstrap_delta(
            models["full_workload_aware"], models["age_only"], split.test,
            metric="auprc", repetitions=args.bootstrap_repetitions, seed=args.seed,
        ),
        "full_vs_calibration_auprc": paired_group_bootstrap_delta(
            models["full_workload_aware"], models["calibration_only"], split.test,
            metric="auprc", repetitions=args.bootstrap_repetitions, seed=args.seed + 1,
        ),
    }
    result = {
        "phase": "10",
        "hypothesis": "H1",
        "partition_counts": {name: len(getattr(split, name)) for name in ("train", "calibration", "validation", "test")},
        "group_boundaries": split.group_boundaries,
        "h1_test_metrics": h1,
        "paired_group_bootstrap_deltas": deltas,
        "h1_models": {name: model.to_dict() for name, model in models.items()},
        "test_used_for_training_or_calibration": False,
    }
    if args.h3_jsonl:
        h3_rows = tuple(
            ProbeEpisode.model_validate_json(line)
            for line in Path(args.h3_jsonl).read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
        result["h3_paired_test_comparison"] = compare_h3_paired_probe_episodes(
            h3_rows, repetitions=args.bootstrap_repetitions, seed=args.seed
        )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "H1_models": list(models),
                      "H3_included": bool(args.h3_jsonl)}, indent=2))


if __name__ == "__main__":
    main()
