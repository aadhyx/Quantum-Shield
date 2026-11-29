# Phase 4 gate — Statistical evidence and reference-label laboratory

**Status: STATISTICAL BASELINE IMPLEMENTED — RESEARCH GATE OPEN**

| Gate condition | Status | Evidence / remaining work |
|---|---|---|
| Empirical full-distribution TVD | Implemented and unit-tested | Known fixed alphabet; normalized counts |
| Weissman conservative interval | Implemented and unit-tested | Formula matches blueprint; stationary-i.i.d. assumptions documented |
| Three-way reference labels | Implemented and unit-tested | Strict threshold inequalities; INDETERMINATE retained |
| Reference-label pipeline | Implemented | JSONL records retain episode ID, source reference, metric, interval, assumptions |
| Dense / sparse / nonuniform coverage study | Implemented and run | 72 configurations × 2,000 repetitions; CSV and JSON summaries checked in |
| Null false-alarm behaviour | Simulated | No observed false degraded labels; report Wilson upper bounds, not zero-risk claims |
| Degraded label yield | Simulated | True TVD 0.15; full per-configuration rates recorded |
| Shot-feasibility table | Implemented and run | K=2 through 1024; K=16, epsilon=.05, alpha=.05 gives 11,269 sufficient shots for radius <= epsilon/2 |
| Proxy observable labels | Not implemented | Must receive separate metric/interpretation; never label as full TVD |
| Temporal block monitoring | Implemented in Phase 4B | See `PHASE4B_GATE.md`; real simulator/hardware blocks remain unverified |
| Phase 0 threshold sign-off | Pending | Team must approve epsilon, alpha, budgets, seed schedule and evaluation protocol |

## Gate decision

The statistical baseline and synthetic validation artifacts are implemented. The Phase 4 exit gate is **not formally passed**: the declared assumptions must be confirmed for real execution data and Phase 0 sign-off remains pending. Phase 4B now supplies a block-level stationarity monitor, but its own real-execution and block-design gate remains open. The 2,000-repetition study is simulation evidence only; it does not establish hardware validity.
