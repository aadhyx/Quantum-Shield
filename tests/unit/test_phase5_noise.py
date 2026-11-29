import pytest

from qshield.simulation.noise import NoiseMechanism, NoiseProfile, make_profile, scenario_catalog, mechanism_catalog
from qshield.simulation.paired import build_holdout_manifest, run_paired_episode


def test_profile_is_explicitly_synthetic_and_fingerprinted():
    p = make_profile(NoiseMechanism.DEPOLARIZING, profile_id="p1", p=0.01)
    assert p.profile_kind == "synthetic_simulator"
    assert p.fingerprint == p.fingerprint
    with pytest.raises(ValueError):
        NoiseProfile("bad", NoiseMechanism.NONE, profile_kind="hardware_calibration")


def test_parameter_validation_and_thermal_physics():
    with pytest.raises(ValueError):
        make_profile(NoiseMechanism.DEPOLARIZING, profile_id="bad", p=1.1)
    with pytest.raises(ValueError):
        make_profile(NoiseMechanism.THERMAL, profile_id="bad", t1=10, t2=30, gate_time=1)
    with pytest.raises(ValueError):
        make_profile(NoiseMechanism.THERMAL, profile_id="missing", t1=10, t2=5)


def test_local_edge_requires_physical_pair():
    with pytest.raises(ValueError):
        make_profile(NoiseMechanism.LOCAL_EDGE, profile_id="edge", p=0.1)
    p = make_profile(NoiseMechanism.LOCAL_EDGE, profile_id="edge", p=0.1, physical_edge=(2, 3))
    assert p.physical_edge == (2, 3)


def test_temporal_modes_are_deterministic_and_bounded():
    gradual = make_profile(NoiseMechanism.DEPOLARIZING, profile_id="g", p=0.01,
                           temporal={"mode": "gradual", "parameter": "p", "start_step": 0, "duration_steps": 4, "peak_multiplier": 3})
    assert gradual.at_step(0).parameters["p"] == pytest.approx(0.015)
    assert gradual.at_step(100).parameters["p"] == pytest.approx(0.03)
    abrupt = make_profile(NoiseMechanism.DEPOLARIZING, profile_id="a", p=0.01,
                          temporal={"mode": "abrupt", "parameter": "p", "start_step": 3, "peak_multiplier": 4})
    assert abrupt.at_step(2).parameters["p"] == pytest.approx(0.01)
    assert abrupt.at_step(3).parameters["p"] == pytest.approx(0.04)
    spike = make_profile(NoiseMechanism.DEPOLARIZING, profile_id="s", p=0.01,
                         temporal={"mode": "spike", "parameter": "p", "start_step": 2, "spike_width": 2, "peak_multiplier": 5})
    assert spike.at_step(2).parameters["p"] == pytest.approx(0.05)
    assert spike.at_step(4).parameters["p"] == pytest.approx(0.01)


def test_blueprint_scenario_catalog_has_s0_to_s7():
    scenarios = scenario_catalog()
    assert list(scenarios) == [f"S{i}_{name}" for i, name in enumerate([
        "STABLE", "GRADUAL_GATE", "SUDDEN_GATE", "ONE_COUPLER", "READOUT", "T1_T2", "MULTI_RESOURCE", "SPIKE_RECOVERY"])]


class FakeRunner:
    def __init__(self): self.calls = []
    def run(self, circuit, *, profile, shots, seed_simulator):
        self.calls.append((circuit, profile.fingerprint, shots, seed_simulator))
        return {"counts": {str(circuit): shots}, "seed_simulator": seed_simulator}


def test_paired_episode_uses_same_noise_instance_and_reproducible_distinct_seeds():
    runner = FakeRunner()
    profile = make_profile(NoiseMechanism.DEPOLARIZING, profile_id="noise", p=0.02)
    record = run_paired_episode(runner=runner, target_circuit="target", probe_circuit="probe",
        profile=profile, episode_id="e1", workload_family="bell_like", shots=1000, root_seed=42)
    assert record["evidence_class"] == "synthetic_simulator"
    assert record["paired_noise_instance"] is True
    noisy = [x for x in runner.calls if x[1] == profile.fingerprint]
    assert len(noisy) == 2 and noisy[0][1] == noisy[1][1]
    assert noisy[0][3] != noisy[1][3]
    second_runner = FakeRunner()
    again = run_paired_episode(runner=second_runner, target_circuit="target", probe_circuit="probe",
        profile=profile, episode_id="e1", workload_family="bell_like", shots=1000, root_seed=42)
    assert [x[3] for x in runner.calls] == [x[3] for x in second_runner.calls]
    assert record["noise_profile_fingerprint"] == again["noise_profile_fingerprint"]


def test_group_holdouts_are_explicit_and_disjoint():
    rows = [
        {"episode_id": "1", "noise_mechanism": "N1", "workload_family": "bell", "noise_profile": {"parameters": {"p": 0.01}}},
        {"episode_id": "2", "noise_mechanism": "N2", "workload_family": "bell", "noise_profile": {"parameters": {"p": 0.02}}},
        {"episode_id": "3", "noise_mechanism": "N1", "workload_family": "ghz", "noise_profile": {"parameters": {"p": 0.03}}},
    ]
    manifest = build_holdout_manifest(rows, heldout_mechanisms={"N2"}, heldout_workload_families={"ghz"}, heldout_parameter_values={"p": {0.01}})
    assert {x["episode_id"] for x in manifest["test"]} == {"1", "2", "3"}
    assert not set(x["episode_id"] for x in manifest["train"]) & set(x["episode_id"] for x in manifest["test"])


def test_mechanism_profiles_require_their_parameters():
    with pytest.raises(ValueError):
        make_profile(NoiseMechanism.READOUT, profile_id="missing-readout")
    with pytest.raises(ValueError):
        make_profile(NoiseMechanism.COHERENT, profile_id="missing-coherent")
    with pytest.raises(ValueError):
        make_profile(NoiseMechanism.CORRELATED, profile_id="missing-correlated")


def test_holdout_manifest_supports_mapping_and_later_time_domains():
    rows = [
        {"episode_id": "early", "noise_mechanism": "N1", "workload_family": "bell", "time_step": 2, "physical_mapping_id": "map-a", "noise_profile": {"parameters": {}}},
        {"episode_id": "late", "noise_mechanism": "N1", "workload_family": "bell", "time_step": 20, "physical_mapping_id": "map-b", "noise_profile": {"parameters": {}}},
    ]
    manifest = build_holdout_manifest(rows, heldout_physical_mappings={"map-a"}, heldout_time_step_after=10)
    assert [x["episode_id"] for x in manifest["test"]] == ["early", "late"]
    assert {x["episode_id"] for x in manifest["train"]} == set()
    assert "physical_mapping" in manifest["test"][0]["holdout_reasons"]
    assert "later_time_window" in manifest["test"][1]["holdout_reasons"]


def test_mechanism_catalog_contains_heldout_n4_and_n6():
    catalog = mechanism_catalog()
    assert catalog["N4_COHERENT_HELDOUT"].mechanism == NoiseMechanism.COHERENT
    assert catalog["N6_CORRELATED_HELDOUT"].mechanism == NoiseMechanism.CORRELATED


def test_temporal_schedule_cannot_push_probability_above_one():
    profile = make_profile(NoiseMechanism.DEPOLARIZING, profile_id="invalid-temporal", p=0.5,
        temporal={"mode": "abrupt", "parameter": "p", "start_step": 0, "peak_multiplier": 3})
    with pytest.raises(ValueError, match=r"outside \[0, 1\]"):
        profile.at_step(0)
