"""Paired, deterministic finite-difference workload sensitivity experiments."""

from __future__ import annotations

from hashlib import sha256
import importlib.metadata
import json
import math
import platform
from statistics import mean, stdev
from typing import Any, Iterable

from qshield.simulation.noise import NoiseProfile, make_profile
from qshield.simulation.paired import CircuitRunner, run_paired_episode, _circuit_identity


def _canonical_digest(payload: Any) -> str:
    return sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _seed_for_replicate(root_seed: int, workload_id: str, replicate: int) -> int:
    digest = sha256(f"{root_seed}:{workload_id}:{replicate}:phase6-sensitivity".encode()).digest()
    return int.from_bytes(digest[:4], "big")


def _counts(record: dict[str, Any], role: str) -> dict[str, int]:
    outputs = record.get("outputs", {})
    item = outputs.get(role)
    if not isinstance(item, dict) or not isinstance(item.get("counts"), dict):
        raise ValueError(f"paired runner output {role!r} must contain a counts mapping")
    values: dict[str, int] = {}
    for outcome, count in item["counts"].items():
        if isinstance(count, bool) or int(count) != count or int(count) < 0:
            raise ValueError(f"invalid count for outcome {outcome!r}")
        values[str(outcome)] = int(count)
    if sum(values.values()) <= 0:
        raise ValueError(f"paired runner output {role!r} has no shots")
    return values


def _empirical_tvd_from_counts(reference: dict[str, int], observed: dict[str, int]) -> float:
    n_ref, n_obs = sum(reference.values()), sum(observed.values())
    if n_ref <= 0 or n_obs <= 0:
        raise ValueError("reference and observed count totals must be positive")
    alphabet = sorted(set(reference) | set(observed))
    if len(alphabet) < 2:
        raise ValueError("TVD requires a known outcome alphabet with at least two categories")
    return 0.5 * sum(
        abs(reference.get(key, 0) / n_ref - observed.get(key, 0) / n_obs)
        for key in alphabet
    )


def _build_profile(profile: NoiseProfile, parameter: str, value: float, suffix: str) -> NoiseProfile:
    parameters = dict(profile.parameters)
    parameters[parameter] = float(value)
    return make_profile(
        profile.mechanism,
        profile_id=f"{profile.profile_id}:{parameter}={value:.17g}:{suffix}",
        physical_edge=profile.physical_edge,
        temporal={},
        **parameters,
    )


def _summary(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"mean": None, "standard_deviation": None, "standard_error": None,
                "normal_approx_95_lower": None, "normal_approx_95_upper": None}
    avg = mean(values)
    sd = stdev(values) if len(values) >= 2 else None
    se = sd / math.sqrt(len(values)) if sd is not None else None
    return {
        "mean": avg,
        "standard_deviation": sd,
        "standard_error": se,
        "normal_approx_95_lower": avg - 1.96 * se if se is not None else None,
        "normal_approx_95_upper": avg + 1.96 * se if se is not None else None,
    }


