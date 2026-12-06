"""Convert an editor circuit into a Qiskit circuit, and run it without noise with Qiskit's Statevector."""

from math import pi

import numpy as np
from numpy.typing import NDArray
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import UnitaryGate
from qiskit.quantum_info import Statevector

from ..circuits.circuit import Circuit
from ..config import LIMITS
from ..quantum.state import MAX_STATE_QUBITS

_GATE_METHODS = {
    "H": "h",
    "X": "x",
    "Y": "y",
    "Z": "z",
    "S": "s",
    "T": "t",
    "CNOT": "cx",
    "CH": "ch",
    "CY": "cy",
    "CZ": "cz",
    "SWAP": "swap",
    "TOFFOLI": "ccx",
}
_CONTROLLED_PHASES = {"CS": pi / 2, "CT": pi / 4}
# Qiskit's rotations use the same matrices, including the phase of Rz.
_ROTATION_METHODS = {"RX": "rx", "RY": "ry", "RZ": "rz"}
_MAX_MATRIX_WIRES = LIMITS.qiskit_decomposition_threshold
_DECOMPOSITION_GATES = ["u", "cx"]


def to_qiskit(circuit: Circuit) -> QuantumCircuit:
    """Prepare the initial bits and append the gates in editor execution order."""
    converted = QuantumCircuit(circuit.qubits)
    for wire, bit in enumerate(circuit.initial_bits):
        if bit == "1":
            converted.x(wire)

    library = circuit.gate_library()
    for gate in circuit.execution_order():
        if gate.name in _GATE_METHODS:
            getattr(converted, _GATE_METHODS[gate.name])(*gate.wires)
        elif gate.name in _CONTROLLED_PHASES:
            converted.cp(_CONTROLLED_PHASES[gate.name], *gate.wires)
        elif gate.name in _ROTATION_METHODS:
            getattr(converted, _ROTATION_METHODS[gate.name])(gate.angle, *gate.wires)
        else:
            for operation in library.matrix_operations(gate.name, gate.wires):
                instruction = UnitaryGate(operation.matrix)
                if operation.controls:
                    instruction = instruction.control(len(operation.controls), annotated=True)
                wires = (*operation.controls, *reversed(operation.targets))
                converted.append(instruction, wires)
    return converted


def qiskit_amplitudes(circuit: Circuit) -> NDArray[np.complex128]:
    """Run the circuit with Qiskit's Statevector and return the amplitudes with q0 as the leftmost bit.

    Raise ValueError above the state-vector qubit limit, before Qiskit allocates the vector.
    """
    if circuit.qubits > MAX_STATE_QUBITS:
        raise ValueError(f"A state vector supports at most {MAX_STATE_QUBITS} qubits, not {circuit.qubits}.")
    runnable = _decompose_wide_instructions(to_qiskit(circuit))
    amplitudes = Statevector.from_instruction(runnable).data
    # Qiskit puts q0 rightmost, so its wire axes come in reverse order.
    by_wire = amplitudes.reshape((2,) * circuit.qubits)
    return by_wire.transpose().reshape(-1)


def _decompose_wide_instructions(converted: QuantumCircuit) -> QuantumCircuit:
    """Replace each instruction on more than _MAX_MATRIX_WIRES wires with one- and two-qubit gates."""
    runnable = converted.copy_empty_like()
    for instruction in converted.data:
        operation = instruction.operation
        if operation.num_qubits <= _MAX_MATRIX_WIRES:
            runnable.append(instruction)
            continue
        wide = QuantumCircuit(operation.num_qubits)
        wide.append(operation, wide.qubits)
        decomposed = transpile(wide, basis_gates=_DECOMPOSITION_GATES, optimization_level=0)
        runnable.compose(decomposed, qubits=instruction.qubits, inplace=True)
    return runnable
