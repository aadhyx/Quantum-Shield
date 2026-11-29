import sys


def test_package_import_has_no_provider_side_effects():
    import qshield
    from qshield.contracts import CalibrationSnapshot, DecisionReport

    assert qshield.__version__ == "0.1.0"
    assert CalibrationSnapshot is not None
    assert DecisionReport is not None
    assert "qiskit_ibm_runtime" not in sys.modules
    assert "qiskit_aer" not in sys.modules
