"""Workload features derived from the transpiled WorkloadRecord contract."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
from math import comb
from typing import Any

from qshield.contracts.models import WorkloadRecord
from qshield.features.schema import FeatureValue, observed_feature, unavailable_feature


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("prediction and workload timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def extract_workload_features(
    workload: WorkloadRecord, prediction_time: datetime
) -> tuple[FeatureValue, ...]:
    """Extract structure from physical/transpiled operations, never source-only indices."""
    prediction_time = _utc(prediction_time)
    event_time = _utc(workload.created_at)
    available_at = _utc(workload.provenance.collected_at)
    if event_time > prediction_time or available_at > prediction_time:
        raise ValueError("workload record was not fully available at prediction_time")

    refs = (
        f"workload:{workload.workload_id}",
        workload.source_circuit_ref,
        workload.transpiled_circuit_ref,
    )
    atoms: list[FeatureValue] = []

    def add(name: str, value: Any, data_type: str, unit: str | None = None) -> None:
        atoms.append(observed_feature(
            f"workload.{name}", "workload", value, data_type, unit=unit,
            source_refs=refs, event_timestamp=event_time, information_available_at=available_at,
        ))

    def missing(name: str, data_type: str, reason: str, status: str = "MISSING") -> None:
        atoms.append(unavailable_feature(
            f"workload.{name}", "workload", data_type, reason, status=status,
            source_refs=refs, event_timestamp=event_time, information_available_at=available_at,
        ))

    add("backend_name", workload.backend_name, "string")
    if workload.backend_version is not None:
        add("backend_version", workload.backend_version, "string")
    else:
        missing("backend_version", "string", "backend version was not recorded")
    if workload.target_fingerprint is not None:
        add("target_fingerprint", workload.target_fingerprint, "string")
    else:
        missing("target_fingerprint", "string", "target fingerprint is not exposed by WorkloadRecord")
    add("instruction_set", list(workload.instruction_set), "string_list")
    add("physical_qubits", list(workload.physical_qubits), "integer_list")
    add("physical_qubit_count", len(workload.physical_qubits), "integer", "qubits")
    add("depth", workload.depth, "integer", "layers")
    add("two_qubit_depth", workload.two_qubit_depth, "integer", "layers")
    add("two_qubit_gate_count", workload.two_qubit_gate_count, "integer", "gates")

    if workload.layout:
        # Phase 2's final virtual->physical mapping is stored as ordered pairs in this contract.
        add("physical_layout_virtual_to_physical", [list(pair) for pair in workload.layout], "json")
        add("mapped_virtual_qubit_count", len(workload.layout), "integer", "qubits")
    else:
        missing("physical_layout_virtual_to_physical", "json", "transpiler layout was not exposed")
        missing("mapped_virtual_qubit_count", "integer", "transpiler layout was not exposed")
    missing(
        "logical_qubit_count", "integer",
        "WorkloadRecord does not independently store the source logical-qubit count; do not infer it from used physical operands",
        status="UNSUPPORTED",
    )

    edges = [
        {"qubit_a": edge.qubit_a, "qubit_b": edge.qubit_b, "occurrences": edge.occurrences}
        for edge in workload.edges
    ]
    add("interaction_edges", edges, "json")
    add("interaction_edge_count", len(workload.edges), "integer", "edges")
    if workload.edges:
        occurrences = [edge.occurrences for edge in workload.edges]
        add("edge_reuse_mean", sum(occurrences) / len(occurrences), "float", "uses per edge")
        add("edge_reuse_max", max(occurrences), "integer", "uses")
        add("edge_reuse_fraction_repeated", sum(count > 1 for count in occurrences) / len(occurrences), "float", "fraction")
    elif workload.two_qubit_gate_count == 0:
        add("edge_reuse_mean", 0.0, "float", "uses per edge")
        add("edge_reuse_max", 0, "integer", "uses")
        add("edge_reuse_fraction_repeated", 0.0, "float", "fraction")
    else:
        missing("edge_reuse_mean", "float", "edge-use records unavailable")
        missing("edge_reuse_max", "integer", "edge-use records unavailable")
        missing("edge_reuse_fraction_repeated", "float", "edge-use records unavailable")

    if len(workload.physical_qubits) >= 2:
        possible = comb(len(workload.physical_qubits), 2)
        add("used_edge_density", len(workload.edges) / possible, "float", "fraction of pairs")
    else:
        missing("used_edge_density", "float", "fewer than two used physical qubits")

    operations = workload.ordered_operations
    if operations:
        counts = Counter(op.instruction for op in operations)
        for instruction, count in sorted(counts.items()):
            add(f"gate_count.{instruction}", count, "integer", "gates")
        add("operation_count", len(operations), "integer", "instructions")
        if len(operations) > 0:
            add("two_qubit_gate_fraction", workload.two_qubit_gate_count / len(operations), "float", "fraction")
        add(
            "ordered_operations",
            [
                {
                    "operation_index": op.operation_index,
                    "instruction": op.instruction,
                    "physical_qubits": list(op.physical_qubits),
                    "parameters": list(op.parameters),
                }
                for op in operations
            ],
            "json",
        )
        indices = [op.operation_index for op in operations]
        if indices != sorted(indices) or len(indices) != len(set(indices)):
            raise ValueError("WorkloadRecord ordered_operations must have unique increasing operation_index values")
    else:
        missing("operation_count", "integer", "ordered transpiled operations were not retained")
        missing("two_qubit_gate_fraction", "float", "operation denominator unavailable")
        missing("ordered_operations", "json", "ordered transpiled operations were not retained")
        for instruction in workload.instruction_set:
            missing(f"gate_count.{instruction}", "integer", "per-instruction operations were not retained")

    # No layer assignment exists in WorkloadRecord; exact parallelism cannot be recovered from order alone.
    missing("parallelism", "float", "no operation-to-layer schedule is stored in WorkloadRecord", status="UNSUPPORTED")
    missing("two_qubit_parallelism", "float", "no two-qubit layer assignment is stored", status="UNSUPPORTED")

    add("measurement_count", len(workload.measurement_map), "integer", "measurements")
    add("measurement_map_physical_qubit_to_classical_bit", [list(pair) for pair in workload.measurement_map], "json")
    add("measured_physical_qubit_count", len({q for q, _ in workload.measurement_map}), "integer", "qubits")
    add("mapped_classical_bit_count", len({c for _, c in workload.measurement_map}), "integer", "bits")
    # Preserve list order exactly; repeated entries can carry semantics in malformed/provider-specific maps.
    add("measurement_order_preserved", True, "boolean")

    if workload.scheduled_duration_seconds is not None:
        add("scheduled_duration_seconds", workload.scheduled_duration_seconds, "float", "seconds")
    else:
        missing("scheduled_duration_seconds", "float", "backend schedule duration was not exposed")
    add("transpiler_seed", workload.transpiler_seed, "integer") if workload.transpiler_seed is not None else missing(
        "transpiler_seed", "integer", "transpiler seed was not recorded"
    )
    if workload.transpiler_settings_ref:
        add("transpiler_settings_ref", workload.transpiler_settings_ref, "string")
    else:
        missing("transpiler_settings_ref", "string", "transpiler settings reference was not recorded")

    return tuple(atoms)


def workload_record_from_snapshot(
    snapshot: Any,
    *,
    created_at: datetime,
    provenance: Any,
    target_fingerprint: str | None = None,
) -> WorkloadRecord:
    """Adapt Phase 2 WorkloadSnapshot into the shared WorkloadRecord contract.

    This adapter accepts the snapshot's documented dataclass shape without importing Qiskit.
    Only a final transpiler layout is promoted to `WorkloadRecord.layout`; an initial layout
    is not silently relabelled as the final physical mapping.
    """
    required = (
        "workload_id", "source_circuit_sha256", "transpiled_circuit_sha256", "backend_name",
        "physical_qubits", "edges", "ordered_operations", "depth", "two_qubit_depth",
        "operation_counts", "measurement_map", "target_instructions", "transpiler_seed",
    )
    absent = [name for name in required if not hasattr(snapshot, name)]
    if absent:
        raise TypeError(f"unsupported WorkloadSnapshot shape; missing attributes: {absent}")

    from qshield.contracts.models import EdgeUse, OperationRecord

    layout_obj = getattr(snapshot, "layout", {}) or {}
    final_layout = layout_obj.get("final") if isinstance(layout_obj, dict) else None
    layout = tuple((int(pair[0]), int(pair[1])) for pair in (final_layout or ()))
    # The legacy contract requires a non-empty qubit operand. Validate before constructing
    # records so even a transient placeholder qubit is never fabricated.
    for index, op in enumerate(snapshot.ordered_operations):
        if not op.get("physical_qargs"):
            raise ValueError(f"operation {index} has no physical qargs and cannot map to OperationRecord")
    operations = tuple(
        OperationRecord(
            operation_index=int(op.get("ordinal", index)),
            instruction=str(op["name"]),
            physical_qubits=tuple(int(q) for q in op["physical_qargs"]),
            parameters=tuple(str(value) for value in op.get("parameters", ())),
        )
        for index, op in enumerate(snapshot.ordered_operations)
    )

    edge_uses = []
    edge_usage = getattr(snapshot, "edge_usage", {}) or {}
    for edge in snapshot.edges:
        pair = tuple(sorted((int(edge[0]), int(edge[1]))))
        occurrences = int(edge_usage.get(f"{pair[0]}-{pair[1]}", 0))
        if occurrences > 0:
            edge_uses.append(EdgeUse(qubit_a=pair[0], qubit_b=pair[1], occurrences=occurrences))
    operation_counts = getattr(snapshot, "operation_counts", {}) or {}
    total_two_qubit = sum(
        1 for op in snapshot.ordered_operations if len(op.get("physical_qargs", ())) == 2
    )
    if total_two_qubit != sum(edge.occurrences for edge in edge_uses):
        raise ValueError("snapshot edge usage does not reconcile with its ordered two-qubit operations")

    return WorkloadRecord(
        workload_id=str(snapshot.workload_id),
        source_circuit_ref=f"sha256:{snapshot.source_circuit_sha256}",
        transpiled_circuit_ref=f"sha256:{snapshot.transpiled_circuit_sha256}",
        backend_name=str(snapshot.backend_name),
        backend_version=getattr(snapshot, "backend_version", None),
        target_fingerprint=target_fingerprint,
        instruction_set=tuple(str(x) for x in getattr(snapshot, "target_instructions", ())),
        physical_qubits=tuple(int(q) for q in snapshot.physical_qubits),
        edges=tuple(edge_uses),
        ordered_operations=operations,
        layout=layout,
        depth=int(snapshot.depth),
        two_qubit_depth=int(snapshot.two_qubit_depth),
        two_qubit_gate_count=total_two_qubit,
        measurement_map=tuple((int(q), int(c)) for q, c in snapshot.measurement_map),
        scheduled_duration_seconds=getattr(snapshot, "duration_seconds", None),
        transpiler_seed=getattr(snapshot, "transpiler_seed", None),
        created_at=created_at,
        provenance=provenance,
    )
