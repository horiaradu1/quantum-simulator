"""Convert an editor circuit into a Qiskit circuit for ideal execution."""

from math import pi

from qiskit import QuantumCircuit
from qiskit.circuit.library import UnitaryGate

from ..circuits.circuit import Circuit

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
