"""Immutable, schema-versioned Q-SHIELD records.

The models preserve evidence references and explicit missingness. They intentionally do not
perform provider calls, load credentials, transpile circuits, or infer unavailable properties.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Probability = Annotated[float, Field(ge=0.0, le=1.0)]
NonNegativeFloat = Annotated[float, Field(ge=0.0)]


class FrozenRecord(BaseModel):
    """Base for immutable records; tuples are used to avoid mutable nested collections."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=True,
    )

    schema_version: Literal["1.0.0"] = "1.0.0"


class MissingStatus(str, Enum):
    OBSERVED = "OBSERVED"
    NOT_EXPOSED = "NOT_EXPOSED"
    RETRIEVAL_FAILED = "RETRIEVAL_FAILED"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class EvidenceOrigin(str, Enum):
    SIMULATION = "SIMULATION"
    HARDWARE = "HARDWARE"
    RECORDED_EXTERNAL = "RECORDED_EXTERNAL"
    ENGINEERING_FIXTURE = "ENGINEERING_FIXTURE"


class ReferenceLabel(str, Enum):
    DEGRADED = "DEGRADED"
    WITHIN_TOLERANCE = "WITHIN_TOLERANCE"
    INDETERMINATE = "INDETERMINATE"
    NOT_EVALUATED = "NOT_EVALUATED"


class RiskDomainStatus(str, Enum):
    SUPPORTED = "SUPPORTED"
    LIMITED_SUPPORT = "LIMITED_SUPPORT"
    OUT_OF_DOMAIN = "OUT_OF_DOMAIN"
    INSUFFICIENT_TRAINING_SUPPORT = "INSUFFICIENT_TRAINING_SUPPORT"
    UNKNOWN = "UNKNOWN"


class QualificationStatus(str, Enum):
    PROPOSED = "PROPOSED"
    QUALIFIED = "QUALIFIED"
    REJECTED = "REJECTED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class DiagnosticOutcome(str, Enum):
    ANOMALY = "ANOMALY"
    NO_ANOMALY_OBSERVED_WITHIN_SCOPE = "NO_ANOMALY_OBSERVED_WITHIN_SCOPE"
    INCONCLUSIVE = "INCONCLUSIVE"
    EXECUTION_FAILED = "EXECUTION_FAILED"
    STALE = "STALE"
    OUT_OF_DOMAIN = "OUT_OF_DOMAIN"


class PostDiagnosticStatus(str, Enum):
    ANOMALY = "ANOMALY"
    NO_ANOMALY_OBSERVED_WITHIN_SCOPE = "NO_ANOMALY_OBSERVED_WITHIN_SCOPE"
    INCONCLUSIVE = "INCONCLUSIVE"
    EXECUTION_FAILED = "EXECUTION_FAILED"
    STALE = "STALE"
    OUT_OF_DOMAIN = "OUT_OF_DOMAIN"
    NOT_RUN = "NOT_RUN"


class ProvenanceEntry(FrozenRecord):
    key: str = Field(min_length=1)
    value: str


class EvidenceProvenance(FrozenRecord):
    origin: EvidenceOrigin
    source_system: str = Field(min_length=1)
    source_record_id: str | None = None
    raw_payload_ref: str | None = None
    collected_at: datetime
    package_versions: tuple[ProvenanceEntry, ...] = ()
    configuration_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")

    @field_validator("collected_at")
    @classmethod
    def timestamp_must_be_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("collected_at must be timezone-aware")
        return value.astimezone(timezone.utc)


class MetricInterval(FrozenRecord):
    lower: Probability
    upper: Probability
    confidence_level: Annotated[float, Field(gt=0.0, lt=1.0)] = 0.95
    method: str = Field(min_length=1)

    @model_validator(mode="after")
    def lower_not_above_upper(self) -> "MetricInterval":
        if self.lower > self.upper:
            raise ValueError("interval lower bound cannot exceed upper bound")
        return self


class CalibrationSnapshot(FrozenRecord):
    snapshot_id: str = Field(min_length=1)
    backend_name: str = Field(min_length=1)
    backend_version: str | None = None
    property_name: str = Field(min_length=1)
    resource_id: str = Field(min_length=1)
    value: float | None = None
    unit: str | None = None
    property_timestamp: datetime | None = None
    snapshot_timestamp: datetime
    retrieved_at: datetime
    backend_updated_at: datetime | None = None
    missing_status: MissingStatus = MissingStatus.OBSERVED
    provenance: EvidenceProvenance

    @field_validator("property_timestamp", "snapshot_timestamp", "retrieved_at", "backend_updated_at")
    @classmethod
    def optional_timestamps_must_be_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None:
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("timestamps must be timezone-aware")
            return value.astimezone(timezone.utc)
        return value

    @model_validator(mode="after")
    def validate_missingness(self) -> "CalibrationSnapshot":
        if self.missing_status == MissingStatus.OBSERVED and self.value is None:
            raise ValueError("OBSERVED calibration properties require a value")
        if self.missing_status != MissingStatus.OBSERVED and self.value is not None:
            raise ValueError("missing calibration properties must not carry an invented value")
        if self.retrieved_at < self.snapshot_timestamp:
            raise ValueError("retrieved_at cannot precede snapshot_timestamp")
        return self


