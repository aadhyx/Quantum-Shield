"""Portable evidence-report construction and JSON/CSV serialization."""
from __future__ import annotations
import csv
import io
import json
from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class EvidenceReport(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    report_version: str = "1.0.0"
    project: str = "Q-SHIELD 2.1"
    team: str = "Ascendants"
    generated_at: datetime
    evidence_class: str = Field(min_length=1)
    # Provenance is tracked per report section; the report-wide class is not
    # sufficient when a bundle contains both simulated and measured records.
    section_provenance: dict[str, Literal[
        "MEASURED_HARDWARE", "SIMULATED", "PREDICTED", "DERIVED",
        "RECORDED_EXTERNAL", "ENGINEERING_FIXTURE",
    ]] = Field(default_factory=dict)
    workload_record: dict[str, Any] | None = None
    calibration_evidence: dict[str, Any] | None = None
    feature_vector: dict[str, Any] | None = None
    risk_assessment: dict[str, Any] | None = None
    qualifications: tuple[dict[str, Any], ...] = ()
    decision: dict[str, Any] | None = None
    diagnostic_result: dict[str, Any] | None = None
    # Keep aggregate output quality distinct from temporal stability. A stable
    # distribution can still be wrong, and a good aggregate can hide drift.
    aggregate_quality: dict[str, Any] | None = None
    temporal_stability: dict[str, Any] | None = None
    execution_stationarity: dict[str, Any] | None = None
    cost_vector: dict[str, Any] | None = None
    caveats: tuple[str, ...] = ()

    def __init__(self, **data):
        if "generated_at" not in data:
            data["generated_at"] = datetime.now(timezone.utc)
        super().__init__(**data)
        if self.generated_at.tzinfo is None or self.generated_at.utcoffset() is None:
            raise ValueError("generated_at must be timezone-aware")

    def to_json(self) -> str:
        return json.dumps(self.model_dump(mode="json"), sort_keys=True, indent=2, allow_nan=False)

    def to_csv(self) -> str:
        """Flatten evidence provenance into a stable key/value CSV, not an ad-hoc wide table."""
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(("field", "value"))
        for key, value in sorted(self.model_dump(mode="json").items()):
            writer.writerow((key, json.dumps(value, sort_keys=True, allow_nan=False)))
        return buffer.getvalue()

    @classmethod
    def from_json(cls, payload: str) -> "EvidenceReport":
        return cls.model_validate_json(payload)
