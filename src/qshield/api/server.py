"""Same-origin local API and static frontend server for Q-SHIELD.

The API is intentionally read-only with respect to research execution. It accepts
EvidenceReport JSON for schema validation and keeps the active report in memory;
it never launches experiments, submits QPU jobs, or writes uploaded reports to disk.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import RLock
from typing import Any
from urllib.parse import unquote, urlsplit

from pydantic import ValidationError

from qshield.reporting.evidence import EvidenceReport
from qshield.version import __version__

API_VERSION = "v1"
MAX_REPORT_BYTES = 5 * 1024 * 1024
DEFAULT_SAMPLE_RELATIVE = Path("examples/qshield_analytic_toy_seed20261129_evidence.json")


class EvidenceService:
    """Thread-safe in-memory holder for one schema-validated evidence report."""

    def __init__(self, sample_path: Path | None = None) -> None:
        self._lock = RLock()
        self._report: EvidenceReport | None = None
        self._file_name: str | None = None
        self._loaded_at: str | None = None
        self._sample_path = Path(sample_path) if sample_path is not None else None
        if self._sample_path is not None and self._sample_path.is_file():
            self.load_report(self._sample_path.read_bytes(), self._sample_path.name)

    @property
    def connected(self) -> bool:
        return True

    def load_report(self, payload: bytes, file_name: str) -> dict[str, Any]:
        if not isinstance(payload, bytes):
            raise TypeError("Evidence payload must be bytes.")
        if len(payload) > MAX_REPORT_BYTES:
            raise ValueError("Evidence report exceeds the 5 MB limit.")
        try:
            report = EvidenceReport.model_validate_json(payload)
        except ValidationError as exc:
            raise ValueError(f"Evidence report does not match the Q-SHIELD schema: {exc}") from exc
        safe_name = Path(unquote(str(file_name).replace("\\", "/"))).name.strip()
        if not safe_name or safe_name in {".", ".."}:
            safe_name = "evidence-report.json"
        loaded_at = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self._report = report
            self._file_name = safe_name
            self._loaded_at = loaded_at
        return self.current()

    def load_bundled_sample(self) -> dict[str, Any]:
        if self._sample_path is None or not self._sample_path.is_file():
            raise FileNotFoundError("The bundled analytic-toy evidence report is not available.")
        return self.load_report(self._sample_path.read_bytes(), self._sample_path.name)

    def current(self) -> dict[str, Any]:
        with self._lock:
            report = self._report
            file_name = self._file_name
            loaded_at = self._loaded_at
        if report is None:
            return {
                "api_version": API_VERSION,
                "available": False,
                "schema_validated": False,
                "file_name": None,
                "loaded_at": None,
                "report": None,
            }
        return {
            "api_version": API_VERSION,
            "available": True,
            "schema_validated": True,
            "file_name": file_name,
            "loaded_at": loaded_at,
            "report": report.model_dump(mode="json"),
        }

    def overview(self) -> dict[str, Any]:
        current = self.current()
        report = current["report"]
        return {
            "api_version": API_VERSION,
            "backend_connected": self.connected,
            "backend_version": __version__,
            "evidence_loaded": report is not None,
            "file_name": current["file_name"],
            "evidence_class": report.get("evidence_class") if report else None,
            "schema_validated": bool(current["schema_validated"]),
            "report_version": report.get("report_version") if report else None,
            "generated_at": report.get("generated_at") if report else None,
            "section_count": sum(
                report.get(key) not in (None, [], {})
                for key in (
                    "workload_record", "calibration_evidence", "feature_vector",
                    "risk_assessment", "qualifications", "decision", "diagnostic_result",
                    "aggregate_quality", "temporal_stability", "execution_stationarity", "cost_vector",
                )
            ) if report else 0,
        }

    def collection(self, section: str) -> dict[str, Any]:
        current = self.current()
        report = current["report"]
        records: list[Any] = []
        if report is not None:
            if section == "diagnostics":
                for key in ("qualifications", "decision", "diagnostic_result"):
                    value = report.get(key)
                    if value not in (None, [], {}):
                        records.append({
                            "section": key,
                            "provenance": report.get("section_provenance", {}).get(key, "NOT_SPECIFIED"),
                            "value": value,
                        })
            else:
                key = {
                    "workloads": "workload_record",
                    "calibrations": "calibration_evidence",
                    "risk-assessments": "risk_assessment",
                    "evidence-reports": None,
                }[section]
                if key is None:
                    records = [{
                        "file_name": current["file_name"],
                        "loaded_at": current["loaded_at"],
                        "report_version": report.get("report_version"),
                        "evidence_class": report.get("evidence_class"),
                        "generated_at": report.get("generated_at"),
                        "section_provenance": report.get("section_provenance", {}),
                    }]
                else:
                    value = report.get(key)
                    if value not in (None, [], {}):
                        provenance = report.get("section_provenance", {}).get(key, "NOT_SPECIFIED")
                        values = value if isinstance(value, list) else [value]
                        records = [
                            {"section": key, "provenance": provenance, "value": item}
                            for item in values
                        ]
        if report is None:
            message = "Local Q-SHIELD API is connected; load a schema-valid evidence report to populate this section."
        elif records:
            message = f"Read from schema-validated report {current['file_name']}; provenance is retained in the record."
        else:
            message = f"The schema-validated report {current['file_name']} does not supply this section. No values were inferred."
        return {
            "api_version": API_VERSION,
            "records": records,
            "available": self.connected,
            "source": "python-api",
            "message": message,
        }

    def export_json(self) -> str:
        with self._lock:
            report = self._report
        if report is None:
            raise LookupError("No evidence report is loaded.")
        return report.to_json()

    def export_csv(self) -> str:
        with self._lock:
            report = self._report
        if report is None:
            raise LookupError("No evidence report is loaded.")
        return report.to_csv()


def create_server(
    static_dir: Path,
    service: EvidenceService,
    host: str = "127.0.0.1",
    port: int = 4173,
) -> ThreadingHTTPServer:
    """Create the local same-origin API + static-file server."""
    static_root = Path(static_dir).resolve()
    if not (static_root / "index.html").is_file():
        raise FileNotFoundError(f"Frontend build was not found at {static_root}; run npm run build in frontend/.")

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, directory=str(static_root), **kwargs)

        def _json(self, status: int, value: dict[str, Any]) -> None:
            body = json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _error(self, status: int, code: str, message: str) -> None:
            self._json(status, {"api_version": API_VERSION, "error": {"code": code, "message": message}})

        def do_GET(self) -> None:  # noqa: N802 - stdlib handler interface
            path = urlsplit(self.path).path
            if path == "/api/v1/health":
                self._json(200, {
                    "api_version": API_VERSION,
                    "status": "ok",
                    "backend": "qshield-python",
                    "backend_version": __version__,
                })
                return
            if path == "/api/v1/overview":
                self._json(200, service.overview())
                return
            if path == "/api/v1/evidence/current":
                self._json(200, service.current())
                return
            if path == "/api/v1/evidence/current/export.json":
                try:
                    body = service.export_json().encode("utf-8")
                except LookupError as exc:
                    self._error(404, "REPORT_NOT_FOUND", str(exc))
                    return
                self._download(body, "application/json; charset=utf-8", "qshield_evidence_report.json")
                return
            if path == "/api/v1/evidence/current/export.csv":
                try:
                    body = service.export_csv().encode("utf-8")
                except LookupError as exc:
                    self._error(404, "REPORT_NOT_FOUND", str(exc))
                    return
                self._download(body, "text/csv; charset=utf-8", "qshield_evidence_report.csv")
                return
            collection_paths = {
                "/api/v1/workloads": "workloads",
                "/api/v1/calibrations": "calibrations",
                "/api/v1/risk-assessments": "risk-assessments",
                "/api/v1/diagnostics": "diagnostics",
                "/api/v1/evidence-reports": "evidence-reports",
            }
            if path in collection_paths:
                self._json(200, service.collection(collection_paths[path]))
                return
            if path.startswith("/api/"):
                self._error(404, "NOT_FOUND", "The requested Q-SHIELD API route does not exist.")
                return
            super().do_GET()

        def do_POST(self) -> None:  # noqa: N802 - stdlib handler interface
            path = urlsplit(self.path).path
            if path == "/api/v1/evidence/sample":
                try:
                    self._json(200, service.load_bundled_sample())
                except FileNotFoundError as exc:
                    self._error(404, "SAMPLE_NOT_FOUND", str(exc))
                except ValueError as exc:
                    self._error(422, "SAMPLE_INVALID", str(exc))
                return
            if path != "/api/v1/evidence/current":
                self._error(404, "NOT_FOUND", "The requested Q-SHIELD API route does not exist.")
                return
            content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if content_type != "application/json":
                self._error(415, "UNSUPPORTED_MEDIA_TYPE", "Send an EvidenceReport as application/json.")
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._error(400, "INVALID_CONTENT_LENGTH", "Content-Length must be a valid integer.")
                return
            if length <= 0:
                self._error(400, "EMPTY_BODY", "The evidence report body is empty.")
                return
            if length > MAX_REPORT_BYTES:
                self._error(413, "REPORT_TOO_LARGE", "Evidence report exceeds the 5 MB limit.")
                return
            payload = self.rfile.read(length)
            file_name = self.headers.get("X-QShield-Filename", "evidence-report.json")
            try:
                current = service.load_report(payload, file_name)
            except ValueError as exc:
                self._error(422, "SCHEMA_VALIDATION_FAILED", str(exc))
                return
            self._json(200, current)

        def _download(self, body: bytes, content_type: str, filename: str) -> None:
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: Any) -> None:
            # Keep local terminal output concise while retaining request visibility.
            print(f"[qshield-api] {self.address_string()} {format % args}")

    class LocalThreadingHTTPServer(ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = True

    return LocalThreadingHTTPServer((host, port), Handler)


def serve(static_dir: Path, sample_path: Path, host: str = "127.0.0.1", port: int = 4173) -> None:
    server = create_server(static_dir, EvidenceService(sample_path), host=host, port=port)
    actual_host, actual_port = server.server_address[:2]
    print(f"Q-SHIELD local interface: http://{actual_host}:{actual_port}")
    print("API bound to loopback; uploaded EvidenceReport documents remain in memory only.")
    print("No experiment execution or quantum hardware jobs are exposed by this interface.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Q-SHIELD local interface...")
    finally:
        server.server_close()
