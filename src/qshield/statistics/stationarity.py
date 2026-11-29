"""Execution-block stationarity checks and temporal TVD reporting.

The implementation follows the Q-SHIELD 2.1 Phase 4B contract:
- preserve timestamped shot blocks;
- report pooled aggregate TVD and per-block TVD separately;
- compare adjacent blocks using a predeclared Pearson chi-square homogeneity test;
- control the family-wise error rate across adjacent-window comparisons with Holm;
- abstain when test assumptions or expected-count requirements are not met.

The test is a diagnostic, not proof of stationarity. Failure to reject a change
must never be interpreted as evidence that the execution was stationary.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from qshield.statistics.labels import append_jsonl
from qshield.statistics.tvd import (
    DiscrepancyInterval,
    empirical_tvd,
    estimate_tvd_interval,
    label_episode,
)


@dataclass(frozen=True, slots=True)
class MeasurementBlock:
    """One immutable time window of categorical measurement counts."""

    block_id: str
    start_time: str
    end_time: str
    counts: tuple[int, ...]

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "MeasurementBlock":
        try:
            counts_raw = value["counts"]
            if not isinstance(counts_raw, (list, tuple)):
                raise TypeError("counts must be a list or tuple")
            return cls(
                block_id=str(value["block_id"]),
                start_time=str(value["start_time"]),
                end_time=str(value["end_time"]),
                counts=tuple(_validate_counts(counts_raw)),
            )
        except KeyError as exc:
            raise ValueError(f"measurement block is missing required field {exc.args[0]!r}") from exc

    def to_dict(self) -> dict[str, object]:
        return {
            "block_id": self.block_id,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "counts": list(self.counts),
        }


@dataclass(frozen=True, slots=True)
class StationarityPlan:
    """Predeclared statistical plan for Phase 4B."""

    ideal_probabilities: tuple[float, ...]
    epsilon: float = 0.05
    alpha: float = 0.05
    min_expected_count: float = 5.0
    comparison_method: str = "pearson_chi_square_adjacent"
    correction_method: str = "holm_bonferroni"
    block_interval_method: str = "weissman_bonferroni"
    plan_id: str = "phase4b-v1"

    def __post_init__(self) -> None:
        ideal = np.asarray(self.ideal_probabilities, dtype=np.float64)
        if ideal.ndim != 1 or ideal.size < 2:
            raise ValueError("ideal_probabilities must contain at least two categories")
        if not np.all(np.isfinite(ideal)) or np.any(ideal < 0):
            raise ValueError("ideal_probabilities must be finite and non-negative")
        if not math.isclose(float(ideal.sum()), 1.0, rel_tol=0.0, abs_tol=1e-10):
            raise ValueError("ideal_probabilities must sum to one")
        if not 0.0 <= self.epsilon <= 1.0:
            raise ValueError("epsilon must be in [0, 1]")
        if not 0.0 < self.alpha < 1.0:
            raise ValueError("alpha must be strictly between zero and one")
        if not math.isfinite(self.min_expected_count) or self.min_expected_count <= 0:
            raise ValueError("min_expected_count must be finite and positive")
        if self.comparison_method != "pearson_chi_square_adjacent":
            raise ValueError("unsupported comparison_method")
        if self.correction_method != "holm_bonferroni":
            raise ValueError("unsupported correction_method")
        if self.block_interval_method != "weissman_bonferroni":
            raise ValueError("unsupported block_interval_method")
        if not self.plan_id.strip():
            raise ValueError("plan_id must be non-empty")
        object.__setattr__(self, "ideal_probabilities", tuple(float(value) for value in ideal))

    def to_dict(self) -> dict[str, object]:
        result = asdict(self)
        result["ideal_probabilities"] = list(self.ideal_probabilities)
        return result


@dataclass(frozen=True, slots=True)
class StationarityResult:
    """Auditable report separating aggregate quality from temporal stability."""

    status: str
    plan_id: str
    alpha: float
    epsilon: float
    number_of_blocks: int
    number_of_planned_comparisons: int
    number_of_evaluable_comparisons: int
    aggregate_shots: int
    aggregate_counts: tuple[int, ...]
    aggregate_empirical_tvd: float
    block_results: tuple[dict[str, object], ...]
    comparisons: tuple[dict[str, object], ...]
    pooled_confidence_interval: None
    pooled_inference_status: str
    assumptions: tuple[str, ...]
    caveats: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        result = asdict(self)
        result["aggregate_counts"] = list(self.aggregate_counts)
        result["block_results"] = [dict(row) for row in self.block_results]
        result["comparisons"] = [dict(row) for row in self.comparisons]
        result["assumptions"] = list(self.assumptions)
        result["caveats"] = list(self.caveats)
        return result


def _validate_counts(values: Sequence[Any]) -> list[int]:
    if len(values) < 2:
        raise ValueError("counts must contain at least two outcome categories")
    parsed: list[int] = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
            raise ValueError("counts must be integers")
        if value < 0:
            raise ValueError("counts must be non-negative")
        parsed.append(int(value))
    if sum(parsed) <= 0:
        raise ValueError("each measurement block must contain at least one shot")
    return parsed


def _parse_timestamp(value: str, *, field: str, block_id: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} for {block_id!r} must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} for {block_id!r} must include a UTC offset")
    return parsed


def _normalize_blocks(
    block_counts: Sequence[MeasurementBlock | Mapping[str, Any]], category_count: int
) -> list[MeasurementBlock]:
    if isinstance(block_counts, (str, bytes)) or not isinstance(block_counts, Sequence):
        raise ValueError("block_counts must be a sequence of measurement blocks")
    blocks = [
        block if isinstance(block, MeasurementBlock) else MeasurementBlock.from_mapping(block)
        for block in block_counts
    ]
    if not blocks:
        raise ValueError("at least one measurement block is required")
    seen: set[str] = set()
    previous_end: datetime | None = None
    for block in blocks:
        if not block.block_id.strip() or block.block_id in seen:
            raise ValueError("block_id values must be non-empty and unique")
        seen.add(block.block_id)
        if len(block.counts) != category_count:
            raise ValueError("every block must use the plan's fixed outcome alphabet")
        _validate_counts(block.counts)
        start = _parse_timestamp(block.start_time, field="start_time", block_id=block.block_id)
        end = _parse_timestamp(block.end_time, field="end_time", block_id=block.block_id)
        if start >= end:
            raise ValueError(f"block {block.block_id!r} must have start_time < end_time")
        if previous_end is not None and start < previous_end:
            raise ValueError("blocks must be ordered chronologically and must not overlap")
        previous_end = end
    return blocks


def _holm_adjust_log(p_log_values: Sequence[float | None]) -> list[float | None]:
    """Holm step-down adjustment in log space to avoid tiny-p underflow."""
    m = len(p_log_values)
    adjusted: list[float | None] = [None] * m
    sortable = [
        (0.0 if value is None else float(value), index)
        for index, value in enumerate(p_log_values)
    ]
    sortable.sort(key=lambda item: (item[0], item[1]))
    running_max = -math.inf
    for rank, (log_p_value, index) in enumerate(sortable):
        candidate = min(0.0, log_p_value + math.log(m - rank))
        running_max = max(running_max, candidate)
        if p_log_values[index] is not None:
            adjusted[index] = running_max
    return adjusted


def _probability_from_log(log_probability: float | None) -> float | None:
    if log_probability is None:
        return None
    smallest_subnormal = float.fromhex("0x0.0000000000001p-1022")
    if log_probability < math.log(smallest_subnormal):
        return 0.0
    return math.exp(log_probability)


def _adjacent_comparisons(
    blocks: Sequence[MeasurementBlock], plan: StationarityPlan
) -> list[dict[str, object]]:
    if len(blocks) < 2:
        return []
    try:
        from scipy.special import log_ndtr
        from scipy.stats import chi2, chi2_contingency
    except ImportError as exc:  # pragma: no cover - exercised on core-only installs
        raise RuntimeError(
            "Phase 4B Pearson tests require the optional science extra: "
            "install with `uv sync --extra science --extra dev`"
        ) from exc

    raw: list[dict[str, object]] = []
    log_p_values: list[float | None] = []
    for left, right in zip(blocks[:-1], blocks[1:], strict=True):
        table = np.asarray([left.counts, right.counts], dtype=np.float64)
        active_columns = table.sum(axis=0) > 0
        reduced = table[:, active_columns]
        record: dict[str, object] = {
            "left_block_id": left.block_id,
            "right_block_id": right.block_id,
            "method": plan.comparison_method,
            "status": "EVALUATED",
            "degrees_of_freedom": None,
            "statistic": None,
            "p_value_raw": None,
            "log_p_value_raw": None,
            "p_value_holm": None,
            "log_p_value_holm": None,
            "minimum_expected_count": None,
            "significant_after_correction": False,
        }
        if reduced.shape[1] < 2:
            record.update(
                status="NOT_EVALUABLE_DEGENERATE_OBSERVED_SUPPORT",
                note="Fewer than two categories were observed across the compared blocks.",
            )
            raw.append(record)
            log_p_values.append(None)
            continue
        try:
            statistic, _p_value, dof, expected = chi2_contingency(
                reduced, correction=False
            )
        except ValueError as exc:
            record.update(status="NOT_EVALUABLE_TEST_ERROR", note=str(exc))
            raw.append(record)
            log_p_values.append(None)
            continue
        minimum_expected = float(np.min(expected))
        record.update(
            degrees_of_freedom=int(dof),
            statistic=float(statistic),
            minimum_expected_count=minimum_expected,
        )
        if minimum_expected < plan.min_expected_count:
            record.update(
                status="NOT_EVALUABLE_LOW_EXPECTED_COUNTS",
                note=(
                    f"Minimum expected cell count {minimum_expected:.6g} is below "
                    f"the predeclared requirement {plan.min_expected_count:.6g}."
                ),
            )
            raw.append(record)
            log_p_values.append(None)
            continue
        if int(dof) == 1:
            # For chi-square(1), survival(x) = 2 * Phi(-sqrt(x)); log_ndtr
            # preserves the extreme tail where ordinary p-values underflow.
            log_p_value = math.log(2.0) + float(log_ndtr(-math.sqrt(float(statistic))))
        else:
            log_p_value = float(chi2.logsf(float(statistic), int(dof)))
        record["p_value_raw"] = _probability_from_log(log_p_value)
        record["log_p_value_raw"] = log_p_value
        raw.append(record)
        log_p_values.append(log_p_value)

    adjusted_log = _holm_adjust_log(log_p_values)
    for record, log_p_adjusted in zip(raw, adjusted_log, strict=True):
        if log_p_adjusted is not None:
            p_adjusted = _probability_from_log(log_p_adjusted)
            record["p_value_holm"] = p_adjusted
            record["log_p_value_holm"] = log_p_adjusted
            record["significant_after_correction"] = bool(p_adjusted < plan.alpha)
            if p_adjusted < plan.alpha:
                record["status"] = "CHANGE_DETECTED"
    return raw


def check_stationarity(
    block_counts: Sequence[MeasurementBlock | Mapping[str, Any]],
    plan: StationarityPlan | Mapping[str, Any],
) -> StationarityResult:
    """Evaluate timestamped blocks and report aggregate quality separately.

    ``block_counts`` must retain original temporal ordering. The pooled TVD is
    descriptive only; Phase 4B intentionally suppresses a pooled Weissman interval
    because a non-significant drift test does not prove a stationary i.i.d. process.
    """
    if isinstance(plan, Mapping):
        plan = StationarityPlan(
            ideal_probabilities=tuple(plan["ideal_probabilities"]),
            epsilon=float(plan.get("epsilon", 0.05)),
            alpha=float(plan.get("alpha", 0.05)),
            min_expected_count=float(plan.get("min_expected_count", 5.0)),
            comparison_method=str(plan.get("comparison_method", "pearson_chi_square_adjacent")),
            correction_method=str(plan.get("correction_method", "holm_bonferroni")),
            block_interval_method=str(plan.get("block_interval_method", "weissman_bonferroni")),
            plan_id=str(plan.get("plan_id", "phase4b-v1")),
        )
    if not isinstance(plan, StationarityPlan):
        raise TypeError("plan must be a StationarityPlan or compatible mapping")

    blocks = _normalize_blocks(block_counts, len(plan.ideal_probabilities))
    aggregate = np.sum(np.asarray([block.counts for block in blocks], dtype=np.int64), axis=0)
    total_shots = int(aggregate.sum())
    aggregate_tvd = empirical_tvd(plan.ideal_probabilities, aggregate)

    # Bonferroni gives simultaneous coverage across the predeclared block windows.
    per_block_alpha = plan.alpha / len(blocks)
    block_results: list[dict[str, object]] = []
    for block in blocks:
        interval: DiscrepancyInterval = estimate_tvd_interval(
            plan.ideal_probabilities, block.counts, alpha=per_block_alpha
        )
        block_results.append(
            {
                **block.to_dict(),
                "shots": interval.shots,
                "empirical_tvd": interval.estimate,
                "simultaneous_interval": interval.to_dict(),
                "label": label_episode(interval, plan.epsilon).value,
                "interval_alpha_bonferroni": per_block_alpha,
            }
        )

    comparisons = _adjacent_comparisons(blocks, plan)
    planned_comparisons = max(0, len(blocks) - 1)
    evaluable = sum(row["p_value_raw"] is not None for row in comparisons)
    change_detected = any(bool(row["significant_after_correction"]) for row in comparisons)
    unevaluable = any(row["p_value_raw"] is None for row in comparisons)
    if len(blocks) < 2:
        status = "INSUFFICIENT_BLOCKS"
    elif change_detected:
        status = "NONSTATIONARY_DETECTED"
    elif unevaluable:
        status = "INDETERMINATE"
    else:
        status = "NO_CHANGE_DETECTED_NOT_PROOF_OF_STATIONARITY"

    return StationarityResult(
        status=status,
        plan_id=plan.plan_id,
        alpha=plan.alpha,
        epsilon=plan.epsilon,
        number_of_blocks=len(blocks),
        number_of_planned_comparisons=planned_comparisons,
        number_of_evaluable_comparisons=evaluable,
        aggregate_shots=total_shots,
        aggregate_counts=tuple(int(value) for value in aggregate),
        aggregate_empirical_tvd=aggregate_tvd,
        block_results=tuple(block_results),
        comparisons=tuple(comparisons),
        pooled_confidence_interval=None,
        pooled_inference_status=(
            "SUPPRESSED_BY_DESIGN; pooled TVD is descriptive only. A non-significant "
            "change test does not establish stationary-i.i.d. sampling."
        ),
        assumptions=(
            "Fixed, known outcome alphabet shared by all blocks.",
            "Counts are in chronological, non-overlapping, predeclared time blocks.",
            "Pearson homogeneity test assumes independent multinomial samples across compared blocks.",
            "Within-block Weissman intervals assume independent categorical shots within each block.",
            "Adjacent-block comparisons are corrected jointly using Holm-Bonferroni.",
        ),
        caveats=(
            "Failure to reject a change is not proof of stationarity.",
            "The block test does not detect arbitrary within-block drift; block duration must be predeclared and justified.",
            "Low expected counts make a comparison indeterminate rather than permitting an unreliable asymptotic test.",
            "Pooled TVD can conceal opposing non-ideal windows and is not a temporal-stability metric.",
            "Temporal dependence or overdispersion within blocks can invalidate the stated multinomial/Weissman assumptions.",
        ),
    )


def persist_measurement_blocks(
    path: str | Path,
    block_counts: Sequence[MeasurementBlock | Mapping[str, Any]],
    *,
    episode_id: str,
    backend_id: str,
    workload_id: str,
    source_type: str = "synthetic_fixture",
) -> list[str]:
    """Append original block counts with a canonical content-addressed record ID."""
    if not episode_id.strip() or not backend_id.strip() or not workload_id.strip():
        raise ValueError("episode_id, backend_id and workload_id must be non-empty")
    if source_type not in {"synthetic_fixture", "simulator", "hardware"}:
        raise ValueError("source_type must be synthetic_fixture, simulator, or hardware")
    items = list(block_counts)
    if not items:
        raise ValueError("at least one measurement block is required")
    first = items[0] if isinstance(items[0], MeasurementBlock) else MeasurementBlock.from_mapping(items[0])
    blocks = _normalize_blocks(items, len(first.counts))
    destination = Path(path)
    existing_ids: set[str] = set()
    if destination.exists():
        for line_number, line in enumerate(destination.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                stored = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid existing JSONL record at line {line_number}") from exc
            if isinstance(stored, dict) and isinstance(stored.get("record_id"), str):
                existing_ids.add(stored["record_id"])

    records: list[str] = []
    for block in blocks:
        payload: dict[str, object] = {
            "record_schema_version": "1.0.0",
            "episode_id": episode_id,
            "backend_id": backend_id,
            "workload_id": workload_id,
            "source_type": source_type,
            "block": block.to_dict(),
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
        record_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        payload["record_id"] = record_id
        if record_id not in existing_ids:
            append_jsonl(destination, payload)
            existing_ids.add(record_id)
        records.append(record_id)
    return records


def run_temporal_pooling_counterexample() -> dict[str, object]:
    """Reproduce the blueprint's page-14 observed two-block counterexample."""
    ideal = (0.5, 0.5)
    blocks = [
        MeasurementBlock(
            block_id="block_A",
            start_time="2026-01-01T00:00:00+00:00",
            end_time="2026-01-01T00:05:00+00:00",
            counts=(29968, 20032),
        ),
        MeasurementBlock(
            block_id="block_B",
            start_time="2026-01-01T00:05:00+00:00",
            end_time="2026-01-01T00:10:00+00:00",
            counts=(19884, 30116),
        ),
    ]
    plan = StationarityPlan(ideal_probabilities=ideal, plan_id="blueprint-page-14-counterexample")
    result = check_stationarity(blocks, plan)
    expected_block_tvds = (0.09936, 0.10232)
    expected_pooled_tvd = 0.00148
    actual_block_tvds = tuple(float(row["empirical_tvd"]) for row in result.block_results)
    if not np.allclose(actual_block_tvds, expected_block_tvds, atol=1e-12, rtol=0.0):
        raise AssertionError("blueprint counterexample block TVDs were not reproduced")
    if not math.isclose(result.aggregate_empirical_tvd, expected_pooled_tvd, abs_tol=1e-12):
        raise AssertionError("blueprint counterexample pooled TVD was not reproduced")
    if result.status != "NONSTATIONARY_DETECTED":
        raise AssertionError("blueprint temporal pooling counterexample was not flagged")
    return {
        "source_reference": "Q-SHIELD 2.1 blueprint, source page 14, temporal pooling example",
        "synthetic_or_hardware": "synthetic_counts_from_blueprint_example; not a new experiment",
        "ideal_probabilities": list(ideal),
        "result": result.to_dict(),
        "exit_gate_checks": {
            "block_A_empirical_tvd_matches_0_09936": math.isclose(actual_block_tvds[0], 0.09936, abs_tol=1e-12),
            "block_B_empirical_tvd_matches_0_10232": math.isclose(actual_block_tvds[1], 0.10232, abs_tol=1e-12),
            "pooled_empirical_tvd_matches_0_00148": math.isclose(result.aggregate_empirical_tvd, 0.00148, abs_tol=1e-12),
            "nonstationarity_flagged": result.status == "NONSTATIONARY_DETECTED",
        },
    }
