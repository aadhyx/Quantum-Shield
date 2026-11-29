from __future__ import annotations

import json

import pytest

from qshield.statistics.stationarity import (
    MeasurementBlock,
    StationarityPlan,
    check_stationarity,
    persist_measurement_blocks,
    run_temporal_pooling_counterexample,
)


def _block(block_id, start, end, counts):
    return MeasurementBlock(block_id, start, end, tuple(counts))


def _plan(**kwargs):
    return StationarityPlan(ideal_probabilities=(0.5, 0.5), **kwargs)


def test_blueprint_temporal_pooling_counterexample_is_reproduced_and_flagged():
    report = run_temporal_pooling_counterexample()
    result = report["result"]
    assert [row["empirical_tvd"] for row in result["block_results"]] == pytest.approx(
        [0.09936, 0.10232]
    )
    assert result["aggregate_empirical_tvd"] == pytest.approx(0.00148)
    assert result["status"] == "NONSTATIONARY_DETECTED"
    assert all(report["exit_gate_checks"].values())


def test_identical_adjacent_blocks_do_not_trigger_change_alarm():
    blocks = [
        _block("a", "2026-01-01T00:00:00+00:00", "2026-01-01T00:01:00+00:00", [5000, 5000]),
        _block("b", "2026-01-01T00:01:00+00:00", "2026-01-01T00:02:00+00:00", [5000, 5000]),
        _block("c", "2026-01-01T00:02:00+00:00", "2026-01-01T00:03:00+00:00", [5000, 5000]),
    ]
    result = check_stationarity(blocks, _plan())
    assert result.status == "NO_CHANGE_DETECTED_NOT_PROOF_OF_STATIONARITY"
    assert result.number_of_planned_comparisons == 2
    assert result.number_of_evaluable_comparisons == 2
    assert all(row["p_value_holm"] == pytest.approx(1.0) for row in result.comparisons)


def test_pooled_confidence_interval_is_suppressed_by_design():
    report = run_temporal_pooling_counterexample()["result"]
    assert report["pooled_confidence_interval"] is None
    assert "SUPPRESSED_BY_DESIGN" in report["pooled_inference_status"]


def test_low_expected_counts_make_monitor_indeterminate_not_stable():
    blocks = [
        _block("a", "2026-01-01T00:00:00+00:00", "2026-01-01T00:01:00+00:00", [3, 1]),
        _block("b", "2026-01-01T00:01:00+00:00", "2026-01-01T00:02:00+00:00", [1, 3]),
    ]
    result = check_stationarity(blocks, _plan(min_expected_count=5))
    assert result.status == "INDETERMINATE"
    assert result.number_of_evaluable_comparisons == 0
    assert result.comparisons[0]["status"] == "NOT_EVALUABLE_LOW_EXPECTED_COUNTS"


def test_single_block_is_not_claimed_stationary():
    blocks = [_block("a", "2026-01-01T00:00:00+00:00", "2026-01-01T00:01:00+00:00", [5, 5])]
    result = check_stationarity(blocks, _plan())
    assert result.status == "INSUFFICIENT_BLOCKS"
    assert result.number_of_planned_comparisons == 0


def test_out_of_order_or_overlapping_blocks_rejected():
    blocks = [
        _block("a", "2026-01-01T00:02:00+00:00", "2026-01-01T00:03:00+00:00", [5, 5]),
        _block("b", "2026-01-01T00:01:00+00:00", "2026-01-01T00:04:00+00:00", [5, 5]),
    ]
    with pytest.raises(ValueError, match="chronologically"):
        check_stationarity(blocks, _plan())


def test_timezone_naive_timestamps_rejected():
    blocks = [_block("a", "2026-01-01T00:00:00", "2026-01-01T00:01:00", [5, 5])]
    with pytest.raises(ValueError, match="UTC offset"):
        check_stationarity(blocks, _plan())


def test_fixed_alphabet_and_positive_block_shots_enforced():
    blocks = [
        _block("a", "2026-01-01T00:00:00+00:00", "2026-01-01T00:01:00+00:00", [5, 5]),
        _block("b", "2026-01-01T00:01:00+00:00", "2026-01-01T00:02:00+00:00", [0, 0]),
    ]
    with pytest.raises(ValueError, match="at least one shot"):
        check_stationarity(blocks, _plan())


def test_window_records_preserve_counts_and_are_content_addressed(tmp_path):
    blocks = [
        _block("a", "2026-01-01T00:00:00+00:00", "2026-01-01T00:01:00+00:00", [29968, 20032]),
        _block("b", "2026-01-01T00:01:00+00:00", "2026-01-01T00:02:00+00:00", [19884, 30116]),
    ]
    target = tmp_path / "temporal" / "blocks.jsonl"
    ids = persist_measurement_blocks(
        target, blocks, episode_id="episode-1", backend_id="fixture-backend",
        workload_id="workload-1", source_type="synthetic_fixture",
    )
    records = [json.loads(line) for line in target.read_text().splitlines()]
    assert len(ids) == len(records) == 2
    assert records[0]["block"]["counts"] == [29968, 20032]
    assert records[1]["block"]["counts"] == [19884, 30116]
    assert records[0]["source_type"] == "synthetic_fixture"
    assert records[0]["record_id"] == ids[0]
    assert len(ids[0]) == 64


def test_multiple_comparisons_use_holm_adjusted_values():
    blocks = [
        _block("a", "2026-01-01T00:00:00+00:00", "2026-01-01T00:01:00+00:00", [6000, 4000]),
        _block("b", "2026-01-01T00:01:00+00:00", "2026-01-01T00:02:00+00:00", [4000, 6000]),
        _block("c", "2026-01-01T00:02:00+00:00", "2026-01-01T00:03:00+00:00", [6000, 4000]),
        _block("d", "2026-01-01T00:03:00+00:00", "2026-01-01T00:04:00+00:00", [4000, 6000]),
    ]
    result = check_stationarity(blocks, _plan())
    assert result.number_of_planned_comparisons == 3
    assert all(row["p_value_holm"] is not None for row in result.comparisons)
    assert all(
        row["p_value_holm"] >= row["p_value_raw"]
        for row in result.comparisons
    )
    assert result.status == "NONSTATIONARY_DETECTED"


def test_measurement_store_reingestion_is_idempotent(tmp_path):
    block = _block(
        "a", "2026-01-01T00:00:00+00:00", "2026-01-01T00:01:00+00:00", [5, 5]
    )
    target = tmp_path / "blocks.jsonl"
    kwargs = dict(
        episode_id="episode-1", backend_id="fixture-backend", workload_id="workload-1",
        source_type="synthetic_fixture",
    )
    first_ids = persist_measurement_blocks(target, [block], **kwargs)
    second_ids = persist_measurement_blocks(target, [block], **kwargs)
    assert first_ids == second_ids
    assert len(target.read_text().splitlines()) == 1
