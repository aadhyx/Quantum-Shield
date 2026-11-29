"""Deterministic domain holdout manifest helpers."""
from __future__ import annotations
from typing import Iterable


def domain_holdout_manifest(records: Iterable[dict], *, holdout_field: str,
                            heldout_values: set[str], later_than: str | None = None) -> dict:
    rows=tuple(records)
    if not holdout_field or not heldout_values:
        raise ValueError("holdout_field and heldout_values must be provided")
    if len({str(r.get("episode_id")) for r in rows}) != len(rows):
        raise ValueError("episode IDs must be unique")
    train=[]; test=[]
    for row in rows:
        reasons=[]
        if str(row.get(holdout_field)) in heldout_values: reasons.append(holdout_field)
        if later_than is not None and str(row.get("timestamp", "")) > later_than: reasons.append("later_time_window")
        manifest={"episode_id":str(row["episode_id"]),"split":"test" if reasons else "train","reasons":reasons}
        (test if reasons else train).append(manifest)
    if not train or not test:
        raise ValueError("holdout definition must leave non-empty train and test partitions")
    return {"manifest_version":"1.0.0","split_unit":"episode",
            "holdout_field":holdout_field,"heldout_values":sorted(heldout_values),
            "later_than":later_than,"train":train,"test":test,
            "warning":"Domain holdout is deterministic and does not guarantee population representativeness."}
