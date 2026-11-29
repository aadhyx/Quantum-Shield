"""Small deterministic benchmark-circuit library for Phase 2."""
from __future__ import annotations
from collections.abc import Callable
try:
    from qiskit import QuantumCircuit
except ImportError as exc:
    raise ImportError("Circuit construction requires Qiskit. Install with `pip install -e '.[quantum]'`.") from exc

def _positive(n: int) -> None:
    if n < 1: raise ValueError("n must be positive")

def bell_pair() -> QuantumCircuit:
    qc=QuantumCircuit(2,2,name="bell_pair"); qc.h(0); qc.cx(0,1); qc.measure([0,1],[0,1]); return qc

def ghz(n: int=3) -> QuantumCircuit:
    _positive(n); qc=QuantumCircuit(n,n,name=f"ghz_{n}"); qc.h(0)
    for q in range(n-1): qc.cx(q,q+1)
    qc.measure(range(n),range(n)); return qc

def parity_repetition(n: int=3) -> QuantumCircuit:
    return ghz(n)

def linear_entangler(n: int=4) -> QuantumCircuit:
    _positive(n); qc=QuantumCircuit(n,n,name=f"linear_entangler_{n}")
    for q in range(n): qc.h(q)
    for q in range(n-1): qc.cx(q,q+1)
    qc.measure(range(n),range(n)); return qc

def ring_entangler(n: int=4) -> QuantumCircuit:
    if n<3: raise ValueError("A ring entangler requires at least three qubits.")
    qc=QuantumCircuit(n,n,name=f"ring_entangler_{n}")
    for q in range(n): qc.h(q)
    for q in range(n): qc.cx(q,(q+1)%n)
    qc.measure(range(n),range(n)); return qc

def small_qft(n: int=3) -> QuantumCircuit:
    if not 1<=n<=5: raise ValueError("Small QFT benchmark supports 1..5 qubits.")
    qc=QuantumCircuit(n,n,name=f"small_qft_{n}")
    for target in range(n):
        qc.h(target)
        for control in range(target+1,n): qc.cp(3.141592653589793/(2**(control-target)),control,target)
    for i in range(n//2): qc.swap(i,n-1-i)
    qc.measure(range(n),range(n)); return qc

def small_grover(n: int=2) -> QuantumCircuit:
    if not 2<=n<=4: raise ValueError("Small Grover benchmark supports 2..4 qubits.")
    qc=QuantumCircuit(n,n,name=f"small_grover_{n}"); qc.h(range(n))
    qc.h(n-1); qc.mcx(list(range(n-1)),n-1); qc.h(n-1)
    qc.h(range(n)); qc.x(range(n)); qc.h(n-1); qc.mcx(list(range(n-1)),n-1); qc.h(n-1)
    qc.x(range(n)); qc.h(range(n)); qc.measure(range(n),range(n)); return qc

def selected_clifford() -> QuantumCircuit:
    qc=QuantumCircuit(3,3,name="selected_clifford"); qc.h(0); qc.s(1); qc.cx(0,1); qc.h(2); qc.cx(1,2); qc.sdg(0); qc.measure(range(3),range(3)); return qc

CATALOG: dict[str,Callable[...,QuantumCircuit]]={"bell":bell_pair,"ghz":ghz,"parity_repetition":parity_repetition,"linear_entangler":linear_entangler,"ring_entangler":ring_entangler,"small_qft":small_qft,"small_grover":small_grover,"selected_clifford":selected_clifford}
def build_benchmark(name: str, **kwargs: int) -> QuantumCircuit:
    try: return CATALOG[name](**kwargs)
    except KeyError as exc: raise ValueError(f"Unknown benchmark {name!r}; choose from {sorted(CATALOG)}") from exc
