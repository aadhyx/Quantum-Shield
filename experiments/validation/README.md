# Analytic toy feasibility study

This is a reproducible analytical Monte Carlo exercise, not a quantum-circuit simulator. It uses the binary parity accumulation formula in the Q-SHIELD 2.1 blueprint to exercise Phase 7–10 contracts in a dependency-independent way.

Two example runs:

```bash
PYTHONPATH=src python experiments/validation/run_analytic_toy_feasibility.py --episodes 1800 --bootstrap-repetitions 100 --seed 20261129 --outdir artifacts/reports/validation/analytic_toy_seed20261129
PYTHONPATH=src python experiments/validation/run_analytic_toy_feasibility.py --episodes 1800 --bootstrap-repetitions 100 --seed 20261201 --outdir artifacts/reports/validation/analytic_toy_seed20261201
```

Read `reports/PHASE7_12_SYNTHETIC_FEASIBILITY_SUPPLEMENT.md` before interpreting any output. In particular, diagnostic families are labelled proxies, not executable Bell/structure circuits, and all generated evidence is synthetic.
