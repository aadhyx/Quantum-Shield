"""Optional six-section Streamlit evidence dashboard; no live QPU calls are made.

The dashboard is deliberately read-only. It accepts only an archived Q-SHIELD
EvidenceReport JSON document and never creates measurements, submits jobs, or
infers a missing evidence field.
"""
from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError


def parse_evidence_report(payload: bytes):
    """Parse and validate an uploaded report without importing Streamlit."""
    from qshield.reporting.evidence import EvidenceReport

    try:
        decoded = payload.decode("utf-8")
    except (AttributeError, UnicodeDecodeError) as exc:
        raise ValueError("Evidence report must be UTF-8 encoded JSON.") from exc
    try:
        raw = json.loads(decoded)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc.msg} (line {exc.lineno}, column {exc.colno}).") from exc
    if not isinstance(raw, dict):
        raise ValueError("Evidence report root must be a JSON object.")
    try:
        return EvidenceReport.model_validate(raw)
    except ValidationError as exc:
        raise ValueError(f"Evidence report does not match the schema: {exc}") from exc


def _show_section(st: Any, data: dict[str, Any], provenance: dict[str, str], key: str,
                  title: str) -> None:
    st.subheader(title)
    source_class = provenance.get(key, "NOT_SPECIFIED")
    st.caption(f"Evidence provenance: {source_class}")
    value = data.get(key)
    st.json(value if value is not None else {"status": "not supplied"})


def main() -> None:
    try:
        import streamlit as st
    except ImportError as exc:
        raise SystemExit(
            "Dashboard requires the optional dashboard extra. "
            "Install it with: python -m pip install -e '.[dashboard]'"
        ) from exc

    from qshield.reporting.evidence import EvidenceReport

    st.set_page_config(page_title="Q-SHIELD 2.1", page_icon="🛡️", layout="wide")
    st.title("Q-SHIELD 2.1")
    st.caption("Workload-aware selective verification · Evidence dashboard · Ascendants")
    uploaded = st.file_uploader("Load a Q-SHIELD evidence report (JSON)", type=["json"])

    report: EvidenceReport | None = None
    if uploaded is None:
        st.info(
            "Upload an archived evidence report to inspect it. The dashboard does not "
            "generate measurements or call a provider."
        )
    else:
        try:
            report = parse_evidence_report(uploaded.getvalue())
        except ValueError as exc:
            st.error(str(exc))
            return

    tabs = st.tabs([
        "Overview", "Workload Mapping", "Calibration Intelligence", "Risk Intelligence",
        "Diagnostic Centre", "Evidence Report",
    ])
    data = report.model_dump(mode="json") if report else {}
    provenance = data.get("section_provenance", {})

    with tabs[0]:
        st.subheader("Evidence overview")
        if report:
            st.metric("Evidence class", report.evidence_class)
            st.write("Generated", report.generated_at.isoformat())
            st.write("Caveats", list(report.caveats))
            st.subheader("Aggregate distribution quality")
            st.caption(
                "This describes output quality over the evaluated sample; it is not a temporal-stability claim."
            )
            st.caption(f"Evidence provenance: {provenance.get('aggregate_quality', 'NOT_SPECIFIED')}")
            st.json(data.get("aggregate_quality") or {"status": "not supplied"})
            st.subheader("Temporal stability")
            st.caption(
                "This describes variation across execution blocks/windows; it is distinct from aggregate quality."
            )
            stability = data.get("temporal_stability") or data.get("execution_stationarity")
            st.caption(
                "Evidence provenance: "
                f"{provenance.get('temporal_stability', provenance.get('execution_stationarity', 'NOT_SPECIFIED'))}"
            )
            st.json(stability or {"status": "not supplied"})
        else:
            st.caption("No report loaded.")

    with tabs[1]:
        _show_section(st, data, provenance, "workload_record", "Workload mapping")
        _show_section(st, data, provenance, "feature_vector", "Extracted feature vector")

    with tabs[2]:
        _show_section(st, data, provenance, "calibration_evidence", "Calibration intelligence")

    with tabs[3]:
        _show_section(st, data, provenance, "risk_assessment", "Risk intelligence")

    with tabs[4]:
        st.subheader("Diagnostic centre")
        for key, title in (
            ("qualifications", "Diagnostic qualifications"),
            ("decision", "Policy decision"),
            ("diagnostic_result", "Diagnostic result"),
        ):
            source_class = provenance.get(key, "NOT_SPECIFIED")
            st.caption(f"{title} provenance: {source_class}")
            st.json(data.get(key) or {"status": "not supplied"})

    with tabs[5]:
        st.subheader("Evidence report")
        if report:
            st.json(data)
            st.download_button(
                "Export JSON", report.to_json(), file_name="qshield_evidence_report.json",
                mime="application/json",
            )
            st.download_button(
                "Export CSV", report.to_csv(), file_name="qshield_evidence_report.csv",
                mime="text/csv",
            )
        else:
            st.caption("Load a report to enable exports.")


if __name__ == "__main__":
    main()
