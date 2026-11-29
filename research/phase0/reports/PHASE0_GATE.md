# Phase 0 — Exit gate and sign-off

**Protocol:** `QSHIELD-P0-2026-11-28-v0.1`  
**Status:** <strong>PREPARED — NOT PASSED</strong>

## Deliverable checklist

- [x] Research question and H1/H2/H3 retained from the proposal.
- [x] Workload episode and independent analysis unit defined.
- [x] Underlying discrepancy and empirical finite-shot estimate distinguished.
- [x] `DEGRADED`, `WITHIN_TOLERANCE` and `INDETERMINATE` label rules defined.
- [x] Proposed initial benchmark scope and epsilon documented.
- [x] Conservative Weissman shot-feasibility calculations generated.
- [x] Recall target and end-to-end recall definition documented.
- [x] Chronological train/validation/test split protocol defined.
- [x] B1–B5 baselines and primary always-verify portfolio proposed.
- [x] Cost vector and shot-saving denominator defined.
- [x] Noise-scenario and benchmark candidate registries created.
- [x] Audit sample-size planning table generated.
- [x] Claims policy and change-control rules documented.
- [x] Phase 0 mathematical unit tests pass.

## Roadmap clarification

- [x] Numbering inconsistency recorded: the blueprint states 13 phases but lists Phase 4B in addition to Phase 0–12.
- [ ] Team confirms Phase 4B is treated as a mandatory subphase/acceptance gate within Phase 4.

## Required human approvals

The following defaults must be reviewed and explicitly accepted or revised before the protocol is frozen:

| Decision | Proposed value | Approval |
|---|---|---|
| Initial reference threshold | `epsilon = 0.05` for 1–4 qubit full-distribution TVD only | Pending |
| Confidence level | 95% (`alpha = 0.05`) | Pending |
| Primary reference shots | 16,384 per episode | Pending |
| Initial full-distribution scope | 1–4 measured qubits (`K <= 16`) | Pending |
| End-to-end recall target | `r0 = 0.90`, one-sided 95% lower bound | Pending |
| Chronological split | 60% / 20% / 20%, grouped by time | Pending |
| Primary B2 panel | Bell ZZ + Bell XX + one family-matched structure probe | Pending |
| B2 shot plan | 4,096 per Bell basis + 4,096 structure-probe shots | Pending |
| Synthetic seed schedule | To be recorded before generation | Pending |
| Exact chronological window boundaries | To be recorded before model selection | Pending |

## Team sign-off

| Member | Review | Signature/date |
|---|---|---|
| Aadhesh M N | Pending | ____________________ |
| Joshitha S S | Pending | ____________________ |
| K Sanjhana | Pending | ____________________ |

## Gate decision

**Do not mark Phase 0 complete until the team approves the values above, records the final time boundaries and seed schedule, and commits a versioned locked protocol.** Hardware shot limits and backend-specific execution budgets remain unset and must be approved separately before Phase 11.