class ExecutionTiming(FrozenRecord):
    """Provider job lifecycle timestamps; absent events remain explicitly absent."""

    job_id: str = Field(min_length=1)
    backend_name: str = Field(min_length=1)
    submitted_at: datetime | None = None
    execution_started_at: datetime | None = None
    completed_at: datetime | None = None
    shots: int = Field(ge=0)
    source_system: str = Field(min_length=1)

    @field_validator("submitted_at", "execution_started_at", "completed_at")
    @classmethod
    def lifecycle_timestamps_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None:
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("execution lifecycle timestamps must be timezone-aware")
            return value.astimezone(timezone.utc)
        return value

    @model_validator(mode="after")
    def lifecycle_order(self) -> "ExecutionTiming":
        known = [v for v in (self.submitted_at, self.execution_started_at, self.completed_at) if v is not None]
        if known != sorted(known):
            raise ValueError("known execution timestamps must be chronologically ordered")
        return self


class OperationRecord(FrozenRecord):
    operation_index: int = Field(ge=0)
    instruction: str = Field(min_length=1)
    physical_qubits: tuple[int, ...] = Field(min_length=1)
    parameters: tuple[str, ...] = ()

    @field_validator("physical_qubits")
    @classmethod
    def qubits_unique(cls, value: tuple[int, ...]) -> tuple[int, ...]:
        if any(q < 0 for q in value) or len(set(value)) != len(value):
            raise ValueError("physical_qubits must be unique non-negative indices")
        return value


class EdgeUse(FrozenRecord):
    qubit_a: int = Field(ge=0)
    qubit_b: int = Field(ge=0)
    occurrences: int = Field(gt=0)

    @model_validator(mode="after")
    def canonical_edge(self) -> "EdgeUse":
        if self.qubit_a >= self.qubit_b:
            raise ValueError("edges must use canonical order qubit_a < qubit_b")
        return self


class WorkloadRecord(FrozenRecord):
    workload_id: str = Field(min_length=1)
    source_circuit_ref: str = Field(min_length=1)
    transpiled_circuit_ref: str = Field(min_length=1)
    backend_name: str = Field(min_length=1)
    backend_version: str | None = None
    target_fingerprint: str | None = None
    instruction_set: tuple[str, ...] = ()
    physical_qubits: tuple[int, ...] = ()
    edges: tuple[EdgeUse, ...] = ()
    ordered_operations: tuple[OperationRecord, ...] = ()
    layout: tuple[tuple[int, int], ...] = ()
    parameters: tuple[str, ...] = ()
    depth: int = Field(ge=0)
    two_qubit_depth: int = Field(ge=0)
    two_qubit_gate_count: int = Field(ge=0)
    measurement_map: tuple[tuple[int, int], ...] = ()
    scheduled_duration_seconds: NonNegativeFloat | None = None
    transpiler_seed: int | None = Field(default=None, ge=0)
    transpiler_settings_ref: str | None = None
    created_at: datetime
    provenance: EvidenceProvenance

    @field_validator("created_at")
    @classmethod
    def created_at_must_be_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("created_at must be timezone-aware")
        return value.astimezone(timezone.utc)

    @field_validator("physical_qubits")
    @classmethod
    def physical_qubits_unique(cls, value: tuple[int, ...]) -> tuple[int, ...]:
        if any(q < 0 for q in value) or len(set(value)) != len(value):
            raise ValueError("physical_qubits must be unique non-negative indices")
        return value

    @model_validator(mode="after")
    def depth_and_mapping_consistent(self) -> "WorkloadRecord":
        if self.two_qubit_depth > self.depth:
            raise ValueError("two_qubit_depth cannot exceed total depth")
        if self.two_qubit_gate_count and not self.edges:
            raise ValueError("two-qubit operations require their physical edge usage to be recorded")
        if self.edges and sum(edge.occurrences for edge in self.edges) != self.two_qubit_gate_count:
            raise ValueError("edge-use occurrences must sum to two_qubit_gate_count")
        for op in self.ordered_operations:
            if self.physical_qubits and not set(op.physical_qubits).issubset(set(self.physical_qubits)):
                raise ValueError("operation references a qubit absent from physical_qubits")
        return self


