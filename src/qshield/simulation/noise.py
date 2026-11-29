"""Versioned synthetic noise profiles and deterministic adversarial scenarios.

These profiles are simulator inputs, never hardware calibration snapshots.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from hashlib import sha256
import json
import math
from typing import Any


class NoiseMechanism(StrEnum):
    NONE = "N0_NONE"
    DEPOLARIZING = "N1_DEPOLARIZING"
    READOUT = "N2_READOUT"
    THERMAL = "N3_THERMAL_T1_T2"
    COHERENT = "N4_COHERENT_OVER_ROTATION"
    LOCAL_EDGE = "N5_LOCALIZED_EDGE"
    CORRELATED = "N6_CORRELATED_CONTEXT"
    TEMPORAL = "N7_TEMPORAL_DRIFT"


@dataclass(frozen=True)
class NoiseProfile:
    """A synthetic, immutable noise instance with explicit parameter provenance."""
    profile_id: str
    mechanism: NoiseMechanism
    parameters: dict[str, Any] = field(default_factory=dict)
    temporal: dict[str, Any] = field(default_factory=dict)
    physical_edge: tuple[int, int] | None = None
    profile_kind: str = "synthetic_simulator"
    schema_version: str = "1.0.0"

    def __post_init__(self) -> None:
        if not self.profile_id.strip():
            raise ValueError("profile_id must be non-empty")
        if self.profile_kind != "synthetic_simulator":
            raise ValueError("Phase 5 profiles must be explicitly synthetic_simulator")
        if self.physical_edge is not None and (len(self.physical_edge) != 2 or self.physical_edge[0] == self.physical_edge[1]):
            raise ValueError("physical_edge must contain two distinct qubit indices")
        for key, value in self.parameters.items():
            if isinstance(value, (int, float)) and not math.isfinite(float(value)):
                raise ValueError(f"Non-finite noise parameter: {key}")

    def at_step(self, step: int) -> "NoiseProfile":
        """Resolve deterministic temporal drift at an explicit non-negative step."""
        if step < 0:
            raise ValueError("step must be non-negative")
        if not self.temporal:
            return self
        p = dict(self.parameters)
        mode = self.temporal.get("mode", "gradual")
        start = int(self.temporal.get("start_step", 0))
        duration = max(1, int(self.temporal.get("duration_steps", 10)))
        peak = float(self.temporal.get("peak_multiplier", 2.0))
        if mode == "gradual":
            fraction = min(1.0, max(0.0, (step - start + 1) / duration))
            multiplier = 1.0 + (peak - 1.0) * fraction
        elif mode == "abrupt":
            multiplier = peak if step >= start else 1.0
        elif mode == "spike":
            width = max(1, int(self.temporal.get("spike_width", 1)))
            multiplier = peak if start <= step < start + width else 1.0
        elif mode == "recovery":
            recovery = int(self.temporal.get("recovery_step", start + duration))
            multiplier = peak if start <= step < recovery else 1.0
        else:
            raise ValueError(f"Unsupported temporal mode: {mode}")
        key = str(self.temporal.get("parameter", "p"))
        if key not in p:
            raise ValueError(f"Temporal parameter {key!r} absent from profile")
        p[key] = float(p[key]) * multiplier
        if key in {"p", "readout_p01", "readout_p10", "correlated_p", "crosstalk_p"} and not 0.0 <= p[key] <= 1.0:
            raise ValueError(f"Temporal schedule pushes probability parameter {key} outside [0, 1]")
        return NoiseProfile(
            profile_id=f"{self.profile_id}@step{step}", mechanism=self.mechanism,
            parameters=p, temporal={}, physical_edge=self.physical_edge,
        )

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["mechanism"] = self.mechanism.value
        result["physical_edge"] = list(self.physical_edge) if self.physical_edge else None
        return result

    @property
    def fingerprint(self) -> str:
        payload = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))
        return sha256(payload.encode()).hexdigest()


def make_profile(mechanism: NoiseMechanism | str, *, profile_id: str, **kwargs: Any) -> NoiseProfile:
    """Create a validated profile; parameter ranges are mechanism-specific."""
    mechanism = NoiseMechanism(mechanism)
    required = {
        NoiseMechanism.DEPOLARIZING: {"p"},
        NoiseMechanism.READOUT: {"readout_p01", "readout_p10"},
        NoiseMechanism.THERMAL: {"t1", "t2", "gate_time"},
        NoiseMechanism.COHERENT: {"overrotation_rad"},
        NoiseMechanism.LOCAL_EDGE: {"p"},
        NoiseMechanism.CORRELATED: set(),
        NoiseMechanism.NONE: set(),
        NoiseMechanism.TEMPORAL: {"p"},
    }
    temporal = kwargs.pop("temporal", {})
    physical_edge = kwargs.pop("physical_edge", None)
    ranges = {
        "p": (0.0, 1.0), "readout_p01": (0.0, 1.0), "readout_p10": (0.0, 1.0),
        "overrotation_rad": (-math.pi, math.pi), "t1": (0.0, math.inf),
        "t2": (0.0, math.inf), "gate_time": (0.0, math.inf),
        "correlated_p": (0.0, 1.0), "crosstalk_p": (0.0, 1.0),
    }
    missing = required[mechanism] - set(kwargs)
    if missing:
        raise ValueError(f"{mechanism.value} profile missing required parameters: {sorted(missing)}")
    if mechanism == NoiseMechanism.CORRELATED and not ({"correlated_p", "crosstalk_p"} & set(kwargs)):
        raise ValueError("Correlated/context profile requires correlated_p or crosstalk_p")
    for key, value in kwargs.items():
        if key in ranges and not ranges[key][0] <= float(value) <= ranges[key][1]:
            raise ValueError(f"{key}={value} outside allowed range {ranges[key]}")
    if mechanism == NoiseMechanism.THERMAL:
        if not all(k in kwargs for k in ("t1", "t2", "gate_time")):
            raise ValueError("Thermal profile requires t1, t2 and gate_time")
        if any(float(kwargs[k]) <= 0 for k in ("t1", "t2", "gate_time")):
            raise ValueError("T1, T2 and gate_time must be strictly positive")
        if kwargs["t2"] > 2 * kwargs["t1"]:
            raise ValueError("Physical constraint violated: T2 must be <= 2*T1")
    if mechanism == NoiseMechanism.LOCAL_EDGE and physical_edge is None:
        raise ValueError("Localized-edge profile requires physical_edge=(q0,q1)")
    return NoiseProfile(profile_id, mechanism, dict(kwargs), dict(temporal), tuple(physical_edge) if physical_edge else None)


def scenario_catalog() -> dict[str, NoiseProfile]:
    """Blueprint S0-S7 controlled scenario series; parameters are illustrative."""
    return {
        "S0_STABLE": make_profile(NoiseMechanism.NONE, profile_id="S0_STABLE"),
        "S1_GRADUAL_GATE": make_profile(NoiseMechanism.DEPOLARIZING, profile_id="S1_GRADUAL_GATE", p=0.002, temporal={"mode": "gradual", "parameter": "p", "start_step": 0, "duration_steps": 20, "peak_multiplier": 5.0}),
        "S2_SUDDEN_GATE": make_profile(NoiseMechanism.DEPOLARIZING, profile_id="S2_SUDDEN_GATE", p=0.002, temporal={"mode": "abrupt", "parameter": "p", "start_step": 10, "peak_multiplier": 5.0}),
        "S3_ONE_COUPLER": make_profile(NoiseMechanism.LOCAL_EDGE, profile_id="S3_ONE_COUPLER", p=0.04, physical_edge=(0, 1)),
        "S4_READOUT": make_profile(NoiseMechanism.READOUT, profile_id="S4_READOUT", readout_p01=0.03, readout_p10=0.05),
        "S5_T1_T2": make_profile(NoiseMechanism.THERMAL, profile_id="S5_T1_T2", t1=80_000.0, t2=60_000.0, gate_time=100.0),
        "S6_MULTI_RESOURCE": make_profile(NoiseMechanism.DEPOLARIZING, profile_id="S6_MULTI_RESOURCE", p=0.008),
        "S7_SPIKE_RECOVERY": make_profile(NoiseMechanism.DEPOLARIZING, profile_id="S7_SPIKE_RECOVERY", p=0.002, temporal={"mode": "spike", "parameter": "p", "start_step": 8, "spike_width": 3, "peak_multiplier": 8.0}),
    }


def mechanism_catalog() -> dict[str, NoiseProfile]:
    """Additional registry cases used for held-out mechanism evaluation."""
    return {
        "N4_COHERENT_HELDOUT": make_profile(
            NoiseMechanism.COHERENT, profile_id="N4_COHERENT_HELDOUT", overrotation_rad=0.03
        ),
        "N6_CORRELATED_HELDOUT": make_profile(
            NoiseMechanism.CORRELATED, profile_id="N6_CORRELATED_HELDOUT", correlated_p=0.01
        ),
    }
