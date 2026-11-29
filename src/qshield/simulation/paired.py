"""Paired target/probe experiment orchestration and explicit holdout manifests."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol
from hashlib import sha256

from qshield.simulation.noise import NoiseMechanism, NoiseProfile


class CircuitRunner(Protocol):
    def run(self, circuit: Any, *, profile: NoiseProfile, shots: int, seed_simulator: int) -> dict[str, Any]: ...


def _circuit_identity(circuit: Any) -> dict[str, Any]:
    """Return circuit metadata and a stable QPY fingerprint when available."""
    identity: dict[str, Any] = {"name": getattr(circuit, "name", type(circuit).__name__)}
    if hasattr(circuit, "num_qubits"):
        identity["num_qubits"] = int(circuit.num_qubits)
        identity["num_clbits"] = int(getattr(circuit, "num_clbits", 0))
    if hasattr(circuit, "count_ops"):
        identity["operation_counts"] = {str(k): int(v) for k, v in circuit.count_ops().items()}
    try:
        from io import BytesIO
        from qiskit import qpy
        buffer = BytesIO()
        qpy.dump(circuit, buffer)
        identity["fingerprint"] = sha256(buffer.getvalue()).hexdigest()
        identity["fingerprint_method"] = "qiskit_qpy_sha256"
    except (ImportError, TypeError, AttributeError):
        identity["fingerprint"] = sha256(repr(circuit).encode()).hexdigest()
        identity["fingerprint_method"] = "python_repr_sha256_fallback"
    return identity


def _seed(seed: int, label: str) -> int:
    # Stable seed derivation independent of Python's randomized hash().
    import hashlib
    digest = hashlib.sha256(f"{seed}:{label}".encode()).digest()
    return int.from_bytes(digest[:4], "big")


def run_paired_episode(
    *, runner: CircuitRunner, target_circuit: Any, probe_circuit: Any,
    profile: NoiseProfile, episode_id: str, workload_family: str,
    shots: int, root_seed: int, time_step: int = 0,
) -> dict[str, Any]:
    """Run target and probe against the same resolved synthetic noise instance.

    Distinct deterministic shot seeds avoid accidentally reusing samples; the
    physical/noise parameter instance and temporal step are shared.
    """
    if not episode_id.strip() or not workload_family.strip():
        raise ValueError("episode_id and workload_family must be non-empty")
    if shots < 1:
        raise ValueError("shots must be positive")
    resolved = profile.at_step(time_step)
    ideal = NoiseProfile("IDEAL_REFERENCE", NoiseMechanism.NONE)
    outputs: dict[str, Any] = {}
    for role, circuit in (("target", target_circuit), ("probe", probe_circuit)):
        outputs[f"{role}_ideal"] = runner.run(circuit, profile=ideal, shots=shots, seed_simulator=_seed(root_seed, f"{episode_id}:{role}:ideal"))
        outputs[f"{role}_noisy"] = runner.run(circuit, profile=resolved, shots=shots, seed_simulator=_seed(root_seed, f"{episode_id}:{role}:noisy"))
    return {
        "record_version": "1.0.0", "episode_id": episode_id,
        "evidence_class": "synthetic_simulator", "workload_family": workload_family,
        "noise_mechanism": profile.mechanism.value, "noise_profile": profile.to_dict(),
        "resolved_noise_profile": resolved.to_dict(), "noise_profile_fingerprint": resolved.fingerprint,
        "time_step": time_step, "shots_per_execution": shots, "root_seed": root_seed,
        "seed_policy": "sha256-derived role-specific seeds; deterministic",
        "paired_noise_instance": True,
        "circuits": {"target": _circuit_identity(target_circuit), "probe": _circuit_identity(probe_circuit)},
        "outputs": outputs,
    }


def append_episode(path: str | Path, episode: dict[str, Any]) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(episode, sort_keys=True, allow_nan=False) + "\n")


def build_holdout_manifest(
    records: list[dict[str, Any]], *, heldout_mechanisms: set[str] | None = None,
    heldout_workload_families: set[str] | None = None,
    heldout_parameter_values: dict[str, set[float]] | None = None,
    heldout_physical_mappings: set[str] | None = None,
    heldout_time_step_after: int | None = None,
) -> dict[str, Any]:
    """Create group-level holdouts; never randomly split repeated episodes.

    A record is test-only if any declared holdout condition matches. The full
    record is retained in exactly one split and the reason is recorded.
    """
    mechanisms = heldout_mechanisms or set()
    families = heldout_workload_families or set()
    parameter_values = heldout_parameter_values or {}
    mappings = heldout_physical_mappings or set()
    train, test = [], []
    for record in records:
        reasons: list[str] = []
        if record.get("noise_mechanism") in mechanisms:
            reasons.append("mechanism")
        if record.get("workload_family") in families:
            reasons.append("workload_family")
        if record.get("physical_mapping_id") in mappings:
            reasons.append("physical_mapping")
        if heldout_time_step_after is not None and record.get("time_step", -1) > heldout_time_step_after:
            reasons.append("later_time_window")
        params = record.get("noise_profile", {}).get("parameters", {})
        for key, values in parameter_values.items():
            if key in params and float(params[key]) in values:
                reasons.append(f"parameter:{key}")
        item = {"episode_id": record.get("episode_id"), "split": "test" if reasons else "train", "holdout_reasons": reasons}
        (test if reasons else train).append(item)
    return {
        "manifest_version": "1.0.0", "split_unit": "episode_grouped_by_declared_domain",
        "heldout_mechanisms": sorted(mechanisms), "heldout_workload_families": sorted(families),
        "heldout_parameter_values": {k: sorted(v) for k, v in parameter_values.items()},
        "heldout_physical_mappings": sorted(mappings),
        "heldout_time_step_after": heldout_time_step_after,
        "train": train, "test": test,
        "counts": {"train": len(train), "test": len(test)},
        "warning": "This is a deterministic domain holdout manifest, not a claim of representative sampling.",
    }