def run_sensitivity_sweep(
    *,
    runner: CircuitRunner,
    workload_id: str,
    target_circuit: Any,
    probe_circuit: Any,
    profile: NoiseProfile,
    parameter: str,
    deltas: Iterable[float],
    shots: int,
    replicates: int,
    root_seed: int,
    time_step: int = 0,
) -> dict[str, Any]:
    """Estimate paired finite-difference TVD response for a single mechanism/parameter.

    The ideal reference and each noisy execution are run through Phase 5's paired
    framework. Within a replicate, seeds are held fixed over the full perturbation
    curve (common random-number pairing). The returned interval is descriptive normal
    approximation over repeated replicate slopes, not a distribution-free guarantee.
    """
    if not workload_id.strip():
        raise ValueError("workload_id must be non-empty")
    if shots < 1 or replicates < 1 or root_seed < 0 or time_step < 0:
        raise ValueError("shots/replicates must be positive; seed/time_step must be non-negative")
    if parameter not in profile.parameters:
        raise ValueError(f"parameter {parameter!r} is absent from noise profile")
    delta_values = tuple(float(delta) for delta in deltas)
    if not delta_values or any(not math.isfinite(delta) or delta == 0.0 for delta in delta_values):
        raise ValueError("deltas must contain finite, non-zero perturbations")
    if len(set(delta_values)) != len(delta_values):
        raise ValueError("deltas must be unique")

    resolved_base = profile.at_step(time_step)
    base_parameter = float(resolved_base.parameters[parameter])
    perturbations: list[tuple[float, NoiseProfile]] = []
    for delta in delta_values:
        candidate = base_parameter + delta
        perturbations.append((delta, _build_profile(resolved_base, parameter, candidate, f"d{delta:.17g}")))

    package_versions = {}
    for package in ("qiskit", "qiskit-aer", "numpy", "qshield"):
        try:
            package_versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            package_versions[package] = "NOT_INSTALLED"
    circuit_provenance = {
        "target": _circuit_identity(target_circuit),
        "probe": _circuit_identity(probe_circuit),
    }
    config = {
        "workload_id": workload_id,
        "circuits": circuit_provenance,
        "python_version": platform.python_version(),
        "package_versions": package_versions,
        "source_profile_fingerprint": profile.fingerprint,
        "resolved_base_profile_fingerprint": resolved_base.fingerprint,
        "mechanism": profile.mechanism.value,
        "parameter": parameter,
        "base_parameter_value_at_step": base_parameter,
        "deltas": list(delta_values),
        "shots": shots,
        "replicates": replicates,
        "root_seed": root_seed,
        "time_step": time_step,
        "seed_policy": "sha256-derived per workload/replicate, reused across perturbation curve",
        "evidence_class": "synthetic_simulator",
        "method": "paired_empirical_TVD_finite_difference",
    }
    config_fingerprint = _canonical_digest(config)

    observations: list[dict[str, Any]] = []
    slopes_by_delta: dict[float, list[float]] = {delta: [] for delta in delta_values}
    response_by_delta: dict[float, list[float]] = {delta: [] for delta in (0.0, *delta_values)}
    simulator_metadata: set[str] = set()

    for replicate in range(replicates):
        seed = _seed_for_replicate(root_seed, workload_id, replicate)
        episode_id = f"phase6:{workload_id}:replicate:{replicate}"
        baseline_episode = run_paired_episode(
            runner=runner,
            target_circuit=target_circuit,
            probe_circuit=probe_circuit,
            profile=resolved_base,
            episode_id=episode_id,
            workload_family="phase6_sensitivity_target",
            shots=shots,
            root_seed=seed,
            time_step=0,
        )
        d0 = _empirical_tvd_from_counts(
            _counts(baseline_episode, "target_ideal"),
            _counts(baseline_episode, "target_noisy"),
        )
        for output in baseline_episode.get("outputs", {}).values():
            if isinstance(output, dict) and output.get("simulator"):
                simulator_metadata.add(str(output["simulator"]))
        response_by_delta[0.0].append(d0)
        observations.append({
            "replicate": replicate,
            "delta": 0.0,
            "parameter_value": base_parameter,
            "seed": seed,
            "profile_fingerprint": resolved_base.fingerprint,
            "discrepancy_tvd": d0,
            "paired_episode": baseline_episode,
            "role_used_for_D": "target_ideal_vs_target_noisy",
        })

        for delta, perturbed_profile in perturbations:
            episode = run_paired_episode(
                runner=runner,
                target_circuit=target_circuit,
                probe_circuit=probe_circuit,
                profile=perturbed_profile,
                episode_id=episode_id,
                workload_family="phase6_sensitivity_target",
                shots=shots,
                root_seed=seed,
                time_step=0,
            )
            d_perturbed = _empirical_tvd_from_counts(
                _counts(episode, "target_ideal"), _counts(episode, "target_noisy")
            )
            slope = (d_perturbed - d0) / delta
            slopes_by_delta[delta].append(slope)
            response_by_delta[delta].append(d_perturbed)
            for output in episode.get("outputs", {}).values():
                if isinstance(output, dict) and output.get("simulator"):
                    simulator_metadata.add(str(output["simulator"]))
            observations.append({
                "replicate": replicate,
                "delta": delta,
                "parameter_value": base_parameter + delta,
                "seed": seed,
                "profile_fingerprint": perturbed_profile.fingerprint,
                "discrepancy_tvd": d_perturbed,
                "finite_difference_slope": slope,
                "paired_episode": episode,
                "role_used_for_D": "target_ideal_vs_target_noisy",
            })

    response_curve = []
    for delta in (0.0, *delta_values):
        values = response_by_delta[delta]
        response_curve.append({
            "delta": delta,
            "parameter_value": base_parameter + delta,
            "replicate_discrepancies": values,
            **_summary(values),
        })

    slope_curves = []
    for delta in delta_values:
        values = slopes_by_delta[delta]
        slope_curves.append({
            "delta": delta,
            "parameter_value": base_parameter + delta,
            "replicate_slopes": values,
            **_summary(values),
        })

    result: dict[str, Any] = {
        "schema_version": "1.0.0",
        "sweep_id": f"{workload_id}:{profile.mechanism.value}:{parameter}:{config_fingerprint[:12]}",
        "status": "SUPPORTED",
        "evidence_class": "synthetic_simulator",
        "workload_id": workload_id,
        "mechanism": profile.mechanism.value,
        "parameter": parameter,
        "source_profile": profile.to_dict(),
        "resolved_base_profile": resolved_base.to_dict(),
        "time_step": time_step,
        "config": config,
        "config_fingerprint": config_fingerprint,
        "runner_class": f"{type(runner).__module__}.{type(runner).__qualname__}",
        "circuits": circuit_provenance,
        "package_versions": package_versions,
        "simulator_names_observed": sorted(simulator_metadata),
        "simulator_provenance_note": (
            "Runner-reported simulator names are retained; an empty list means the runner did not expose one."
        ),
        "response_curve": response_curve,
        "sensitivity_curve": slope_curves,
        "observations": observations,
        "interpretation": "model-conditioned local finite-difference response; not universal physical sensitivity or causal fault attribution",
    }
    result["replay_fingerprint"] = _canonical_digest({
        "config_fingerprint": config_fingerprint,
        "observations": observations,
    })
    return result


