"""Run circuits on Qiskit Aer with QuikQuak's flip noise. Reverse Qiskit's qubit order so q0 is the leftmost wire."""

import numpy as np
from numpy.typing import NDArray
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import DensityMatrix, Statevector
from qiskit.result import Result
from qiskit_aer import AerSimulator
from qiskit_aer.noise import pauli_error

from ...circuits.circuit import Circuit
from ...simulation.settings import RunSettings
from .instructions import circuit_steps
from .qiskit import append_instruction, to_qiskit


def noisy_circuit(circuit: Circuit, p: float, idle_noise: bool) -> QuantumCircuit:
    """Convert the circuit as the Qiskit adapter does, adding a bit flip and then a phase flip after each placed gate.

    Each flip happens with probability p on the gate's wires, or on every wire with idle_noise.
    A custom or controlled gate becomes several instructions but still gets the noise once.
    """
    converted = QuantumCircuit(circuit.qubits)
    flips = [pauli_error([(pauli, p), ("I", 1 - p)]) for pauli in ("X", "Z")] if p > 0 else []
    for step in circuit_steps(circuit):
        for instruction in step.instructions:
            append_instruction(converted, instruction)
        if step.gate is None:
            continue
        noisy_wires = range(circuit.qubits) if idle_noise else step.gate.wires
        for wire in noisy_wires:
            for flip in flips:
                converted.append(flip, [wire])
    return converted


def _simulate(converted: QuantumCircuit, method: str, **options) -> Result:
    simulator = AerSimulator(method=method)
    # Higher optimization levels can drop a SWAP and relabel the qubits after it, which permutes a saved state.
    runnable = transpile(converted, simulator, optimization_level=0)
    return simulator.run(runnable, **options).result()


def final_state(circuit: Circuit) -> NDArray[np.complex128]:
    """Simulate the ideal circuit, reversing the qubit order so q0 is the leftmost bit."""
    converted = to_qiskit(circuit)
    converted.save_statevector()
    result = _simulate(converted, "statevector")
    return Statevector(result.get_statevector()).reverse_qargs().data


def density_matrix(circuit: Circuit, p: float, idle_noise: bool) -> NDArray[np.complex128]:
    """The exact average over the flip noise, with q0 as the leftmost bit of each row and column."""
    converted = noisy_circuit(circuit, p, idle_noise)
    converted.save_density_matrix()
    result = _simulate(converted, "density_matrix")
    return DensityMatrix(result.data()["density_matrix"]).reverse_qargs().data


def shot_counts(circuit: Circuit, settings: RunSettings, shots: int) -> NDArray[np.int64]:
    """Measure every wire in the settings' basis at the end of each shot. A state-vector run draws new noise each shot.

    Entry i counts the shots whose bits, with q0 leftmost, read i. In the +/- basis, 0 is |+> and 1 is |->.
    """
    converted = noisy_circuit(circuit, settings.p, settings.idle_noise)
    if settings.basis == "hadamard":
        converted.h(range(circuit.qubits))
    converted.measure_all()
    method = "density_matrix" if settings.density else "statevector"
    result = _simulate(converted, method, shots=shots, seed_simulator=settings.seed)
    counts = np.zeros(2**circuit.qubits, dtype=np.int64)
    for qiskit_bits, count in result.get_counts().items():
        counts[int(qiskit_bits[::-1], 2)] = count
    return counts
