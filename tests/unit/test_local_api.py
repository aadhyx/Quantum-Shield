"""Tests for the loopback API that powers the integrated frontend."""
from __future__ import annotations

import json
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from qshield.api.server import EvidenceService, create_server


ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "examples" / "qshield_analytic_toy_seed20261129_evidence.json"


@pytest.fixture()
def api():
    static_dir = ROOT / "frontend" / "dist"
    service = EvidenceService(SAMPLE)
    server: ThreadingHTTPServer = create_server(static_dir, service, port=0)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    try:
        yield f"http://{host}:{port}", service
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def get_json(base: str, path: str) -> tuple[int, dict]:
    with urlopen(f"{base}{path}") as response:
        return response.status, json.loads(response.read())


def test_health_and_overview_report_local_backend_and_validated_sample(api):
    base, _ = api
    status, health = get_json(base, "/api/v1/health")
    assert status == 200
    assert health["status"] == "ok"
    assert health["backend"] == "qshield-python"

    status, overview = get_json(base, "/api/v1/overview")
    assert status == 200
    assert overview["backend_connected"] is True
    assert overview["evidence_loaded"] is True
    assert overview["schema_validated"] is True
    assert overview["evidence_class"] == "SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL"
    assert overview["section_count"] == 5


def test_collections_are_derived_from_the_active_report_without_fabrication(api):
    base, _ = api
    _, risk = get_json(base, "/api/v1/risk-assessments")
    _, diagnostics = get_json(base, "/api/v1/diagnostics")
    _, workloads = get_json(base, "/api/v1/workloads")

    assert risk["source"] == "python-api"
    assert len(risk["records"]) == 1
    assert risk["records"][0]["section"] == "risk_assessment"
    assert risk["records"][0]["provenance"] == "SIMULATED"
    assert "H1" in risk["records"][0]["value"]
    assert diagnostics["records"]
    assert all("provenance" in item for item in diagnostics["records"])
    # The published toy report does not supply a workload_record; no value is invented.
    assert workloads["records"] == []
    assert "does not supply" in workloads["message"]


def test_upload_validates_canonical_schema_and_sanitizes_filename(api):
    base, _ = api
    payload = SAMPLE.read_bytes()
    request = Request(
        f"{base}/api/v1/evidence/current",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-QShield-Filename": "%2e%2e%2Fcustom-report.json",
        },
        method="POST",
    )
    with urlopen(request) as response:
        result = json.loads(response.read())
    assert result["schema_validated"] is True
    assert result["file_name"] == "custom-report.json"
    assert result["report"]["evidence_class"] == "SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL"


def test_schema_invalid_upload_is_rejected_and_active_report_is_preserved(api):
    base, _ = api
    payload = json.loads(SAMPLE.read_text(encoding="utf-8"))
    payload["unexpected_field"] = "must be rejected"
    request = Request(
        f"{base}/api/v1/evidence/current",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with pytest.raises(HTTPError) as exc_info:
        urlopen(request)
    assert exc_info.value.code == 422
    body = json.loads(exc_info.value.read())
    assert body["error"]["code"] == "SCHEMA_VALIDATION_FAILED"

    _, current = get_json(base, "/api/v1/evidence/current")
    assert current["available"] is True
    assert current["report"]["evidence_class"] == "SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL"


def test_backend_exports_use_canonical_evidence_report_serializers(api):
    base, _ = api
    with urlopen(f"{base}/api/v1/evidence/current/export.json") as response:
        report = json.loads(response.read())
        assert response.headers["Content-Disposition"].endswith('"qshield_evidence_report.json"')
    with urlopen(f"{base}/api/v1/evidence/current/export.csv") as response:
        csv_text = response.read().decode()
    assert report["evidence_class"] == "SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL"
    assert "evidence_class," in csv_text
    assert "section_provenance," in csv_text
