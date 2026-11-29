"""Headless dashboard contract tests; these do not substitute for Streamlit runtime tests."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from dashboard.app import main, parse_evidence_report


def _report_payload() -> bytes:
    return json.dumps(
        {
            "generated_at": "2026-11-29T12:00:00+00:00",
            "evidence_class": "MIXED_SYNTHETIC_DERIVED",
            "section_provenance": {
                "aggregate_quality": "SIMULATED",
                "temporal_stability": "DERIVED",
                "workload_record": "RECORDED_EXTERNAL",
                "risk_assessment": "PREDICTED",
            },
            "aggregate_quality": {"tvd": 0.03, "shots": 4096},
            "temporal_stability": {"blocks": 4, "drift_detected": False},
            "workload_record": {"workload_id": "fixture-w1"},
            "risk_assessment": {"p_bad": 0.12},
            "caveats": ["Synthetic fixture; not hardware evidence."],
        }
    ).encode("utf-8")


class _Tab:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False


class _FakeStreamlit:
    def __init__(self, upload: bytes | None):
        self.upload = upload
        self.tab_labels: list[str] = []
        self.captions: list[str] = []
        self.errors: list[str] = []
        self.infos: list[str] = []
        self.json_values: list[object] = []
        self.downloads: list[dict[str, object]] = []
        self.page_config = None

    def set_page_config(self, **kwargs):
        self.page_config = kwargs

    def title(self, *args, **kwargs):
        pass

    def caption(self, value, *args, **kwargs):
        self.captions.append(str(value))

    def file_uploader(self, *args, **kwargs):
        if self.upload is None:
            return None
        payload = self.upload
        return SimpleNamespace(getvalue=lambda: payload)

    def info(self, value, *args, **kwargs):
        self.infos.append(str(value))

    def error(self, value, *args, **kwargs):
        self.errors.append(str(value))

    def tabs(self, labels):
        self.tab_labels = list(labels)
        return [_Tab() for _ in labels]

    def subheader(self, *args, **kwargs):
        pass

    def metric(self, *args, **kwargs):
        pass

    def write(self, *args, **kwargs):
        pass

    def json(self, value, *args, **kwargs):
        self.json_values.append(value)

    def download_button(self, label, data, **kwargs):
        self.downloads.append({"label": label, "data": data, **kwargs})
        return True


def test_dashboard_evidence_contract_keeps_provenance_and_quality_axes_separate():
    report = parse_evidence_report(_report_payload())
    data = report.model_dump(mode="json")

    assert data["aggregate_quality"] == {"tvd": 0.03, "shots": 4096}
    assert data["temporal_stability"] == {"blocks": 4, "drift_detected": False}
    assert data["section_provenance"]["aggregate_quality"] == "SIMULATED"
    assert data["section_provenance"]["temporal_stability"] == "DERIVED"


def test_dashboard_rejects_non_json_and_invalid_provenance():
    with pytest.raises(ValueError, match="Invalid JSON"):
        parse_evidence_report(b"not-json")
    invalid = json.loads(_report_payload())
    invalid["section_provenance"]["aggregate_quality"] = "GUESSED"
    with pytest.raises(ValueError, match="does not match the schema"):
        parse_evidence_report(json.dumps(invalid).encode("utf-8"))


def test_dashboard_six_sections_and_json_csv_exports(monkeypatch):
    fake = _FakeStreamlit(_report_payload())
    monkeypatch.setitem(sys.modules, "streamlit", fake)

    main()

    assert fake.tab_labels == [
        "Overview", "Workload Mapping", "Calibration Intelligence", "Risk Intelligence",
        "Diagnostic Centre", "Evidence Report",
    ]
    assert any("Evidence provenance: SIMULATED" in item for item in fake.captions)
    assert any("Evidence provenance: DERIVED" in item for item in fake.captions)
    assert len(fake.downloads) == 2
    json_export = next(item for item in fake.downloads if item["label"] == "Export JSON")
    csv_export = next(item for item in fake.downloads if item["label"] == "Export CSV")
    assert json.loads(json_export["data"])["evidence_class"] == "MIXED_SYNTHETIC_DERIVED"
    csv_rows = list(csv.reader(io.StringIO(str(csv_export["data"]))))
    assert csv_rows[0] == ["field", "value"]
    assert {row[0] for row in csv_rows[1:]} >= {"aggregate_quality", "temporal_stability", "section_provenance"}


def test_dashboard_invalid_upload_stops_before_rendering_tabs(monkeypatch):
    fake = _FakeStreamlit(b"{broken")
    monkeypatch.setitem(sys.modules, "streamlit", fake)

    main()

    assert fake.errors and "Invalid JSON" in fake.errors[0]
    assert fake.tab_labels == []
    assert fake.downloads == []


def test_dashboard_without_upload_is_read_only_and_shows_empty_state(monkeypatch):
    fake = _FakeStreamlit(None)
    monkeypatch.setitem(sys.modules, "streamlit", fake)

    main()

    assert fake.infos
    assert len(fake.tab_labels) == 6
    assert fake.downloads == []


def test_published_sample_is_valid_and_does_not_invent_missing_evidence():
    root = Path(__file__).resolve().parents[2]
    sample = root / "examples" / "qshield_analytic_toy_seed20261129_evidence.json"
    report = parse_evidence_report(sample.read_bytes())

    assert report.evidence_class == "SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL"
    assert report.section_provenance["risk_assessment"] == "SIMULATED"
    assert report.aggregate_quality is None
    assert report.temporal_stability is None
    assert any("not Qiskit/Aer" in caveat for caveat in report.caveats)
