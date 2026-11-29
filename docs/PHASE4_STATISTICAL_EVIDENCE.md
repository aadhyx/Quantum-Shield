# Phase 4 — Statistical evidence and reference-label laboratory

## Scope

This phase implements the blueprint's finite-shot full-distribution TVD evidence baseline before ML training. It provides:

- Empirical `TVD(P_ideal, P_hat_N)` from a known fixed outcome alphabet.
- The conservative Weissman radius and clipped discrepancy interval.
- The exact three-way `DEGRADED` / `WITHIN_TOLERANCE` / `INDETERMINATE` rule.
- Reference-label JSONL construction with source reference and assumptions.
- Reproducible Monte Carlo coverage, false-alarm, label-yield and interval-width studies.
- Conservative shot-feasibility calculations by outcome alphabet size `K` and threshold `epsilon`.

No ML model, sharper multinomial interval, bootstrap-based replacement, proxy observable, hardware measurement, or temporal stationarity detector is introduced here.

## Statistical definition

For ideal distribution `P_ideal` and observed counts `C`, with `N = sum(C)`,

`D_hat_N = 0.5 * sum_z |P_ideal(z) - C_z/N|`.

For `K >= 2` categories and `alpha` in `(0,1)`,

`r_N = sqrt((ln(2^K - 2) + ln(1/alpha)) / (2N))`.

The interval is `[max(0, D_hat_N-r_N), min(1, D_hat_N+r_N)]`. Labels follow the blueprint exactly:

- `DEGRADED` iff lower bound `> epsilon`.
- `WITHIN_TOLERANCE` iff upper bound `<= epsilon`.
- `INDETERMINATE` otherwise.

The Weissman guarantee assumes independent categorical shots from one stationary distribution and a known fixed outcome alphabet. It must not be applied blindly to pooled nonstationary executions. Phase 4B is responsible for block-level stationarity and drift analysis.

## Reproducing the study

```bash
uv run python experiments/evaluation/run_phase4_study.py
uv run pytest -q
```

The default study uses 2,000 repetitions for each of 72 configurations: three ideal distribution profiles (dense uniform, sparse support, nonuniform), four alphabet sizes (`K=2,4,8,16`), three shot budgets (`1024,4096,16384`), and null/degraded scenarios. The degraded scenario is constructed at true TVD `0.15` from its ideal distribution. Monte Carlo confidence intervals for proportions are Wilson score intervals.

Outputs:

- `reports/phase4_coverage_false_alarm.csv`
- `reports/phase4_shot_feasibility.csv`
- `reports/phase4_study_summary.json`

## Generated simulation evidence (seed 20261129)

The checked-in run contains 72 configurations and 2,000 repetitions per configuration. Empirical interval coverage ranged from 99.0% to 100.0%. No false degraded labels occurred in the null simulations; the largest per-configuration 95% Wilson upper bound for the null degraded-label probability was approximately 0.00192. The minimum observed degraded-label yield in the true-TVD-0.15 scenarios was 97.65%.

These are results of the declared synthetic multinomial experiment only. They are not hardware observations and do not prove the assumptions hold for provider executions. The simulation's finite number of repetitions also means empirical coverage is an estimate, not a replacement for the mathematical guarantee.

## Shot feasibility

For the conservative sufficient budget targeting `r_N <= epsilon/2`,

`N >= 2 * (ln(2^K - 2) + ln(1/alpha)) / epsilon^2`.

At `epsilon=0.05`, `alpha=0.05`, `K=16`, the smallest integer sufficient budget is 11,269 shots. At 100,000 shots, the computed radius is approximately 0.0083923. These are conservative sufficient budgets, not minimum sample complexity or universal operational recommendations.

## Known limitations / gate conditions

- Thresholds remain candidate values pending Phase 0 team sign-off.
- The full distribution is currently supported only when the complete outcome alphabet and ideal probabilities are known and tractable.
- Proxy observables are intentionally not called TVD and are not implemented in this phase.
- The interval is stationary-i.i.d.; do not pool across suspected execution drift. Phase 4B must analyze timestamped blocks.
- The study does not validate Qiskit transpilation, calibration adapters, or hardware data from Phases 2 and 3.
- No sharper interval method is selected. Any candidate must undergo the same coverage, false-alarm, interval-width, indeterminate-rate and shot-cost evaluation before adoption.
