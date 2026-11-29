from datetime import datetime, timezone

import pytest

from qshield.contracts import EvidenceProvenance
from qshield.contracts.models import EvidenceOrigin


@pytest.fixture
def now():
    return datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def provenance(now):
    return EvidenceProvenance(
        origin=EvidenceOrigin.ENGINEERING_FIXTURE,
        source_system="qshield-phase1-tests",
        source_record_id="fixture-001",
        collected_at=now,
    )