class OutcomeCount(FrozenRecord):
    outcome: str = Field(min_length=1)
    count: int = Field(gt=0)


class BlockCounts(FrozenRecord):
    block_id: str = Field(min_length=1)
    started_at: datetime
    completed_at: datetime
    shots: int = Field(ge=0)
    counts: tuple[OutcomeCount, ...] = ()

    @field_validator("started_at", "completed_at")
    @classmethod
    def block_timestamps_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("block timestamps must be timezone-aware")
        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def block_integrity(self) -> "BlockCounts":
        if self.completed_at < self.started_at:
            raise ValueError("block completed_at cannot precede started_at")
        if sum(item.count for item in self.counts) != self.shots:
            raise ValueError("block counts must sum to its recorded shots")
        if len({item.outcome for item in self.counts}) != len(self.counts):
            raise ValueError("block outcomes must be unique")
        return self


class ReferenceExecution(FrozenRecord):
    episode_id: str = Field(min_length=1)
    workload_id: str = Field(min_length=1)
    execution_environment: EvidenceOrigin
    backend_or_simulator: str = Field(min_length=1)
    backend_or_simulator_version: str | None = None
    noise_profile_id: str | None = None
    job_id: str | None = None
    submitted_at: datetime | None = None
    execution_started_at: datetime | None = None
    completed_at: datetime | None = None
    shots: int = Field(ge=0)
    raw_counts_ref: str | None = None
    counts: tuple[OutcomeCount, ...] = ()
    per_block_counts: tuple[BlockCounts, ...] = ()
    empirical_distribution: tuple[tuple[str, Probability], ...] = ()
    discrepancy_estimate: Probability | None = None
    discrepancy_interval: MetricInterval | None = None
    label_status: ReferenceLabel = ReferenceLabel.NOT_EVALUATED
    uncertainty_method: str | None = None
    synthetic_ground_truth_tvd: Probability | None = None
    synthetic_ground_truth_positive: bool | None = None
    provenance: EvidenceProvenance

    @field_validator("submitted_at", "execution_started_at", "completed_at")
    @classmethod
    def execution_timestamps_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None:
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("execution timestamps must be timezone-aware")
            return value.astimezone(timezone.utc)
        return value

    @model_validator(mode="after")
    def execution_integrity(self) -> "ReferenceExecution":
        ordered = [x for x in (self.submitted_at, self.execution_started_at, self.completed_at) if x is not None]
        if ordered != sorted(ordered):
            raise ValueError("submission, execution and completion timestamps must be chronological")
        if sum(item.count for item in self.counts) != self.shots:
            raise ValueError("top-level counts must sum to recorded shots")
        if len({item.outcome for item in self.counts}) != len(self.counts):
            raise ValueError("top-level outcomes must be unique")
        if self.execution_environment != EvidenceOrigin.SIMULATION:
            if self.synthetic_ground_truth_tvd is not None or self.synthetic_ground_truth_positive is not None:
                raise ValueError("synthetic ground truth fields are only valid for simulation records")
        if self.empirical_distribution:
            total = sum(prob for _, prob in self.empirical_distribution)
            if abs(total - 1.0) > 1e-8:
                raise ValueError("empirical_distribution probabilities must sum to one")
            if len({outcome for outcome, _ in self.empirical_distribution}) != len(self.empirical_distribution):
                raise ValueError("empirical distribution outcomes must be unique")
        if self.per_block_counts and sum(block.shots for block in self.per_block_counts) != self.shots:
            raise ValueError("per-block shot totals must equal top-level shots")
        if self.execution_environment != self.provenance.origin:
            raise ValueError("execution_environment must match provenance.origin")
        return self


class RiskAssessment(FrozenRecord):
    assessment_id: str = Field(min_length=1)
    workload_id: str = Field(min_length=1)
    prediction_time: datetime
    execution_time_estimate: datetime | None = None
    p_bad: Probability
    measurement_uncertainty: NonNegativeFloat
    model_uncertainty: NonNegativeFloat
    domain_status: RiskDomainStatus
    model_version: str = Field(min_length=1)
    input_evidence_ids: tuple[str, ...] = Field(min_length=1)
    resource_risk_features_ref: str | None = None
    caveats: tuple[str, ...] = ()
    provenance: EvidenceProvenance

    @field_validator("prediction_time", "execution_time_estimate")
    @classmethod
    def risk_timestamps_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None:
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("risk timestamps must be timezone-aware")
            return value.astimezone(timezone.utc)
        return value

    @model_validator(mode="after")
    def unique_evidence(self) -> "RiskAssessment":
        if len(set(self.input_evidence_ids)) != len(self.input_evidence_ids):
            raise ValueError("input_evidence_ids must be unique")
        return self


