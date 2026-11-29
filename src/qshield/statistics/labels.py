"""Reference-label construction and JSONL persistence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping, Sequence

from qshield.statistics.tvd import estimate_tvd_interval, label_episode


def make_reference_label(
    *, episode_id: str, ideal_probabilities: Sequence[float], counts: Sequence[int],
    epsilon: float, alpha: float = 0.05, source_ref: str,
) -> dict[str, object]:
    """Create a traceable label record from one stationary execution episode."""
    if not episode_id.strip() or not source_ref.strip():
        raise ValueError("episode_id and source_ref must be non-empty")
    interval = estimate_tvd_interval(ideal_probabilities, counts, alpha)
    return {
        "record_version": "1.0.0",
        "episode_id": episode_id,
        "source_ref": source_ref,
        "metric": "full_distribution_TVD",
        "epsilon": epsilon,
        "interval": interval.to_dict(),
        "label": label_episode(interval, epsilon).value,
        "assumptions": [
            "known fixed outcome alphabet",
            "independent categorical shots",
            "one stationary execution distribution",
        ],
        "method": "weissman_conservative_radius",
    }


def append_jsonl(path: str | Path, record: Mapping[str, object]) -> None:
    """Append one JSON object; parent directory is created if needed."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(dict(record), sort_keys=True, allow_nan=False) + "\n")
