"""Held-out, paired target/probe qualification with dependence-aware summaries."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from qshield.contracts.models import CostVector, DiagnosticOutcome, ReferenceLabel


class ProbeEpisode(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    episode_id: str = Field(min_length=1)
    group_id: str = Field(min_length=1)
    workload_id: str = Field(min_length=1)
    workload_family: str = Field(min_length=1)
    backend_name: str = Field(min_length=1)
    noise_domain: str = Field(min_length=1)
    probe_family: str = Field(min_length=1)
    target_label: ReferenceLabel
    probe_outcome: DiagnosticOutcome
    cost: CostVector
    in_domain: bool = True
    # This is a precomputed, workload-specific pass/fail assessment of resource coverage.
    # It is distinct from in_domain; unknown coverage is retained as not demonstrated.
    resource_coverage_sufficient: bool | None = None
    partition: Literal["qualification", "final_test"] = "qualification"
    target_reference_id: str = Field(min_length=1)
    diagnostic_result_id: str = Field(min_length=1)

    def __init__(self, **data):
        super().__init__(**data)
        if self.target_label == ReferenceLabel.NOT_EVALUATED:
            raise ValueError("target episode requires an independent reference label")


class ProportionInterval(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    estimate: float | None = Field(default=None, ge=0.0, le=1.0)
    lower: float | None = Field(default=None, ge=0.0, le=1.0)
    upper: float | None = Field(default=None, ge=0.0, le=1.0)
    numerator: int = Field(ge=0)
    denominator: int = Field(ge=0)
    confidence_level: float = Field(default=0.95, gt=0.0, lt=1.0)
    method: str = "Wilson score interval"

    def __init__(self, **data):
        super().__init__(**data)
        if self.numerator > self.denominator:
            raise ValueError("proportion numerator cannot exceed denominator")
        if (self.lower is not None and self.upper is not None and self.lower > self.upper):
            raise ValueError("proportion interval lower bound cannot exceed upper bound")
        if self.estimate is not None:
            if self.lower is None or self.upper is None or not self.lower <= self.estimate <= self.upper:
                raise ValueError("proportion estimate must lie within finite interval bounds")
        if self.denominator == 0 and any(v is not None for v in (self.estimate, self.lower, self.upper)):
            raise ValueError("zero-denominator proportion must have null estimate and bounds")


class QualificationRecord(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    qualification_id: str
    probe_family: str
    workload_families: tuple[str, ...]
    backend_names: tuple[str, ...]
    noise_domains: tuple[str, ...]
    status: Literal["QUALIFIED", "CONDITIONALLY_QUALIFIED", "NOT_QUALIFIED", "NOT_TESTED"]
    sensitivity: ProportionInterval
    specificity: ProportionInterval
    inconclusive_rate: ProportionInterval
    resource_coverage: ProportionInterval
    episode_count: int
    independent_group_count: int
    excluded_group_count: int = 0
    qualification_criteria: dict[str, float | int] = Field(default_factory=dict)
    total_cost: CostVector
    validated_at: datetime
    expires_at: datetime | None = None
    qualification_partition_only: bool = True
    caveats: tuple[str, ...] = ()

    def __init__(self, **data):
        super().__init__(**data)
        for stamp in (self.validated_at, self.expires_at):
            if stamp is not None and (stamp.tzinfo is None or stamp.utcoffset() is None):
                raise ValueError("qualification timestamps must be timezone-aware")
        if self.expires_at is not None and self.expires_at <= self.validated_at:
            raise ValueError("qualification expiry must follow its validation timestamp")


def _wilson(k: int, n: int, confidence: float = 0.95) -> ProportionInterval:
    if n <= 0:
        return ProportionInterval(estimate=None, lower=None, upper=None, numerator=k, denominator=n,
                                  confidence_level=confidence)
    # z=1.96 for 95%; use a conservative normal quantile approximation for other CIs only.
    try:
        from scipy.stats import norm
        z = float(norm.ppf(0.5 + confidence/2))
    except ImportError:
        z = 1.96 if abs(confidence - 0.95) < 1e-9 else 2.576
    p = k/n; den = 1 + z*z/n
    center = (p + z*z/(2*n))/den
    radius = z*((p*(1-p)/n + z*z/(4*n*n))**0.5)/den
    lower = min(p, max(0.0, center-radius))
    upper = max(p, min(1.0, center+radius))
    return ProportionInterval(estimate=p, lower=lower, upper=upper,
                              numerator=k, denominator=n, confidence_level=confidence)


def _group_outcomes(rows: tuple[ProbeEpisode, ...]):
    grouped = defaultdict(list)
    for row in rows:
        if row.target_label in (ReferenceLabel.DEGRADED, ReferenceLabel.WITHIN_TOLERANCE):
            grouped[row.group_id].append(row)
    positive, negative = [], []
    for items in grouped.values():
        labels = {r.target_label for r in items}
        if labels == {ReferenceLabel.DEGRADED}:
            positive.append(items)
        elif labels == {ReferenceLabel.WITHIN_TOLERANCE}:
            negative.append(items)
    return positive, negative


def qualify_probe(
    episodes: tuple[ProbeEpisode, ...], *, qualification_id: str,
    minimum_sensitivity: float = 0.85, minimum_specificity: float = 0.90,
    maximum_inconclusive_rate: float = 0.15, minimum_coverage: float = 0.80,
    minimum_independent_groups: int = 20,
) -> QualificationRecord:
    """Qualify only on qualification partitions; correlated rows collapse conservatively by group."""
    rows = tuple(episodes)
    if not rows:
        raise ValueError("qualification requires paired target/probe episodes")
    if any(row.partition != "qualification" for row in rows):
        raise ValueError("final_test episodes are forbidden in diagnostic qualification")
    families = {r.probe_family for r in rows}
    if len(families) != 1:
        raise ValueError("one probe family must be qualified per record")
    positives, negatives = _group_outcomes(rows)
    sens_k = sum(all(r.probe_outcome == DiagnosticOutcome.ANOMALY for r in g) for g in positives)
    spec_k = sum(all(r.probe_outcome == DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE for r in g)
                 for g in negatives)
    sensitivity = _wilson(sens_k, len(positives))
    specificity = _wilson(spec_k, len(negatives))
    grouped_rows: dict[str, list[ProbeEpisode]] = defaultdict(list)
    for row in rows:
        grouped_rows[row.group_id].append(row)
    observed_group_count = len(grouped_rows)
    # Repeated episodes within a workload/time group count once for interval denominators.
    # A group is inconclusive if any of its probe attempts failed to produce a definitive result.
    nondefinitive = {
        DiagnosticOutcome.INCONCLUSIVE,
        DiagnosticOutcome.EXECUTION_FAILED,
        DiagnosticOutcome.STALE,
        DiagnosticOutcome.OUT_OF_DOMAIN,
    }
    inconclusive_groups = sum(
        any(r.probe_outcome in nondefinitive for r in group_rows)
        for group_rows in grouped_rows.values()
    )
    inconclusive = _wilson(inconclusive_groups, observed_group_count)
    # Resource coverage is a separate, explicit assessment supplied by the probe adapter.
    # Missing coverage is conservatively not demonstrated; it is never inferred from in_domain.
    coverage_groups = sum(
        all(r.resource_coverage_sufficient is True for r in group_rows)
        for group_rows in grouped_rows.values()
    )
    coverage = _wilson(coverage_groups, observed_group_count)
    # Only pure, definitively labelled groups count toward the independent support minimum.
    group_count = len(positives) + len(negatives)
    excluded_group_count = observed_group_count - group_count
    enough = group_count >= minimum_independent_groups and len(positives) > 0 and len(negatives) > 0
    criteria_point = (sensitivity.estimate is not None and sensitivity.estimate >= minimum_sensitivity
                      and specificity.estimate is not None and specificity.estimate >= minimum_specificity
                      and inconclusive.estimate is not None and inconclusive.estimate <= maximum_inconclusive_rate
                      and coverage.estimate is not None and coverage.estimate >= minimum_coverage)
    criteria_lcb = (enough and sensitivity.lower is not None and sensitivity.lower >= minimum_sensitivity
                    and specificity.lower is not None and specificity.lower >= minimum_specificity
                    and inconclusive.upper is not None and inconclusive.upper <= maximum_inconclusive_rate
                    and coverage.lower is not None and coverage.lower >= minimum_coverage)
    status = "QUALIFIED" if criteria_lcb else ("CONDITIONALLY_QUALIFIED" if enough and criteria_point else
             ("NOT_QUALIFIED" if enough else "NOT_TESTED"))
    costs = [r.cost for r in rows]
    def sum_if_complete(attribute: str) -> float | None:
        values = [getattr(c, attribute) for c in costs]
        if not values or any(value is None for value in values):
            return None
        return float(sum(values))

    cost = CostVector(diagnostic_shots=sum(c.diagnostic_shots for c in costs),
                      probe_circuits=sum(c.probe_circuits for c in costs), jobs=sum(c.jobs for c in costs),
                      execution_seconds=sum_if_complete("execution_seconds"),
                      queue_seconds=sum_if_complete("queue_seconds"))
    caveats = []
    if not enough: caveats.append("Insufficient independent definitively labelled group count for operational qualification.")
    if excluded_group_count:
        caveats.append(f"{excluded_group_count} groups were excluded from sensitivity/specificity because they were mixed-label or indeterminate-only.")
    caveats.append("Rows within the same group are treated conservatively: every positive must be flagged for that group to count as detected.")
    caveats.append("Inconclusive rate and resource coverage intervals use workload/time groups as the independent units.")
    if any(r.resource_coverage_sufficient is None for r in rows):
        caveats.append("Some resource-coverage assessments are missing; those groups are conservatively not counted as covered.")
    caveats.append("Resource coverage is an explicit probe-versus-target resource assessment, not the in-domain flag.")
    caveats.append("Qualification is limited to the listed workload/backend/noise domains; no hardware transfer is implied.")
    return QualificationRecord(
        qualification_id=qualification_id, probe_family=next(iter(families)),
        workload_families=tuple(sorted({r.workload_family for r in rows})),
        backend_names=tuple(sorted({r.backend_name for r in rows})),
        noise_domains=tuple(sorted({r.noise_domain for r in rows})), status=status,
        sensitivity=sensitivity, specificity=specificity, inconclusive_rate=inconclusive,
        resource_coverage=coverage, episode_count=len(rows), independent_group_count=group_count,
        excluded_group_count=excluded_group_count,
        qualification_criteria={"minimum_sensitivity": minimum_sensitivity,
                                "minimum_specificity": minimum_specificity,
                                "maximum_inconclusive_rate": maximum_inconclusive_rate,
                                "minimum_coverage": minimum_coverage,
                                "minimum_independent_groups": minimum_independent_groups},
        total_cost=cost, validated_at=datetime.now(timezone.utc), caveats=tuple(caveats))


def joint_detection_summary(probe_outcomes: tuple[tuple[DiagnosticOutcome, ...], ...]) -> dict:
    """Measure overlap/combined detection from paired outcomes; no independence assumption."""
    if not probe_outcomes or any(not row for row in probe_outcomes):
        raise ValueError("each paired episode must contain at least one diagnostic outcome")
    n_probes = len(probe_outcomes[0])
    if any(len(row) != n_probes for row in probe_outcomes):
        raise ValueError("all paired episodes must have the same diagnostic count")
    detected = [sum(x == DiagnosticOutcome.ANOMALY for x in row) for row in probe_outcomes]
    return {"episode_count": len(probe_outcomes), "probe_count": n_probes,
            "joint_any_detection_rate": sum(v > 0 for v in detected)/len(detected),
            "all_probe_miss_rate": sum(v == 0 for v in detected)/len(detected),
            "per_episode_detection_count": detected,
            "interpretation": "Empirical joint outcomes; probe-miss independence is not assumed."}
