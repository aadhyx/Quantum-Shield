import importlib.util
import pytest

def test_phase2_modules_fail_with_actionable_message_without_qiskit():
    if importlib.util.find_spec("qiskit") is not None: pytest.skip("Qiskit installed; integration tests cover this path.")
    with pytest.raises(ImportError,match="requires Qiskit"):
        import qshield.circuits.library  # noqa: F401
    with pytest.raises(ImportError,match="requires Qiskit"):
        import qshield.workload.extractor  # noqa: F401