class CostVector(FrozenRecord):
    diagnostic_shots: int = Field(ge=0)
    probe_circuits: int = Field(ge=0)
    jobs: int = Field(ge=0)
    execution_seconds: NonNegativeFloat | None = None
    queue_seconds: NonNegativeFloat | None = None


class DiagnosticQualification(FrozenRecord):
    qualification_id: str = Field(min_length=1)
    probe_family: str = Field(min_length=1)
    supported_workload_domain: tuple[str, ...] = Field(min_length=1)
    exact_transpiled_probe_ref: str = Field(min_length=1)
    resource_coverage: Probability
    qualified_noise_domains: tuple[str, ...] = ()
    sensitivity: Probability | None = None
    sensitivity_interval: MetricInterval | None = None
    specificity: Probability | None = None
    specificity_interval: MetricInterval | None = None
    inconclusive_rate: Probability | None = None
    cost_vector: CostVector
    validation_episode_count: int = Field(ge=0)
    status: QualificationStatus
    validated_at: datetime | None = None
    expires_at: datetime | None = None
    caveats: tuple[str, ...] = ()
    provenance: EvidenceProvenance

    @field_validator("validated_at", "expires_at")
    @classmethod
    def qualification_timestamps_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None:
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("qualification timestamps must be timezone-aware")
            return value.astimezone(timezone.utc)
        return value

    @model_validator(mode="after")
    def qualification_evidence_complete(self) -> "DiagnosticQualification":
        if self.status == QualificationStatus.QUALIFIED:
            required = (self.sensitivity, self.specificity, self.inconclusive_rate, self.validated_at)
            if any(value is None for value in required):
                raise ValueError("QUALIFIED diagnostics require sensitivity, specificity, inconclusive rate and validated_at")
            if self.validation_episode_count <= 0:
                raise ValueError("QUALIFIED diagnostics require at least one validation episode")
        if self.validated_at and self.expires_at and self.expires_at <= self.validated_at:
            raise ValueError("expires_at must be later than validated_at")
        return self


class DiagnosticResult(FrozenRecord):
    probe_id: str = Field(min_length=1)
    episode_id: str = Field(min_length=1)
    qualification_id: str | None = None
    physical_operands: tuple[int, ...] = ()
    transpiled_circuit_ref: str = Field(min_length=1)
    measurement_bases: tuple[str, ...] = ()
    shots: int = Field(ge=0)
    raw_counts_ref: str | None = None
    counts: tuple[OutcomeCount, ...] = ()
    metrics: tuple[ProvenanceEntry, ...] = ()
    submitted_at: datetime | None = None
    execution_started_at: datetime | None = None
    completed_at: datetime | None = None
    job_id: str | None = None
    outcome_status: DiagnosticOutcome
    evidence_scope: tuple[str, ...] = Field(min_length=1)
    provenance: EvidenceProvenance

    @field_validator("submitted_at", "execution_started_at", "completed_at")
    @classmethod
    def diagnostic_timestamps_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None:
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("diagnostic timestamps must be timezone-aware")
            return value.astimezone(timezone.utc)
        return value

    @model_validator(mode="after")
    def diagnostic_integrity(self) -> "DiagnosticResult":
        ordered = [x for x in (self.submitted_at, self.execution_started_at, self.completed_at) if x is not None]
        if ordered != sorted(ordered):
            raise ValueError("diagnostic timestamps must be chronological")
        if sum(item.count for item in self.counts) != self.shots:
            raise ValueError("diagnostic counts must sum to recorded shots")
        if len(set(self.physical_operands)) != len(self.physical_operands) or any(q < 0 for q in self.physical_operands):
            raise ValueError("physical_operands must be unique non-negative indices")
        return self


class DecisionReport(FrozenRecord):
    report_id: str = Field(min_length=1)
    assessment_id: str = Field(min_length=1)
    selected_action: str = Field(min_length=1)
    action_reason: str = Field(min_length=1)
    qualification_ids_considered: tuple[str, ...] = ()
    diagnostic_result_ids: tuple[str, ...] = ()
    evidence_ids: tuple[str, ...] = ()
    cost_vector: CostVector
    post_test_status: PostDiagnosticStatus
    caveats: tuple[str, ...] = ()
    policy_version: str = Field(min_length=1)
    model_version: str | None = None
    decided_at: datetime
    provenance: EvidenceProvenance

    @field_validator("decided_at")
    @classmethod
    def decision_timestamp_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("decided_at must be timezone-aware")
        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def evidence_ids_unique(self) -> "DecisionReport":
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("evidence_ids must be unique")
        if self.post_test_status == PostDiagnosticStatus.NOT_RUN and self.diagnostic_result_ids:
            raise ValueError("NOT_RUN decisions cannot reference completed diagnostic results")
        return self
