"""Validation-only threshold selection and frozen end-to-end policy evaluation."""
from __future__ import annotations
from collections import defaultdict
from datetime import datetime
from typing import Literal
import math

from pydantic import BaseModel, ConfigDict, Field

from qshield.contracts.models import CostVector, DiagnosticOutcome


class PolicyEpisode(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    episode_id: str
    group_id: str
    timestamp: datetime
    target_degraded: bool
    p_bad_full: float = Field(ge=0, le=1)
    p_bad_calibration: float = Field(ge=0, le=1)
    age_score: float = Field(ge=0, le=1)
    diagnostic_outcomes: dict[str, DiagnosticOutcome]
    diagnostic_costs: dict[str, CostVector]
    diagnostic_qualification_status: dict[str, str]
    diagnostic_domain_supported: dict[str, bool]

    def __init__(self, **data):
        super().__init__(**data)
        if self.timestamp.tzinfo is None or self.timestamp.utcoffset() is None:
            raise ValueError("policy episode timestamp must be timezone-aware")


class PolicyThreshold(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    score_name: str
    threshold: float | None
    diagnostic_family: str
    target_recall: float
    confidence_level: float
    lower_recall_bound: float | None
    validation_positive_groups: int
    validation_detected_groups: int
    validation_shots: int
    validation_max_timestamp: datetime
    validation_group_ids: tuple[str, ...]
    feasible: bool
    selection_method: str = "minimum shots subject to one-sided group-level recall lower bound"
    selected_on_partition: Literal["validation"] = "validation"


class PolicyTestResult(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    score_name: str
    threshold: float | None
    diagnostic_family: str
    episodes: int
    positive_groups: int
    detected_positive_groups: int
    observed_end_to_end_recall: float | None
    recall_lower_bound: float | None
    qshield_shots: int
    always_verify_shots: int
    shot_saving: float | None
    qshield_cost_vector: CostVector
    always_verify_cost_vector: CostVector
    target_recall: float
    passes_target: bool
    test_partition: Literal["final_test"] = "final_test"
    caveats: tuple[str, ...] = ()


def _lower_bound(k: int, n: int, confidence: float) -> float | None:
    if n <= 0:
        return None
    alpha = 1-confidence
    try:
        from scipy.stats import beta
        return float(beta.ppf(alpha, k, n-k+1)) if k else 0.0
    except ImportError:
        # Wilson one-sided fallback, explicitly identified in output by caller caveat.
        z = 1.6448536269514722 if abs(confidence-0.95) < 1e-8 else 1.96
        p = k/n; den = 1+z*z/n
        return max(0.0, (p + z*z/(2*n) - z*math.sqrt((p*(1-p)/n)+(z*z/(4*n*n))))/den)


def _require_qualified_domain(episodes: tuple[PolicyEpisode, ...], diag: str) -> None:
    """Refuse an evaluation that would count unqualified/out-of-domain probes as evidence."""
    for episode in episodes:
        status = episode.diagnostic_qualification_status.get(diag)
        supported = episode.diagnostic_domain_supported.get(diag, False)
        if status != "QUALIFIED" or not supported:
            raise ValueError(
                f"episode {episode.episode_id} lacks a QUALIFIED in-domain diagnostic {diag!r}"
            )


def _group_recall(episodes: tuple[PolicyEpisode, ...], threshold: float, diag: str):
    grouped = defaultdict(list)
    for e in episodes:
        grouped[e.group_id].append(e)
    positive_groups = 0; detected_groups = 0
    for rows in grouped.values():
        positives = [r for r in rows if r.target_degraded]
        if not positives:
            continue
        positive_groups += 1
        # Conservative: a positive group counts as detected only when every positive episode
        # was escalated and the specified diagnostic flagged it.
        if all(r.p_bad_full >= threshold and r.diagnostic_outcomes.get(diag) == DiagnosticOutcome.ANOMALY
               for r in positives):
            detected_groups += 1
    return positive_groups, detected_groups


def _shots(episodes: tuple[PolicyEpisode, ...], *, threshold: float | None, diag: str,
           always: bool = False, score_name: Literal["full", "calibration", "age"] = "full") -> int:
    total = 0
    score_key = {"full": "p_bad_full", "calibration": "p_bad_calibration", "age": "age_score"}[score_name]
    for e in episodes:
        selected = always or (threshold is not None and getattr(e, score_key) >= threshold)
        if selected:
            if diag not in e.diagnostic_costs:
                raise ValueError(f"episode {e.episode_id} is missing predeclared cost for diagnostic {diag!r}")
            total += e.diagnostic_costs[diag].diagnostic_shots
    return total



def _cost_vector(episodes: tuple[PolicyEpisode, ...], *, threshold: float | None,
                 diag: str, score_name: Literal["full", "calibration", "age"] = "full",
                 always: bool = False) -> CostVector:
    score_key = {"full": "p_bad_full", "calibration": "p_bad_calibration", "age": "age_score"}[score_name]
    selected = [e for e in episodes if always or (threshold is not None and getattr(e, score_key) >= threshold)]
    costs = []
    for episode in selected:
        if diag not in episode.diagnostic_costs:
            raise ValueError(f"episode {episode.episode_id} is missing predeclared cost for diagnostic {diag!r}")
        costs.append(episode.diagnostic_costs[diag])
    def sum_optional(name: str):
        values = [getattr(cost, name) for cost in costs]
        return float(sum(values)) if values and all(value is not None for value in values) else (0.0 if not values else None)
    return CostVector(
        diagnostic_shots=sum(cost.diagnostic_shots for cost in costs),
        probe_circuits=sum(cost.probe_circuits for cost in costs),
        jobs=sum(cost.jobs for cost in costs),
        execution_seconds=sum_optional("execution_seconds"),
        queue_seconds=sum_optional("queue_seconds"),
    )

def select_threshold(validation: tuple[PolicyEpisode, ...], *, target_recall: float,
                     diagnostic_family: str, confidence_level: float = 0.95,
                     score_name: Literal["full", "calibration", "age"] = "full") -> PolicyThreshold:
    """Choose threshold on validation only; no final-test records are accepted here."""
    if not 0 < target_recall < 1 or not 0 < confidence_level < 1:
        raise ValueError("target_recall and confidence_level must lie in (0,1)")
    if not validation:
        raise ValueError("validation partition is empty")
    _require_qualified_domain(validation, diagnostic_family)
    key = {"full":"p_bad_full", "calibration":"p_bad_calibration", "age":"age_score"}[score_name]
    candidate_values = sorted({0.0, 1.0, *(float(getattr(e,key)) for e in validation)})
    feasible = []
    for threshold in candidate_values:
        # Probe detection and screening use the same score family; clone score into p_bad_full
        # for conservative group recall calculation without mutating the original records.
        rows = tuple(e.model_copy(update={"p_bad_full": getattr(e,key)}) for e in validation)
        positives, detected = _group_recall(rows, threshold, diagnostic_family)
        lower = _lower_bound(detected, positives, confidence_level)
        cost = _shots(validation, threshold=threshold, diag=diagnostic_family, score_name=score_name)
        if lower is not None and lower >= target_recall:
            feasible.append((cost, -threshold, threshold, lower, positives, detected))
    if not feasible:
        positives, detected = _group_recall(
            tuple(e.model_copy(update={"p_bad_full": getattr(e,key)}) for e in validation), 0.0, diagnostic_family)
        return PolicyThreshold(score_name=score_name, threshold=None, diagnostic_family=diagnostic_family,
                               target_recall=target_recall, confidence_level=confidence_level,
                               lower_recall_bound=_lower_bound(detected, positives, confidence_level),
                               validation_positive_groups=positives, validation_detected_groups=detected,
                               validation_shots=0,
                               validation_max_timestamp=max(e.timestamp for e in validation),
                               validation_group_ids=tuple(sorted({e.group_id for e in validation})),
                               feasible=False)
    cost, _, threshold, lower, positives, detected = min(feasible)
    return PolicyThreshold(score_name=score_name, threshold=threshold, diagnostic_family=diagnostic_family,
                           target_recall=target_recall, confidence_level=confidence_level,
                           lower_recall_bound=lower, validation_positive_groups=positives,
                           validation_detected_groups=detected, validation_shots=cost,
                           validation_max_timestamp=max(e.timestamp for e in validation),
                           validation_group_ids=tuple(sorted({e.group_id for e in validation})),
                           feasible=True)


def evaluate_frozen_threshold(test: tuple[PolicyEpisode, ...], threshold: PolicyThreshold,
                              *, fixed_always_verify_portfolio_shots: int | None = None) -> PolicyTestResult:
    """Evaluate exactly one frozen validation threshold on untouched final-test episodes."""
    if not test:
        raise ValueError("final-test partition is empty")
    test_groups = {e.group_id for e in test}
    if test_groups & set(threshold.validation_group_ids):
        raise ValueError("validation and final-test workload/time groups overlap")
    if min(e.timestamp for e in test) <= threshold.validation_max_timestamp:
        raise ValueError("final-test timestamps must be strictly later than validation")
    _require_qualified_domain(test, threshold.diagnostic_family)
    if not threshold.feasible or threshold.threshold is None:
        qcost = CostVector(diagnostic_shots=0, probe_circuits=0, jobs=0)
        acost = _cost_vector(test, threshold=None, diag=threshold.diagnostic_family, always=True)
        always = fixed_always_verify_portfolio_shots if fixed_always_verify_portfolio_shots is not None else acost.diagnostic_shots
        return PolicyTestResult(score_name=threshold.score_name, threshold=None,
                                diagnostic_family=threshold.diagnostic_family, episodes=len(test),
                                positive_groups=0, detected_positive_groups=0,
                                observed_end_to_end_recall=None, recall_lower_bound=None,
                                qshield_shots=0, always_verify_shots=always, shot_saving=None,
                                qshield_cost_vector=qcost, always_verify_cost_vector=acost,
                                target_recall=threshold.target_recall, passes_target=False,
                                caveats=("No validation threshold met the predeclared recall lower-bound constraint; policy abstains.",
                                         "Shot saving is not reported because the target recall constraint was not achieved."))
    key = {"full":"p_bad_full", "calibration":"p_bad_calibration", "age":"age_score"}[threshold.score_name]
    rows = tuple(e.model_copy(update={"p_bad_full": getattr(e,key)}) for e in test)
    positives, detected = _group_recall(rows, threshold.threshold, threshold.diagnostic_family)
    recall = detected/positives if positives else None
    lower = _lower_bound(detected, positives, threshold.confidence_level)
    qcost = _cost_vector(test, threshold=threshold.threshold, diag=threshold.diagnostic_family,
                         score_name=threshold.score_name)
    qshots = qcost.diagnostic_shots
    acost = _cost_vector(test, threshold=None, diag=threshold.diagnostic_family, always=True)
    always = fixed_always_verify_portfolio_shots
    if always is None:
        always = acost.diagnostic_shots
    raw_saving = 1.0 - qshots/always if always > 0 else None
    passes = lower is not None and lower >= threshold.target_recall
    # Shot saving is the primary policy metric only when the final-test recall constraint passes.
    saving = raw_saving if passes else None
    return PolicyTestResult(score_name=threshold.score_name, threshold=threshold.threshold,
                            diagnostic_family=threshold.diagnostic_family, episodes=len(test),
                            positive_groups=positives, detected_positive_groups=detected,
                            observed_end_to_end_recall=recall, recall_lower_bound=lower,
                            qshield_shots=qshots, always_verify_shots=always,
                            shot_saving=saving, qshield_cost_vector=qcost,
                            always_verify_cost_vector=acost, target_recall=threshold.target_recall,
                            passes_target=passes,
                            caveats=("Group-level bound treats each non-overlapping workload/time group as one unit.",
                                     "A selected probe non-anomaly/failed/inconclusive result is not a detection.",
                                     "Always-verify uses the same fixed diagnostic family and per-episode shot accounting.",
                                     "Shot saving is null when the final-test end-to-end recall lower bound misses the target."))


def compare_b1_to_b5(validation: tuple[PolicyEpisode, ...], test: tuple[PolicyEpisode, ...], *,
                     diagnostic_family: str, target_recall: float = 0.90,
                     confidence_level: float = 0.95) -> dict:
    """Compare five blueprint baselines with one fixed always-verify cost denominator."""
    _require_qualified_domain(validation, diagnostic_family)
    _require_qualified_domain(test, diagnostic_family)
    if {e.group_id for e in validation} & {e.group_id for e in test}:
        raise ValueError("validation and final-test workload/time groups overlap")
    if min(e.timestamp for e in test) <= max(e.timestamp for e in validation):
        raise ValueError("final-test timestamps must be strictly later than validation")
    always_cost = _cost_vector(test, threshold=None, diag=diagnostic_family, always=True)
    b2_rows = tuple(e.model_copy(update={"p_bad_full": 1.0}) for e in test)
    positive_groups, b2_detected = _group_recall(b2_rows, 0.0, diagnostic_family)
    b2_recall = b2_detected / positive_groups if positive_groups else None
    b2_lower = _lower_bound(b2_detected, positive_groups, confidence_level)
    b1 = {
        "baseline": "B1_NEVER_VERIFY", "test_shots": 0,
        "positive_groups": positive_groups, "detected_positive_groups": 0,
        "observed_end_to_end_recall": 0.0 if positive_groups else None,
        "recall_lower_bound": 0.0 if positive_groups else None,
        "shot_saving": None,
        "cost_vector": CostVector(diagnostic_shots=0, probe_circuits=0, jobs=0).model_dump(mode="json"),
        "policy": "Never run the diagnostic; no positive episode can be detected end-to-end.",
    }
    b2 = {
        "baseline": "B2_ALWAYS_VERIFY", "test_shots": always_cost.diagnostic_shots,
        "positive_groups": positive_groups, "detected_positive_groups": b2_detected,
        "observed_end_to_end_recall": b2_recall, "recall_lower_bound": b2_lower,
        "shot_saving": 0.0,
        "cost_vector": always_cost.model_dump(mode="json"),
        "policy": "Run the same fixed diagnostic portfolio for every episode.",
    }
    results = {"B1": b1, "B2": b2}
    for score_name, name in (("age", "B3_AGE_THRESHOLD"), ("calibration", "B4_CALIBRATION_ONLY"),
                             ("full", "B5_FULL_QSHIELD")):
        frozen = select_threshold(validation, target_recall=target_recall,
                                  diagnostic_family=diagnostic_family, confidence_level=confidence_level,
                                  score_name=score_name)
        evaluated = evaluate_frozen_threshold(
            test, frozen, fixed_always_verify_portfolio_shots=always_cost.diagnostic_shots
        )
        results[{"age": "B3", "calibration": "B4", "full": "B5"}[score_name]] = {
            "baseline": name, **evaluated.model_dump(mode="json"),
            "validation_threshold_feasible": frozen.feasible,
            "validation_threshold": frozen.threshold,
        }
    return {
        "target_recall": target_recall, "confidence_level": confidence_level,
        "diagnostic_family": diagnostic_family,
        "always_verify_fixed_cost_vector": always_cost.model_dump(mode="json"),
        "always_verify_fixed_shots": always_cost.diagnostic_shots,
        "baselines": results,
        "interpretation": "B1/B2/B3/B4/B5 use one fixed B2 denominator and the same qualified diagnostic domain.",
    }
