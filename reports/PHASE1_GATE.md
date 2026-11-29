# Phase 1 Exit-Gate Report

**Phase:** 1 — Engineering foundation and data contracts  
**Status:** `IMPLEMENTATION_CANDIDATE — INDEPENDENT CLEAN-INSTALL CHECK PENDING`  
**Blueprint acceptance condition:** A clean environment can import `qshield` and run tests without IBM hardware credentials.

## Deliverables

- [x] Importable `qshield` package and package metadata.
- [x] Six YAML configuration files: experiment, backend, labels, noise, models, policy.
- [x] Frozen, versioned records for all seven blueprint contract families.
- [x] Provenance, explicit missingness, separated timestamps, origin separation, and schema version fields.
- [x] Deterministic Python/NumPy seed helper and run manifest with package versions/config SHA-256.
- [x] Exact direct dependency pins and optional-extra groups; no credentials in repository.
- [ ] Full transitive `uv.lock` resolution (blocked in this generation environment because PyPI DNS/network access is unavailable).
- [x] Unit, integration, and regression test scaffolding.
- [x] Core package does not import provider SDKs or contact a provider at import time.

## Local validation performed

The generation environment provides Python 3.13.5, Pydantic 2.13.5, PyYAML 6.0.3, NumPy 2.3.5, and pytest 9.0.2. The Qiskit packages are not preinstalled in that environment. Tests can therefore validate core import/contracts without making a claim that the optional quantum stack was installed or exercised here.

Core local test result: `24 passed`. The package was built and installed in editable mode into a new virtual environment layered over the available system-site packages. A full dependency-isolated clean install, including the Qiskit extras, remains pending because this generation environment cannot reach PyPI; this gate therefore remains open.

## Not implemented in Phase 1

Quantum circuit transpilation/feature extraction, backend calibration ingestion, statistical label generation, stationarity detection, Aer noise scenarios, ML models, diagnostics, selective policy, Sentinel audit, hardware jobs, and dashboard.

## Validation log

- `python -m compileall -q src tests` — passed.
- `PYTHONPATH=src pytest -q` — 24 passed after the final positive/round-trip cases were added.
- Fresh-venv test rerun — 24 passed using the editable package and available system-site dependencies.
- Editable build/install — succeeded with `pip install --no-build-isolation --no-deps -e .` using the available setuptools backend.
- Fresh-venv import smoke test — `qshield 0.1.0`; all seven contract model classes imported; optional IBM Runtime and Aer modules were not imported.
- Full clean dependency resolution and `uv.lock` — not completed; PyPI DNS access failed.

## Required team check

Each member should create a fresh Python 3.11–3.13 virtual environment, install the declared extras, run `pytest`, and confirm there are no credentials, local data, or provider connection requirements. Record the Python version and lockfile hash in the team log.
