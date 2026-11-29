"""Optional Qiskit Aer execution adapter for supported synthetic noise channels."""
from __future__ import annotations

from typing import Any

from qshield.simulation.noise import NoiseMechanism, NoiseProfile


class AerUnavailableError(ImportError):
    pass


class UnsupportedAerMechanism(NotImplementedError):
    pass


def _aer_imports() -> tuple[Any, ...]:
    try:
        from qiskit_aer import AerSimulator
        from qiskit_aer.noise import NoiseModel, ReadoutError, coherent_unitary_error, depolarizing_error, pauli_error, thermal_relaxation_error
        from qiskit.quantum_info import Operator
        from qiskit.circuit.library import RZZGate
    except ImportError as exc:
        raise AerUnavailableError("Install Q-SHIELD quantum extras: `uv sync --extra quantum --extra dev`") from exc
    return AerSimulator, NoiseModel, ReadoutError, coherent_unitary_error, depolarizing_error, pauli_error, thermal_relaxation_error, Operator, RZZGate


def build_aer_noise_model(profile: NoiseProfile) -> Any:
    """Translate a profile to Aer; context-dependent crosstalk is not faked."""
    (AerSimulator, NoiseModel, ReadoutError, coherent_unitary_error, depolarizing_error,
     pauli_error, thermal_relaxation_error, Operator, RZZGate) = _aer_imports()
    model = NoiseModel()
    p = profile.parameters
    m = profile.mechanism
    oneq = ["x", "y", "z", "h", "s", "sdg", "sx", "rx", "ry", "rz"]
    twoq = ["cx", "cz", "ecr"]
    if m == NoiseMechanism.NONE:
        return model
    if m == NoiseMechanism.DEPOLARIZING:
        if float(p.get("p", 0.0)) > 0:
            model.add_all_qubit_quantum_error(depolarizing_error(float(p["p"]), 1), oneq)
            model.add_all_qubit_quantum_error(depolarizing_error(min(1.0, float(p["p"]) * 1.5), 2), twoq)
    elif m == NoiseMechanism.READOUT:
        error = ReadoutError([[1 - float(p["readout_p01"]), float(p["readout_p01"])], [float(p["readout_p10"]), 1 - float(p["readout_p10"])]])
        model.add_all_qubit_readout_error(error)
    elif m == NoiseMechanism.THERMAL:
        error = thermal_relaxation_error(float(p["t1"]), float(p["t2"]), float(p["gate_time"]))
        model.add_all_qubit_quantum_error(error, oneq)
    elif m == NoiseMechanism.COHERENT:
        delta = float(p["overrotation_rad"])
        error = coherent_unitary_error(Operator(RZZGate(delta)).data)
        model.add_all_qubit_quantum_error(error, ["cx"])
    elif m == NoiseMechanism.LOCAL_EDGE:
        q0, q1 = profile.physical_edge or (-1, -1)
        if q0 < 0 or q1 < 0:
            raise ValueError("Localized edge indices must be non-negative")
        error = depolarizing_error(float(p["p"]), 2)
        model.add_quantum_error(error, ["cx", "cz", "ecr"], [q0, q1])
    elif m == NoiseMechanism.CORRELATED:
        cp = float(p.get("correlated_p", 0.0))
        if cp:
            error = pauli_error([("II", 1.0 - cp), ("ZZ", cp)])
            model.add_all_qubit_quantum_error(error, ["cx"])
        if float(p.get("crosstalk_p", 0.0)) > 0:
            raise UnsupportedAerMechanism("Context-dependent crosstalk requires a custom simulator hook; Aer adapter will not approximate it as independent gate noise.")
    else:
        raise UnsupportedAerMechanism(f"Aer translation not implemented for {m.value}")
    return model


class AerRunner:
    """Run a measured QuantumCircuit with deterministic simulator seed."""
    def run(self, circuit: Any, *, profile: NoiseProfile, shots: int, seed_simulator: int) -> dict[str, Any]:
        if shots < 1:
            raise ValueError("shots must be positive")
        AerSimulator, *_ = _aer_imports()
        noise_model = build_aer_noise_model(profile)
        simulator = AerSimulator(noise_model=noise_model)
        compiled = circuit
        result = simulator.run(compiled, shots=shots, seed_simulator=seed_simulator).result()
        counts = result.get_counts(0)
        return {"counts": dict(counts), "shots": shots, "seed_simulator": seed_simulator,
                "simulator": "qiskit-aer", "noise_profile_id": profile.profile_id,
                "noise_profile_fingerprint": profile.fingerprint, "success": bool(result.success)}
