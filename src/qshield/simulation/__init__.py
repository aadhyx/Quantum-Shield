"""Controlled synthetic noise simulation and paired sensitivity tools."""

from qshield.simulation.noise import (
    NoiseMechanism,
    NoiseProfile,
    make_profile,
    mechanism_catalog,
    scenario_catalog,
)
from qshield.simulation.paired import build_holdout_manifest, run_paired_episode
from qshield.simulation.sensitivity import run_sensitivity_sweep, verify_exact_replay

__all__ = [
    "NoiseMechanism",
    "NoiseProfile",
    "make_profile",
    "scenario_catalog",
    "mechanism_catalog",
    "build_holdout_manifest",
    "run_paired_episode",
    "run_sensitivity_sweep",
    "verify_exact_replay",
]
