"""Transparent evidence-bounded diagnostic selection and post-test state machine."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from qshield.contracts.models import (CostVector, DiagnosticOutcome, PostDiagnosticStatus,
                                      RiskDomainStatus)
from qshield.qualification.core import QualificationRecord


class PolicyDecision(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    decision_id: str
    action: Literal["PROCEED_WITH_EVIDENCE", "RUN_DIAGNOSTIC", "WITHHOLD"]
    reason: str
    selected_probe_family: str | None = None
    qualification_id: str | None = None
    cost_vector: CostVector = Field(default_factory=lambda: CostVector(
        diagnostic_shots=0, probe_circuits=0, jobs=0))
    policy_version: str = "phase9.1.0"
    selection_score: float | None = None
    selection_method: str = "conservative qualification evidence yield per shot"
    evidence_scope: tuple[str, ...] = ()
    caveats: tuple[str, ...] = ()


def select_action(
    risk: dict,
    qualifications: tuple[QualificationRecord, ...],
    *, workload_family: str,
    backend_name: str,
    noise_domain: str,
    decision_id: str,
    p_bad_threshold: float = 0.20,
    model_uncertainty_threshold: float = 0.15,
    measurement_uncertainty_threshold: float = 0.15,
    prediction_time: datetime | None = None,
) -> PolicyDecision:
    """Separate screening and probe selection. Only QUALIFIED probes may be selected."""
    if not 0 <= p_bad_threshold <= 1:
        raise ValueError("p_bad_threshold must lie in [0,1]")
    now = (prediction_time or datetime.now(timezone.utc))
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("prediction_time must be timezone-aware")
    status = str(risk.get("domain_status", RiskDomainStatus.UNKNOWN.value))
    p_bad = risk.get("p_bad")
    if status in {RiskDomainStatus.OUT_OF_DOMAIN.value, RiskDomainStatus.INSUFFICIENT_TRAINING_SUPPORT.value,
                  RiskDomainStatus.UNKNOWN.value} or p_bad is None:
        return PolicyDecision(decision_id=decision_id, action="WITHHOLD",
                              reason="Risk model lacks validated domain support; no reliability claim is made.",
                              caveats=tuple(risk.get("caveats", ())) + ("Domain/measurement evidence is insufficient.",))
    if float(p_bad) < p_bad_threshold and float(risk.get("model_uncertainty") if risk.get("model_uncertainty") is not None else 1.0) <= model_uncertainty_threshold \
            and float(risk.get("measurement_uncertainty") if risk.get("measurement_uncertainty") is not None else 1.0) <= measurement_uncertainty_threshold \
            and status == RiskDomainStatus.SUPPORTED.value:
        return PolicyDecision(decision_id=decision_id, action="PROCEED_WITH_EVIDENCE",
                              reason="Screening thresholds are met; this is not a full-circuit correctness certificate.",
                              evidence_scope=("model-domain-supported", "prediction-time evidence"),
                              caveats=("No diagnostic was run; report only the evidence used by the model.",))
    eligible = []
    for q in qualifications:
        if q.status != "QUALIFIED":
            continue
        if workload_family not in q.workload_families or backend_name not in q.backend_names:
            continue
        if noise_domain not in q.noise_domains:
            continue
        if q.validated_at and q.validated_at > now:
            continue
        if q.expires_at and q.expires_at <= now:
            continue
        if (q.sensitivity.lower is None or q.specificity.lower is None
                or q.resource_coverage.lower is None or q.inconclusive_rate.upper is None):
            continue
        per_episode_shots = q.total_cost.diagnostic_shots / max(q.episode_count, 1)
        conservative_evidence_yield = (q.sensitivity.lower * q.specificity.lower
                                       * q.resource_coverage.lower
                                       * (1.0 - q.inconclusive_rate.upper))
        efficiency = conservative_evidence_yield / max(per_episode_shots, 1.0)
        eligible.append((efficiency, q))
    if not eligible:
        return PolicyDecision(decision_id=decision_id, action="WITHHOLD",
                              reason="No current probe is QUALIFIED for this workload/backend/noise domain.",
                              caveats=("Unqualified, conditionally qualified and not-tested probes remain research-only.",))
    chosen_score, chosen = max(eligible, key=lambda item: (item[0], item[1].qualification_id))
    shots = round(chosen.total_cost.diagnostic_shots / max(chosen.episode_count, 1))
    circuits = round(chosen.total_cost.probe_circuits / max(chosen.episode_count, 1))
    jobs = round(chosen.total_cost.jobs / max(chosen.episode_count, 1))
    return PolicyDecision(decision_id=decision_id, action="RUN_DIAGNOSTIC",
                          reason="Risk screening escalated; selected the most shot-efficient qualified diagnostic.",
                          selected_probe_family=chosen.probe_family, qualification_id=chosen.qualification_id,
                          cost_vector=CostVector(
                              diagnostic_shots=shots, probe_circuits=circuits, jobs=jobs,
                              execution_seconds=(chosen.total_cost.execution_seconds / chosen.episode_count
                                                 if chosen.total_cost.execution_seconds is not None else None),
                              queue_seconds=(chosen.total_cost.queue_seconds / chosen.episode_count
                                             if chosen.total_cost.queue_seconds is not None else None)),
                          selection_score=float(chosen_score),
                          evidence_scope=(workload_family, backend_name, noise_domain),
                          caveats=("Probe results are limited to the qualified domain.",
                                   "A pass does not automatically lower posterior workload risk."))


def post_diagnostic_state(outcome: DiagnosticOutcome, *, qualification: QualificationRecord | None = None,
                          evaluated_at: datetime | None = None) -> PostDiagnosticStatus:
    """Map outcomes exactly; stale/out-of-domain evidence must never be counted as a pass."""
    now = evaluated_at or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("evaluated_at must be timezone-aware")
    if qualification is None or qualification.status != "QUALIFIED":
        return PostDiagnosticStatus.OUT_OF_DOMAIN
    if qualification.expires_at and qualification.expires_at <= now:
        return PostDiagnosticStatus.STALE
    mapping = {
        DiagnosticOutcome.ANOMALY: PostDiagnosticStatus.ANOMALY,
        DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE: PostDiagnosticStatus.NO_ANOMALY_OBSERVED_WITHIN_SCOPE,
        DiagnosticOutcome.INCONCLUSIVE: PostDiagnosticStatus.INCONCLUSIVE,
        DiagnosticOutcome.EXECUTION_FAILED: PostDiagnosticStatus.EXECUTION_FAILED,
        DiagnosticOutcome.STALE: PostDiagnosticStatus.STALE,
        DiagnosticOutcome.OUT_OF_DOMAIN: PostDiagnosticStatus.OUT_OF_DOMAIN,
    }
    return mapping[outcome]
