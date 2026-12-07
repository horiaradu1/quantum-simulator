"""Build and export Cirq circuits, passing explicit qubit order to the simulator."""

import cirq
import numpy as np
from numpy.typing import NDArray

from ...circuits.circuit import Circuit
from . import python_source
from .instructions import Instruction, circuit_instructions, circuit_steps

# The count gives the leading wires supplied as extra controls around the SDK's named gate.
_GATES = {
    "H": ("H", 0),
    "X": ("X", 0),
    "Y": ("Y", 0),
    "Z": ("Z", 0),
    "S": ("S", 0),
    "T": ("T", 0),
    "CNOT": ("CNOT", 0),
    "CZ": ("CZ", 0),
    "SWAP": ("SWAP", 0),
    "TOFFOLI": ("TOFFOLI", 0),
    "CH": ("H", 1),
    "CY": ("Y", 1),
    "CS": ("S", 1),
    "CT": ("T", 1),
}
_ROTATIONS = {"RX": "rx", "RY": "ry", "RZ": "rz"}


def convert(circuit: Circuit) -> tuple[cirq.Circuit, list[cirq.LineQubit]]:
    """Build the Cirq circuit and its qubits in wire order."""
    qubits = cirq.LineQubit.range(circuit.qubits)
    converted = cirq.Circuit()
    for instruction in circuit_instructions(circuit):
        wires = (*instruction.controls, *instruction.wires)
        converted.append(_gate(instruction).on(*(qubits[wire] for wire in wires)))
    return converted, qubits


def final_state(circuit: Circuit) -> NDArray[np.complex128]:
    converted, qubits = convert(circuit)
    simulator = cirq.Simulator(dtype=np.complex128)
    return simulator.simulate(converted, qubit_order=qubits).final_state_vector


def _gate(instruction: Instruction) -> cirq.Gate:
    if instruction.matrix is not None:
        gate, own_controls = cirq.MatrixGate(instruction.matrix), 0
    elif instruction.gate in _ROTATIONS:
        gate, own_controls = getattr(cirq, _ROTATIONS[instruction.gate])(instruction.angle), 0
    else:
        name, own_controls = _GATES[instruction.gate]
        gate = getattr(cirq, name)
    controls = len(instruction.controls) + own_controls
    return gate.controlled(controls) if controls else gate


def _gate_source(instruction: Instruction) -> str:
    if instruction.matrix is not None:
        source, own_controls = f"cirq.MatrixGate({python_source.matrix_name(instruction.gate)})", 0
    elif instruction.gate in _ROTATIONS:
        source, own_controls = f"cirq.{_ROTATIONS[instruction.gate]}({python_source.angle(instruction.angle)})", 0
    else:
        name, own_controls = _GATES[instruction.gate]
        source = f"cirq.{name}"
    controls = len(instruction.controls) + own_controls
    return f"{source}.controlled({controls})" if controls else source


def _source(instruction: Instruction) -> str:
    qubits = ", ".join(f"q[{wire}]" for wire in (*instruction.controls, *instruction.wires))
    return f"qc.append({_gate_source(instruction)}({qubits}))"


def script(circuit: Circuit, title: str) -> str:
    """Write a script that builds the Cirq circuit qc on qubits q, then runs it from editable zero bits."""
    steps = circuit_steps(circuit)
    gates = python_source.gate_lines(steps, _source)
    matrices = python_source.matrix_assignments(steps)
    imports = ["import cirq", "import numpy as np"]
    if python_source.uses_pi(gates):
        imports[:0] = ["from math import pi", ""]
    create = [f"q = cirq.LineQubit.range({circuit.qubits})", "qc = cirq.Circuit()"]
    run_lines = [
        f"result = cirq.Simulator(dtype=np.complex128).simulate(qc, qubit_order=q, initial_state=0b{'0' * circuit.qubits})",
        "state = result.final_state_vector",
        "print(state)",
    ]
    sections = [*matrices, create, gates, run_lines]
    return python_source.write_script(title, "Cirq", imports, sections)
