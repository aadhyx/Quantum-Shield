import pytest

pytest.importorskip("qiskit", reason="Phase 5 Aer integration requires Qiskit")
pytest.importorskip("qiskit_aer", reason="Phase 5 Aer integration requires Qiskit Aer")

from qshield.circuits.library import bell_pair
from qshield.simulation.aer_runner import AerRunner, build_aer_noise_model
from qshield.simulation.noise import NoiseMechanism, make_profile


def test_aer_ideal_and_readout_noise_execute():
    runner = AerRunner()
    ideal = runner.run(bell_pair(), profile=make_profile(NoiseMechanism.NONE, profile_id="ideal"), shots=1024, seed_simulator=7)
    noisy = runner.run(bell_pair(), profile=make_profile(NoiseMechanism.READOUT, profile_id="ro", readout_p01=0.1, readout_p10=0.1), shots=1024, seed_simulator=7)
    assert sum(ideal["counts"].values()) == 1024
    assert sum(noisy["counts"].values()) == 1024
    assert ideal["simulator"] == "qiskit-aer"


def test_aer_localized_edge_requires_mapped_pair():
    profile = make_profile(NoiseMechanism.LOCAL_EDGE, profile_id="edge", p=0.1, physical_edge=(0, 1))
    assert build_aer_noise_model(profile) is not None
