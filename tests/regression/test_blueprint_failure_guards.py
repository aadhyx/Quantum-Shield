"""Regression tests mapped to explicit Q-SHIELD 2.1 red-team findings."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from qshield.contracts import CalibrationSnapshot
from qshield.contracts.models import EvidenceOrigin, EvidenceProvenance, MissingStatus


def test_missing_calibration_is_not_misread_as_healthy_zero():
    now = datetime(2026, 11, 28, tzinfo=timezone.utc)
    provenance = EvidenceProvenance(
        origin=EvidenceOrigin.ENGINEERING_FIXTURE,
        source_system="regression-test", collected_at=now,
    )
    with pytest.raises(ValidationError):
        CalibrationSnapshot(
            snapshot_id="missing-zero", backend_name="fixture", property_name="T1",
            resource_id="qubit:2", value=0.0, snapshot_timestamp=now,
            retrieved_at=now, missing_status=MissingStatus.NOT_EXPOSED,
            provenance=provenance,
        )


def test_extra_fields_are_rejected_to_prevent_silent_schema_drift():
    now = datetime(2026, 11, 28, tzinfo=timezone.utc)
    provenance = EvidenceProvenance(
        origin=EvidenceOrigin.ENGINEERING_FIXTURE,
        source_system="regression-test", collected_at=now,
    )
    with pytest.raises(ValidationError):
        CalibrationSnapshot(
            snapshot_id="schema-drift", backend_name="fixture", property_name="T1",
            resource_id="qubit:2", value=30.0, snapshot_timestamp=now,
            retrieved_at=now, provenance=provenance, invented_healthy=True,
        )