def unsupported_sensitivity_result(
    *, workload_id: str, profile: NoiseProfile, parameter: str, reason: str,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Explicit record for a mechanism the selected runner does not implement."""
    result = {
        "schema_version": "1.0.0",
        "sweep_id": f"{workload_id}:{profile.mechanism.value}:{parameter}:unsupported",
        "status": "UNSUPPORTED",
        "evidence_class": "synthetic_simulator",
        "workload_id": workload_id,
        "mechanism": profile.mechanism.value,
        "parameter": parameter,
        "source_profile": profile.to_dict(),
        "reason": reason,
        "config": config or {},
        "observations": [],
        "response_curve": [],
        "sensitivity_curve": [],
        "interpretation": "no sensitivity estimate was generated because the runner does not support this mechanism",
    }
    result["config_fingerprint"] = _canonical_digest(result["config"])
    result["replay_fingerprint"] = _canonical_digest(result)
    return result


def verify_exact_replay(first: dict[str, Any], replayed: dict[str, Any]) -> bool:
    """Verify exact deterministic replay of recorded experiment evidence."""
    return (
        first.get("status") == replayed.get("status") == "SUPPORTED"
        and first.get("config_fingerprint") == replayed.get("config_fingerprint")
        and first.get("replay_fingerprint") == replayed.get("replay_fingerprint")
        and first.get("observations") == replayed.get("observations")
    )
