# Data directory policy

- `raw/` stores untouched provider responses, raw circuits and measurement payloads; never overwrite originals.
- `processed/` stores reproducible derived datasets and links to raw inputs.
- `labels/` stores versioned reference labels, uncertainty intervals, and label provenance.
- Simulation and hardware data must be physically and logically distinguishable.
- No real data are included in Phase 1.
