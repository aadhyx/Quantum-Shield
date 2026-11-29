"""Diagnostic construction helpers with conservative compilation boundaries."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from qshield.contracts.models import WorkloadRecord


@dataclass(frozen=True, slots=True)
class StructureSimilarity:
    physical_qubit_jaccard: float
    edge_jaccard: float
    depth_ratio: float | None
    target_edge_count: int
    probe_edge_count: int
    candidate_only: bool = True


def compare_structure(target: WorkloadRecord, probe: WorkloadRecord) -> StructureSimilarity:
    """Quantify simple structural resemblance; it is not probe qualification."""
    tq, pq = set(target.physical_qubits), set(probe.physical_qubits)
    te = {(e.qubit_a, e.qubit_b) for e in target.edges}
    pe = {(e.qubit_a, e.qubit_b) for e in probe.edges}
    qubit_union, edge_union = tq | pq, te | pe
    qsim = len(tq & pq) / len(qubit_union) if qubit_union else 1.0
    esim = len(te & pe) / len(edge_union) if edge_union else 1.0
    dratio = None if target.depth == 0 else probe.depth / target.depth
    return StructureSimilarity(qsim, esim, dratio, len(te), len(pe))


def build_bell_probe(pair: tuple[int, int], *, basis: str = "ZZ") -> tuple[Any, dict[str, Any]]:
    """Construct a logical two-qubit Bell probe; compilation must still be inspected.

    `pair` is passed as the requested initial physical layout at transpilation time. It is
    not proof that the provider/compiler retained that layout; callers must inspect output.
    """
    if len(pair) != 2 or pair[0] == pair[1] or min(pair) < 0:
        raise ValueError("pair must contain two distinct non-negative physical qubit indices")
    basis = basis.upper()
    if basis not in {"ZZ", "XX"}:
        raise ValueError("basis must be ZZ or XX")
    try:
        from qiskit import QuantumCircuit
    except ImportError as exc:
        raise RuntimeError("Bell circuit construction requires the optional 'quantum' extra") from exc
    circuit = QuantumCircuit(2, 2, name=f"qshield_bell_{basis.lower()}")
    circuit.h(0)
    circuit.cx(0, 1)
    if basis == "XX":
        circuit.h(0)
        circuit.h(1)
    circuit.measure([0, 1], [0, 1])
    metadata = {"probe_family": "bell_zz_xx", "basis": basis,
                "requested_physical_pair": list(pair), "initial_layout": list(pair),
                "qualification_status": "NOT_TESTED",
                "warning": "Inspect the actual transpiled circuit, physical operands and measurement map."}
    return circuit, metadata


def transpile_bell_probe(circuit: Any, target: Any, pair: tuple[int, int], *,
                         optimization_level: int = 1, seed_transpiler: int = 20261129):
    """Transpile a Bell probe with the requested initial placement and return audit metadata."""
    try:
        from qiskit import transpile
    except ImportError as exc:
        raise RuntimeError("Bell transpilation requires the optional 'quantum' extra") from exc
    compiled = transpile(circuit, backend=target, initial_layout=list(pair),
                         optimization_level=optimization_level, seed_transpiler=seed_transpiler)
    operations = []
    for index, item in enumerate(compiled.data):
        qargs = tuple(compiled.find_bit(q).index for q in item.qubits)
        operations.append({"index": index, "instruction": item.operation.name,
                           "compiled_bit_indices": qargs})
    final_layout = None
    layout_status = "NOT_EXPOSED_REQUIRES_MANUAL_PROVIDER_REVIEW"
    if getattr(compiled, "layout", None) is not None:
        try:
            final_layout = list(compiled.layout.final_index_layout(filter_ancillas=True))
            layout_status = "TRANSPILE_FINAL_LAYOUT_EXPOSED_REQUIRES_TARGET_CONFIRMATION"
        except (AttributeError, TypeError, ValueError):
            final_layout = None
    return compiled, {"requested_pair": list(pair), "compiled_num_qubits": int(compiled.num_qubits),
                      "compiled_depth": int(compiled.depth()), "compiled_operations": operations,
                      "final_index_layout": final_layout, "layout_inspection_status": layout_status,
                      "transpiler_seed": seed_transpiler,
                      "note": "Compiled bit indices are not independently verified provider physical operands; inspect target layout and native operations."}


def require_precompiled_structure_candidate(target: WorkloadRecord, probe: WorkloadRecord,
                                             *, minimum_edge_jaccard: float = 0.5,
                                             minimum_qubit_jaccard: float = 0.5) -> StructureSimilarity:
    """Reject obviously mismatched templates; passing is candidate screening only."""
    if not 0 <= minimum_edge_jaccard <= 1 or not 0 <= minimum_qubit_jaccard <= 1:
        raise ValueError("similarity thresholds must lie in [0,1]")
    similarity = compare_structure(target, probe)
    if similarity.edge_jaccard < minimum_edge_jaccard:
        raise ValueError("structure candidate does not meet the declared edge-overlap threshold")
    if similarity.physical_qubit_jaccard < minimum_qubit_jaccard:
        raise ValueError("structure candidate does not meet the declared physical-qubit overlap threshold")
    return similarity


def build_mirror_probe(target_circuit: Any) -> tuple[Any, dict[str, Any]]:
    """Build a candidate unitary mirror (U followed by U†) for supported gate-only circuits.

    This construction is a candidate for qualification, not proof that the mirror predicts an
    application workload. Measurement, reset, control-flow, initialize and non-invertible
    instructions are rejected rather than silently removed.
    """
    try:
        from qiskit import QuantumCircuit
    except ImportError as exc:
        raise RuntimeError("mirror-probe construction requires the optional 'quantum' extra") from exc
    if not isinstance(target_circuit, QuantumCircuit):
        raise TypeError("target_circuit must be a Qiskit QuantumCircuit")
    forbidden={"measure","reset","initialize","if_else","while_loop","for_loop"}
    names=[item.operation.name for item in target_circuit.data]
    if any(name in forbidden for name in names):
        raise ValueError("mirror construction supports invertible gate-only circuits; non-unitary/control-flow operations found")
    try:
        inverse=target_circuit.inverse(label="qshield_inverse")
    except Exception as exc:
        raise ValueError(f"target circuit is not fully invertible: {exc}") from exc
    probe=QuantumCircuit(target_circuit.num_qubits,target_circuit.num_qubits,name="qshield_mirror_probe")
    probe.compose(target_circuit,inplace=True)
    probe.compose(inverse,inplace=True)
    probe.measure(range(target_circuit.num_qubits),range(target_circuit.num_qubits))
    meta={"probe_family":"structure_matched_mirror","construction":"U_then_U_dagger",
          "source_qubit_count":int(target_circuit.num_qubits),
          "source_depth":int(target_circuit.depth()),
          "candidate_depth_before_transpile":int(probe.depth()),
          "source_operation_counts":{str(k):int(v) for k,v in target_circuit.count_ops().items()},
          "candidate_status":"NOT_TESTED",
          "caveat":"Mirror-circuit error detection is workload/noise-family dependent; target prediction requires paired held-out qualification."}
    return probe,meta


def bell_correlations(counts: dict[str,int]) -> dict[str,float|int]:
    """Compute a parity correlation and plug-in standard error from two-bit counts.

    `counts` must be from one basis (ZZ or XX) and include two measured classical bits.
    """
    total=0; signed=0
    for key,count in counts.items():
        bits="".join(str(key).split())
        if len(bits)!=2 or any(bit not in "01" for bit in bits) or int(count)<0:
            raise ValueError("Bell counts must map two-bit outcomes to non-negative integer counts")
        n=int(count); total+=n; signed+=n*(1 if bits[0]==bits[1] else -1)
    if total<=0: raise ValueError("Bell correlation requires at least one shot")
    mean=signed/total
    variance=max(0.0,1.0-mean*mean)
    return {"correlation":mean,"standard_error":(variance/total)**0.5,"shots":total}
