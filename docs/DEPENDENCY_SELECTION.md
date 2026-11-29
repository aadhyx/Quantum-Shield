# Dependency Selection Record — 28 November 2026

The following exact versions are the initial project pins, not a claim that these are permanently preferred. Revalidate before upgrading the stack.

| Package | Exact pin | Selection note |
|---|---:|---|
| Python | `>=3.11,<3.14` | Matches current IBM Runtime client declared Python classifiers (3.10–3.13), while dropping Python 3.10 for this new project. |
| Qiskit | `2.6.2` | Current stable Qiskit 2.6 line; Aer ecosystem compatibility listing reports 2.6.2 as highest supported. |
| Qiskit Aer | `0.18.4` | Current listed Aer release; compatibility metadata declares Qiskit `<3,>=1.1.0` and highest supported 2.6.2. |
| qiskit-ibm-runtime | `0.49.0` | Current release shown in IBM client release notes; its package metadata requires `qiskit>=2.3.0,<3`. |
| NumPy | `2.3.5` | Exact scientific base pin; above Runtime's declared minimum `1.26.2`. |
| SciPy | `1.17.0` | Exact scientific pin. |
| pandas | `2.2.3` | Exact data handling pin. |
| scikit-learn | `1.8.0` | Exact baseline modelling pin for later phase use. |
| Pydantic | `2.13.5` | Versioned schema and validation; also satisfies Runtime's declared `>=2.13.0`. |
| PyYAML | `6.0.3` | Safe YAML configuration parsing. |
| pytest | `9.0.2` | Unit/integration/regression tests. |

## Compatibility evidence checked

- Qiskit roadmap identifies 2.6 as the current stable release and 2.6.2 as the compatible highest version in the Aer package metadata. [Qiskit roadmap](https://github.com/Qiskit/qiskit/wiki/Roadmap) and [Aer compatibility](https://qiskit.github.io/ecosystem/pypi/qiskit-aer/).
- Qiskit Aer is listed at 0.18.4. Its release notes describe current wheel support and its reduced-maintenance status; this status should be considered when planning new simulator-specific features. [Aer release notes](https://qiskit.github.io/qiskit-aer/release_notes.html).
- IBM Runtime release notes list 0.49.0 (10 August 2026). The project's current metadata requires Qiskit `>=2.3.0,<3`, Pydantic `>=2.13.0`, NumPy `>=1.26.2`, and Python `>=3.10`; its classifiers currently enumerate Python 3.10–3.13. [IBM Runtime release notes](https://qiskit.qotlabs.org/docs/api/qiskit-ibm-runtime/release-notes) and [package metadata](https://github.com/Qiskit/qiskit-ibm-runtime/blob/main/pyproject.toml).

The Qiskit SDK, Aer simulator and IBM Runtime client are optional extras so the core records/configuration can be tested without provider credentials. Exact direct pins are committed in `pyproject.toml`; a complete transitive `uv.lock` could not be resolved in the current container because outbound PyPI DNS/network access failed. Do not mistake direct pins for a full transitive lock. Run `uv lock` in a network-enabled development environment, review its changes, then commit the generated `uv.lock`. Installing `.[all,dev]` installs the full declared stack; no login or service object is created by this package.
