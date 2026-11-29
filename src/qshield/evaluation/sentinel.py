"""Independent Sentinel audit sampling and probability-weighted estimates."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field


class SentinelCandidate(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    episode_id: str
    group_id: str
    policy_would_escalate: bool
    policy_bypassed: bool
    reference_label: Literal[0, 1] | None = None


class SentinelObservation(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    episode_id: str
    group_id: str
    policy_would_escalate: bool
    policy_bypassed: bool
    reference_label: Literal[0, 1]
    inclusion_probability: float = Field(gt=0, le=1)
    sampling_mode: Literal["simulation_all", "hardware_random_audit"]


@dataclass(frozen=True, slots=True)
class SentinelResult:
    observations: tuple[SentinelObservation, ...]
    planned_candidates: int
    audited_candidates: int
    metrics: dict
    caveats: tuple[str, ...]


def run_sentinel_audit(
    candidates: Iterable[SentinelCandidate], *,
    mode: Literal["simulation_all", "hardware_random_audit"] = "simulation_all",
    bypassed_audit_rate: float = 1.0,
    escalated_audit_rate: float = 1.0,
    seed: int = 20261129,
) -> SentinelResult:
    """Sample independently of the policy action; in simulation, audit every episode.

    For hardware mode the reference label must already come from the independently
    authorized audit measurement; no provider job is launched by this function.
    """
    rows = tuple(candidates)
    if not rows:
        raise ValueError("Sentinel panel is empty")
    if not 0 < bypassed_audit_rate <= 1 or not 0 < escalated_audit_rate <= 1:
        raise ValueError("audit inclusion rates must lie in (0,1]")
    if len({r.episode_id for r in rows}) != len(rows):
        raise ValueError("Sentinel episode IDs must be unique")
    rng = np.random.default_rng(seed)
    observed = []
    for row in rows:
        rate = bypassed_audit_rate if row.policy_bypassed else escalated_audit_rate
        include = True if mode == "simulation_all" else bool(rng.random() < rate)
        if not include:
            continue
        if row.reference_label is None:
            raise ValueError(f"audited episode {row.episode_id} has no independent reference label")
        probability = 1.0 if mode == "simulation_all" else rate
        observed.append(SentinelObservation(
            episode_id=row.episode_id, group_id=row.group_id,
            policy_would_escalate=row.policy_would_escalate,
            policy_bypassed=row.policy_bypassed, reference_label=row.reference_label,
            inclusion_probability=probability, sampling_mode=mode))
    if not observed:
        raise ValueError("the sampling plan selected zero Sentinel observations")
    weights = np.asarray([1.0/o.inclusion_probability for o in observed])
    y = np.asarray([o.reference_label for o in observed], dtype=int)
    predicted = np.asarray([o.policy_would_escalate for o in observed], dtype=bool)
    tp = float(weights[(y == 1) & predicted].sum())
    fn = float(weights[(y == 1) & ~predicted].sum())
    fp = float(weights[(y == 0) & predicted].sum())
    tn = float(weights[(y == 0) & ~predicted].sum())
    recall = tp/(tp+fn) if tp+fn else None
    precision = tp/(tp+fp) if tp+fp else None
    bypassed_n = sum(o.policy_bypassed for o in observed)
    bypassed_positive = sum(o.policy_bypassed and o.reference_label == 1 for o in observed)
    metrics = {"weighted_true_positive":tp,"weighted_false_negative":fn,
               "weighted_false_positive":fp,"weighted_true_negative":tn,
               "weighted_screening_recall":recall,"weighted_screening_precision":precision,
               "audited_bypassed_n":bypassed_n,"audited_bypassed_degraded_n":bypassed_positive,
               "effective_sample_size":float(weights.sum()**2/(weights@weights)),
               "weighted_total_population_estimate":float(weights.sum())}
    caveats = ("Sampling-weighted estimates assume the declared inclusion probabilities are correct.",
               "Cluster/time dependence is not corrected by the Horvitz-Thompson point estimator; confidence intervals must be grouped.",
               "Sentinel labels must be generated independently of policy selection.")
    return SentinelResult(tuple(observed), len(rows), len(observed), metrics, caveats)


def audit_sample_size_for_positive_groups(prevalence: float, *, required_positive_groups: int = 29,
                                          confidence_probability: float = 0.95) -> int:
    """Smallest n with P[Binomial(n, prevalence) >= k] >= target.

    This is only a planning calculation; it is not a power analysis and assumes independent
    episodes with known prevalence.
    """
    if not 0 < prevalence < 1 or required_positive_groups < 1 or not 0 < confidence_probability < 1:
        raise ValueError("prevalence/confidence must be in (0,1) and required_positive_groups >= 1")
    try:
        from scipy.stats import binom
    except ImportError as exc:
        raise RuntimeError("audit sample-size calculation requires scipy from the optional science extra") from exc
    low=max(required_positive_groups,1); high=max(low, int(required_positive_groups/prevalence*2))
    while float(binom.sf(required_positive_groups-1,high,prevalence)) < confidence_probability:
        high *= 2
    while low < high:
        mid=(low+high)//2
        if float(binom.sf(required_positive_groups-1,mid,prevalence)) >= confidence_probability: high=mid
        else: low=mid+1
    return low
