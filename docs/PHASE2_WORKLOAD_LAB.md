# Phase 2 — Quantum Workload Laboratory

## Scope from Q-SHIELD 2.1
Ingest predefined circuits and `QuantumCircuit` objects; transpile against backend/target; preserve source and compiled artifacts, optimization level and seed; extract physical operands, layout, ordered native operations, parameters, counts, depth, two-qubit depth, measurement map and classical mapping; build physical interaction graph/edge-use counts; test mapping, bit ordering, routing/SWAP insertion and native instruction translation.

## Implemented
- Benchmark builders: Bell, GHZ, parity/repetition, linear/ring entanglers, small QFT, small Grover and selected Clifford.
- `extract_workload` accepts backend, target, basis gates and/or coupling map; returns transpiled circuit plus immutable metadata snapshot.
- Physical qubits and couplers derive from qargs in the transpiled circuit, not source-circuit indices.
- Ordered operation records preserve qargs, cargs and parameters; measurements preserve `(physical_qubit, classical_bit)`.
- Two-qubit depth is computed from a circuit containing only transpiled two-qubit instructions.
- QPY and JSON persistence via `save_workload_artifacts`.
- Qiskit remains an optional extra; core imports do not require it.

## Limitations and evidence boundary
No backend target or hardware backend is configured. Default no-backend transpilation is not a physical-device mapping claim. Duration/schedule extraction remains unavailable unless exposed by a backend/scheduling API. Layout introspection is best-effort; actual transpiled qargs are the authoritative operation operands. Qiskit is absent in this runtime and package-index access is unavailable, so integration tests are authored but not executed. No transpilation, routing or hardware result is claimed. QFT/Grover examples are compact benchmark instances, not optimized algorithm claims.

## Run
```bash
uv sync --extra quantum --extra dev
uv run pytest -q
```

## Exit gate
**Open.** The blueprint requires physical operands to match actual transpiled operations and regression tests to cover routed/nontrivial mappings. Run the Qiskit-enabled suite and inspect one persisted QPY/JSON pair before acceptance.
