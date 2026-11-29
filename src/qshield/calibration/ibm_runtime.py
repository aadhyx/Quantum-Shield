"""IBMBackend calibration adapter for the Phase 3 normalized snapshot collector.

The adapter accepts an already-authenticated IBM Runtime backend object and converts its
public ``properties()`` result to Q-SHIELD's explicit JSON interchange contract. It does not
create a service, authenticate, or access credentials.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _as_utc_iso(value: Any, *, field: str) -> str | None:
    if value is None:
        return None
    parsed = value
    if isinstance(parsed, str):
        parsed = datetime.fromisoformat(parsed.replace("Z", "+00:00"))
    if not isinstance(parsed, datetime):
        raise TypeError(f"{field} must be a datetime, ISO timestamp, or None")
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return parsed.astimezone(timezone.utc).isoformat()


def _json_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return _as_utc_iso(value, field="provider timestamp")
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (tuple, list)):
        return [_json_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _json_value(item) for key, item in value.items()}
    return str(value)


def _parameter_record(parameter: Any) -> dict[str, Any]:
    return {
        "name": str(getattr(parameter, "name", "unknown")),
        "value": _json_value(getattr(parameter, "value", None)),
        "unit": getattr(parameter, "unit", None),
        "date": _as_utc_iso(getattr(parameter, "date", None), field="property date"),
    }


def _numeric_value(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if result == result and abs(result) != float("inf") else None


class IBMBackendCalibrationAdapter:
    """Fetch one IBM backend-properties snapshot as normalized Q-SHIELD input.

    `backend.properties(refresh=...)` is invoked only when `fetch_calibration` is called.
    Each qubit/gate/general property retains its provider measurement timestamp when exposed.
    Missing/unparseable numeric values remain NOT_EXPOSED; the raw serialized provider
    structures are retained in the payload for audit rather than being replaced with zero.
    """

    def __init__(self, backend: Any, *, refresh: bool = True) -> None:
        self.backend = backend
        self.refresh = refresh
        name = getattr(backend, "name", None)
        if callable(name):
            name = name()
        if not name:
            raise ValueError("backend must expose a non-empty name")
        self.backend_name = str(name)

    def fetch_calibration(self) -> dict[str, Any]:
        properties_method = getattr(self.backend, "properties", None)
        if not callable(properties_method):
            raise TypeError("backend must expose properties(refresh=...) for calibration retrieval")
        backend_properties = properties_method(refresh=self.refresh)
        retrieved_at = datetime.now(timezone.utc)
        backend_version = getattr(self.backend, "backend_version", None)
        updated_raw = getattr(backend_properties, "last_update_date", None)
        updated_at = _as_utc_iso(updated_raw, field="last_update_date")
        snapshot_timestamp = updated_at or retrieved_at.isoformat()

        normalized: list[dict[str, Any]] = []
        raw_qubits: list[list[dict[str, Any]]] = []
        raw_gates: list[dict[str, Any]] = []
        raw_general: list[dict[str, Any]] = []

        if backend_properties is not None:
            for qubit_index, parameters in enumerate(getattr(backend_properties, "qubits", ()) or ()):
                parameter_rows = [_parameter_record(param) for param in (parameters or ())]
                raw_qubits.append(parameter_rows)
                for row in parameter_rows:
                    numeric = _numeric_value(row["value"])
                    normalized.append({
                        "property_name": row["name"],
                        "resource_id": f"qubit:{qubit_index}",
                        "value": numeric,
                        "unit": row["unit"],
                        "property_timestamp": row["date"],
                        "missing_status": "OBSERVED" if numeric is not None else "NOT_EXPOSED",
                    })

            for gate_properties in getattr(backend_properties, "gates", ()) or ():
                gate_name = str(getattr(gate_properties, "gate", "unknown"))
                qubits = tuple(int(q) for q in (getattr(gate_properties, "qubits", ()) or ()))
                raw_parameters = [_parameter_record(param) for param in
                                  (getattr(gate_properties, "parameters", ()) or ())]
                raw_gates.append({
                    "gate": gate_name,
                    "name": str(getattr(gate_properties, "name", "")),
                    "qubits": list(qubits),
                    "parameters": raw_parameters,
                })
                if len(qubits) == 2:
                    resource_id = f"edge:{min(qubits)}-{max(qubits)}"
                elif len(qubits) == 1:
                    resource_id = f"qubit:{qubits[0]}"
                else:
                    resource_id = "backend"
                for row in raw_parameters:
                    numeric = _numeric_value(row["value"])
                    normalized.append({
                        "property_name": f"{row['name']}:{gate_name}",
                        "resource_id": resource_id,
                        "value": numeric,
                        "unit": row["unit"],
                        "property_timestamp": row["date"],
                        "missing_status": "OBSERVED" if numeric is not None else "NOT_EXPOSED",
                    })

            for parameter in (getattr(backend_properties, "general", ()) or ()):
                row = _parameter_record(parameter)
                raw_general.append(row)
                numeric = _numeric_value(row["value"])
                normalized.append({
                    "property_name": row["name"],
                    "resource_id": "backend",
                    "value": numeric,
                    "unit": row["unit"],
                    "property_timestamp": row["date"],
                    "missing_status": "OBSERVED" if numeric is not None else "NOT_EXPOSED",
                })

        coupling_map = getattr(self.backend, "coupling_map", None)
        coupling_edges = None
        if coupling_map is not None:
            get_edges = getattr(coupling_map, "get_edges", None)
            if callable(get_edges):
                coupling_edges = [list(map(int, edge)) for edge in get_edges()]

        return {
            "source_system": "qiskit-ibm-runtime-backend-properties",
            "backend_name": self.backend_name,
            "backend_version": str(backend_version) if backend_version is not None else None,
            "snapshot_timestamp": snapshot_timestamp,
            "backend_updated_at": updated_at,
            "retrieved_at": retrieved_at.isoformat(),
            "snapshot_id": None,
            "backend_properties_available": backend_properties is not None,
            "backend_metadata": {
                "num_qubits": getattr(self.backend, "num_qubits", None),
                "operation_names": sorted(str(x) for x in
                                            (getattr(self.backend, "operation_names", ()) or ())),
                "coupling_edges": coupling_edges,
            },
            "raw_provider_properties": {
                "qubits": raw_qubits,
                "gates": raw_gates,
                "general": raw_general,
            },
            "properties": normalized,
        }
