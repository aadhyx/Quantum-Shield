# Q-SHIELD core Python wheel

`qshield-0.1.0-py3-none-any.whl` is the built core Python package distribution.

It was created offline with `python -m pip wheel --no-deps --no-build-isolation .`, installed with
`pip install --no-deps --target <directory> <wheel>`, and smoke-tested by importing `qshield` and
constructing `qshield.reporting.evidence.EvidenceReport`.

This is not a standalone environment bundle: install the package dependencies declared in
`pyproject.toml` in the target environment. Quantum simulation, IBM Runtime hardware, and dashboard
features remain optional extras; the wheel does not contain a Streamlit runtime or a provider account.
