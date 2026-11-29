# Phase 4B gate — Execution stationarity and drift monitoring

**Status: CORE IMPLEMENTATION COMPLETE — STATISTICAL / HARDWARE GATE OPEN**

| Gate condition | Status | Evidence / remaining work |
|---|---|---|
| Preserve timestamped shot blocks | Implemented | ISO-8601 offset-aware timestamps, fixed alphabet, chronological non-overlapping blocks |
| Per-window measurement store | Implemented | Append-only JSONL, original counts retained, deterministic SHA-256 record IDs, idempotent re-ingestion |
| Aggregate job TVD | Implemented | Descriptive pooled point estimate reported independently |
| Per-block TVD | Implemented | Block estimates and simultaneous Bonferroni-allocated Weissman intervals |
| Predeclared block-change test | Implemented | Adjacent-window Pearson chi-square homogeneity test |
| Multiple comparisons | Implemented | Holm-Bonferroni correction over the complete planned adjacent-comparison family |
| Low-count handling | Implemented | Comparisons below the expected-cell-count requirement abstain; result is indeterminate unless another contrast detects change |
| Pooled-IID safeguard | Implemented | Pooled confidence interval suppressed by design; pooled TVD remains descriptive |
| Blueprint temporal-pooling counterexample | Reproduced | Block TVDs 0.09936 and 0.10232; pooled empirical TVD 0.00148; monitor flags nonstationarity |
| Real simulator/hardware execution blocks | Not verified | Requires retained, timestamped batch counts from a supported simulator/backend |
| Block duration / granularity qualification | Pending | Must be selected and justified before test data are inspected |
| Dependence / overdispersion analysis | Pending | Pearson and Weissman assumptions require validation for actual shot acquisition process |

## Exit-gate decision

The blueprint's deterministic counterexample requirement is satisfied by a regression fixture
reproducing the exact counts reported in the project document. The implementation therefore
reliably demonstrates that pooled aggregate TVD can conceal within-execution variation.

The overall Phase 4B gate is **not formally passed**. Current evidence is a deterministic
reproduction of synthetic example counts and unit tests, not fresh simulator or hardware
measurements. The adjacent-window Pearson test is an asymptotic homogeneity test; the configured
expected-count guard does not solve temporal dependence or arbitrary within-window drift.
A non-significant result is explicitly not treated as proof of stationarity.

## Reproduction

```bash
uv sync --extra science --extra dev
uv run pytest -q
uv run python experiments/evaluation/run_phase4b_stationarity.py
```

The run creates the JSON/CSV report and content-addressed JSONL measurement-block store.
