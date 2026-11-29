"""Transpile circuits and extract the implementation Qiskit actually produced."""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from typing import Any
try:
    from qiskit import QuantumCircuit, transpile
except ImportError as exc:
    raise ImportError("Workload extraction requires Qiskit. Install with `pip install -e '.[quantum]'`.") from exc

@dataclass(frozen=True)
class WorkloadSnapshot:
    schema_version: str; workload_id: str; source_name: str; source_circuit_sha256: str
    transpiled_circuit_sha256: str; backend_name: str; backend_version: str|None
    optimization_level: int; transpiler_seed: int|None; num_qubits: int; num_clbits: int
    depth: int; two_qubit_depth: int; operation_counts: dict[str,int]
    physical_qubits: tuple[int,...]; edges: tuple[tuple[int,int],...]; edge_usage: dict[str,int]
    ordered_operations: tuple[dict[str,Any],...]; measurement_map: tuple[tuple[int,int],...]
    layout: dict[str,Any]; target_instructions: tuple[str,...]
    duration_seconds: float|None; schedule_available: bool; source_metadata: dict[str,Any]
    def to_dict(self) -> dict[str,Any]:
        return {**self.__dict__,"physical_qubits":list(self.physical_qubits),"edges":[list(x) for x in self.edges],"ordered_operations":list(self.ordered_operations),"measurement_map":[list(x) for x in self.measurement_map],"target_instructions":list(self.target_instructions)}

def _fingerprint(circuit: QuantumCircuit) -> str:
    return sha256(str(circuit).encode()).hexdigest()

def _layout_summary(circuit: QuantumCircuit) -> dict[str,Any]:
    layout=getattr(circuit,"layout",None)
    if layout is None: return {"available":False,"initial":None,"final":None}
    result={"available":True,"initial":None,"final":None,"repr":str(layout)}
    for key,attr in (("initial","initial_layout"),("final","final_layout")):
        obj=getattr(layout,attr,None)
        try:
            mapping=obj.get_virtual_bits() if obj is not None else None
            result[key]=sorted([[int(q._index),int(p)] for q,p in mapping.items()]) if mapping else None
        except Exception: result[key]=None
    return result

def extract_workload(circuit: QuantumCircuit, *, backend: Any|None=None, target: Any|None=None,
                     basis_gates: list[str]|None=None, coupling_map: Any|None=None,
                     backend_name: str|None=None, backend_version: str|None=None,
                     optimization_level: int=1, seed_transpiler: int|None=12345) -> tuple[QuantumCircuit,WorkloadSnapshot]:
    if not isinstance(circuit,QuantumCircuit): raise TypeError("circuit must be a qiskit.QuantumCircuit")
    if target is not None and backend is not None: raise ValueError("Pass either target or backend, not both")
    kwargs={"optimization_level":optimization_level,"seed_transpiler":seed_transpiler}
    if backend is not None: kwargs["backend"]=backend
    if target is not None: kwargs["target"]=target
    if basis_gates is not None: kwargs["basis_gates"]=basis_gates
    if coupling_map is not None: kwargs["coupling_map"]=coupling_map
    compiled=transpile(circuit,**kwargs)
    ops=[]; counts=Counter(); physical=set(); edge_counts=Counter(); measurements=[]
    for ordinal,item in enumerate(compiled.data):
        op=item.operation; qargs=tuple(compiled.find_bit(q).index for q in item.qubits); cargs=tuple(compiled.find_bit(c).index for c in item.clbits)
        counts[op.name]+=1; physical.update(qargs)
        if len(qargs)==2: edge_counts[tuple(sorted(qargs))]+=1
        if op.name=="measure" and qargs and cargs: measurements.append((qargs[0],cargs[0]))
        params=[]
        for value in getattr(op,"params",[]):
            try: params.append(float(value))
            except (TypeError,ValueError): params.append(str(value))
        ops.append({"ordinal":ordinal,"name":op.name,"physical_qargs":list(qargs),"classical_args":list(cargs),"parameters":params})
    twoq=QuantumCircuit(compiled.num_qubits)
    for item in compiled.data:
        if len(item.qubits)==2:
            indices=[compiled.find_bit(q).index for q in item.qubits]
            twoq.append(item.operation,[twoq.qubits[i] for i in indices])
    target_obj=target or getattr(backend,"target",None)
    names=tuple(sorted(str(x) for x in target_obj.operation_names)) if target_obj is not None else tuple(sorted(counts))
    bname=backend_name or getattr(backend,"name",None) or "simulator_or_unbound_target"
    if callable(bname): bname=bname()
    bversion=backend_version or getattr(backend,"backend_version",None)
    source_hash=_fingerprint(circuit); compiled_hash=_fingerprint(compiled)
    wid=sha256(f"{source_hash}:{compiled_hash}:{bname}:{seed_transpiler}".encode()).hexdigest()[:16]
    record=WorkloadSnapshot("1.0.0",wid,circuit.name or "unnamed",source_hash,compiled_hash,str(bname),str(bversion) if bversion is not None else None,optimization_level,seed_transpiler,compiled.num_qubits,compiled.num_clbits,compiled.depth(),twoq.depth(),dict(sorted(counts.items())),tuple(sorted(physical)),tuple(sorted(edge_counts)),{f"{a}-{b}":v for (a,b),v in sorted(edge_counts.items())},tuple(ops),tuple(measurements),_layout_summary(compiled),names,None,False,{"source_num_qubits":circuit.num_qubits,"source_depth":circuit.depth()})
    return compiled,record

def save_workload_artifacts(circuit: QuantumCircuit, snapshot: WorkloadSnapshot, directory: str) -> dict[str,str]:
    from qiskit import qpy
    out=Path(directory); out.mkdir(parents=True,exist_ok=True); stem=snapshot.workload_id
    qpy_path=out/f"{stem}.qpy"
    with qpy_path.open("wb") as stream: qpy.dump(circuit,stream)
    json_path=out/f"{stem}.json"; json_path.write_text(json.dumps(snapshot.to_dict(),indent=2,sort_keys=True),encoding="utf-8")
    return {"circuit_qpy":str(qpy_path),"metadata_json":str(json_path)}
