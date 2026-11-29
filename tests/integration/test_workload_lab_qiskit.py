import pytest
pytest.importorskip("qiskit", reason="Install the quantum extra.")
from qiskit import QuantumCircuit
from qiskit.transpiler import CouplingMap
from qshield.circuits import build_benchmark
from qshield.workload import extract_workload

@pytest.mark.parametrize("name",["bell","ghz","parity_repetition","linear_entangler","ring_entangler","small_qft","small_grover","selected_clifford"])
def test_benchmark_builders(name):
    qc=build_benchmark(name); assert isinstance(qc,QuantumCircuit); assert qc.num_qubits>=2
    assert any(x.operation.name=="measure" for x in qc.data)

def test_extracted_physical_qargs_match_transpiled_circuit():
    source=build_benchmark("bell"); compiled,record=extract_workload(source,basis_gates=["u","cx"],optimization_level=0)
    actual={compiled.find_bit(q).index for item in compiled.data for q in item.qubits}
    assert set(record.physical_qubits)==actual
    assert record.depth==compiled.depth(); assert record.measurement_map==((0,0),(1,1))

def test_coupling_map_path_records_routed_native_operations():
    source=build_benchmark("ghz",n=3); coupling=CouplingMap([[0,1],[1,0],[1,2],[2,1]])
    compiled,record=extract_workload(source,basis_gates=["u","cx"],coupling_map=coupling,optimization_level=0,seed_transpiler=7)
    assert record.physical_qubits and record.edges and record.ordered_operations
    assert record.transpiler_seed==7
