# Analytic toy feasibility study — reproducibility note

This is a software feasibility experiment, not a quantum-circuit simulator. It instantiates the blueprint's parity-accumulation expression `q_m = [1-(1-2p)^m]/2` and finite-shot K=2 Weissman labels. It executes model fitting, diagnostic proxy qualification, policy evaluation, Sentinel `simulation_all`, group bootstrap comparisons and synthetic calibration forecasting.

Run two declared seeds from the repository root:

```bash
PYTHONPATH=src python experiments/validation/run_analytic_toy_feasibility.py --episodes 1800 --bootstrap-repetitions 100 --seed 20261129 --outdir artifacts/reports/validation/analytic_toy_seed20261129
PYTHONPATH=src python experiments/validation/run_analytic_toy_feasibility.py --episodes 1800 --bootstrap-repetitions 100 --seed 20261201 --outdir artifacts/reports/validation/analytic_toy_seed20261201
```

The experiment writes a run environment record, DGP description, exact seed schedule, training features and labels, hidden truth oracle (kept outside model input), split manifest, paired probe outcomes, qualification records, model cards, serialized models, H1/H2/H3 reports, Sentinel report, calibration forecast metrics and a human-readable summary.

The feature field `model_conditioned_predicted_parity_discrepancy` is intentionally derived from the toy DGP using the *noisy calibration estimate* and workload opportunity count. That makes this a construct-validity check and can inflate H1 performance relative to what may transfer to hardware.

The two probe names are analytic proxies only. The `bell_local_parity_proxy` is not a Bell-state circuit and performs no ZZ/XX measurement. The `structure_parity_proxy` is not a transpiled mirror/Clifford circuit. Their qualification records must never be placed into the operational qualification registry for physical quantum diagnostics.

For the formal result interpretation and complete metrics, see `reports/PHASE7_12_SYNTHETIC_FEASIBILITY_SUPPLEMENT.md`.
