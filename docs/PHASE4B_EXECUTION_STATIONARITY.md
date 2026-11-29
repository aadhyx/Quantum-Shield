# Phase 4B — Execution stationarity and drift monitoring

## Blueprint scope

Phase 4B detects when pooled measurements hide changes within an execution or across
predefined time blocks. It preserves shot batches, reports aggregate job TVD and
per-block TVD separately, tests adjacent-block distribution changes, controls
multiple comparisons, and marks nonstationary or inconclusive episodes. It does
not equate aggregate output quality with temporal stability.

## Implemented method

The implemented candidate baseline is a Pearson chi-square homogeneity test between
each pair of adjacent blocks. Comparisons are ordered chronologically and adjusted
as one family using Holm-Bonferroni at the configured family-wise alpha. Log-p values
are retained to make extremely small tail probabilities readable even when the
ordinary floating-point p-value underflows to zero. A comparison is not evaluated
when fewer than two categories are observed or any expected cell count is below the
configured minimum; the episode becomes `INDETERMINATE` unless another evaluable
comparison already detects a change. Candidate settings remain subject to team
sign-off in the Phase 0 decision log.

Within-block TVD intervals use the Phase 4 Weissman radius with a Bonferroni
allocation of `alpha / number_of_blocks`, providing simultaneous per-window
coverage under the independent categorical-shot assumptions within each block.
The aggregate job TVD is also reported, but only as a descriptive point estimate.
A pooled Weissman interval is deliberately suppressed: failure to reject a block
change test does not prove stationarity.

## Status meanings

- `NONSTATIONARY_DETECTED`: at least one adjacent-block contrast is significant
  after Holm adjustment.
- `NO_CHANGE_DETECTED_NOT_PROOF_OF_STATIONARITY`: all planned adjacent contrasts
  were evaluable and none was significant. This is not a stationarity certificate.
- `INDETERMINATE`: no change was detected, but at least one planned contrast could
  not be evaluated reliably.
- `INSUFFICIENT_BLOCKS`: fewer than two measurement blocks were provided.

## Important assumptions and limitations

1. Time blocks are non-overlapping, ordered, timestamped, and predeclared.
2. Each adjacent-block comparison treats the counts as independent multinomial
   samples. Within-block Weissman intervals require independent categorical shots.
3. The Pearson asymptotic test is gated by a minimum expected-cell-count rule.
   It is not an exact test, and low-count comparisons abstain rather than silently
   proceeding.
4. Adjacent comparisons can miss changes occurring wholly inside a block. Block
   duration is an experimental-design choice and must be justified before data are
   inspected.
5. Temporal autocorrelation, overdispersion, adaptive block selection, missing
   batches, or non-independent shots can invalidate the nominal inferential claims.
6. A non-significant test is not proof of stationarity. Aggregate TVD cannot be
   used as a substitute for the temporal report.
7. Simulator and hardware records must remain distinguishable by `source_type`.

## Reproduce the blueprint counterexample

Install the science extra because the Pearson test uses SciPy:

```bash
uv sync --extra science --extra dev
uv run pytest -q
uv run python experiments/evaluation/run_phase4b_stationarity.py
```

The deterministic regression fixture reproduces the blueprint's source-page-14
observed counts:

- Block A: 29,968 / 20,032; empirical TVD = 0.09936.
- Block B: 19,884 / 30,116; empirical TVD = 0.10232.
- Pooled: 49,852 / 50,148; empirical TVD = 0.00148.

The monitor must flag the within-execution distribution change even though pooled
aggregate TVD is close to zero. These are the blueprint's illustrative synthetic
counts, not a new simulator or hardware experiment.

## Outputs

- `data/processed/temporal/phase4b_blueprint_counterexample.jsonl`: immutable,
  content-addressed per-window count records.
- `reports/phase4b_per_window_metrics.csv`: block-level metrics and labels.
- `reports/phase4b_temporal_pooling_report.json`: aggregate/per-window report,
  adjusted comparisons, assumptions, caveats and exit-gate assertions.
- `reports/PHASE4B_GATE.md`: implementation and validation status.
