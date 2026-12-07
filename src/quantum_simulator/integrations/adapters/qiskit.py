"""Build and export Qiskit circuits. Reverse state-vector axes so q0 is the leftmost wire."""

from math import pi

import numpy as np
from numpy.typing import NDArray
from qiskit import QuantumCircuit, transpile
from qiskit.circuit import library
from qiskit.circuit.library import UnitaryGate
from qiskit.quantum_info import Statevector

from ...circuits.circuit import Circuit
from ...config import LIMITS
from . import python_source
from .instructions import Instruction, circuit_instructions, circuit_steps

# Editor gate ID: the QuantumCircuit method, and the gate class used when controls are added.
_GATES = {
    "H": ("h", "HGate"),
    "X": ("x", "XGate"),
    "Y": ("y", "YGate"),
    "Z": ("z", "ZGate"),
    "S": ("s", "SGate"),
    "T": ("t", "TGate"),
    "RX": ("rx", "RXGate"),
    "RY": ("ry", "RYGate"),
    "RZ": ("rz", "RZGate"),
    "CNOT": ("cx", "CXGate"),
    "CH": ("ch", "CHGate"),
    "CY": ("cy", "CYGate"),
    "CZ": ("cz", "CZGate"),
    "CS": ("cs", "CSGate"),
    "CT": ("cp", "CPhaseGate"),
    "SWAP": ("swap", "SwapGate"),
    "TOFFOLI": ("ccx", "CCXGate"),
}
_FIXED_ANGLES = {"CT": pi / 4}
_MAX_MATRIX_WIRES = LIMITS.qiskit_decomposition_threshold
_DECOMPOSITION_GATES = ["u", "cx"]


def _angle(instruction: Instruction) -> float | None:
    return instruction.angle if instruction.angle is not None else _FIXED_ANGLES.get(instruction.gate)


def _qubits(instruction: Instruction) -> list[int]:
    wires = instruction.wires if instruction.matrix is None else tuple(reversed(instruction.wires))
    return [*instruction.controls, *wires]


def to_qiskit(circuit: Circuit) -> QuantumCircuit:
    """Prepare the initial bits and append the gates in editor execution order."""
    converted = QuantumCircuit(circuit.qubits)
    for instruction in circuit_instructions(circuit):
        controls = len(instruction.controls)
        if instruction.matrix is not None:
            gate = UnitaryGate(instruction.matrix)
            if controls:
                gate = gate.control(controls, annotated=True)
            converted.append(gate, _qubits(instruction))
            continue
        method, gate_class = _GATES[instruction.gate]
        angle = _angle(instruction)
        arguments = () if angle is None else (angle,)
        if controls:
            converted.append(getattr(library, gate_class)(*arguments).control(controls), _qubits(instruction))
        else:
            getattr(converted, method)(*arguments, *instruction.wires)
    return converted


def _source(instruction: Instruction) -> str:
    controls = len(instruction.controls)
    if instruction.matrix is not None:
        gate = f"UnitaryGate({python_source.matrix_name(instruction.gate)})"
        if controls:
            gate += f".control({controls}, annotated=True)"
        return f"qc.append({gate}, {_qubits(instruction)})"
    method, gate_class = _GATES[instruction.gate]
    angle = _angle(instruction)
    arguments = [] if angle is None else [python_source.angle(angle)]
    if controls:
        return f"qc.append({gate_class}({', '.join(arguments)}).control({controls}), {_qubits(instruction)})"
    return f"qc.{method}({', '.join([*arguments, *map(str, instruction.wires)])})"


def _split_wide_instructions(converted: QuantumCircuit) -> QuantumCircuit:
    """Replace each instruction on more than _MAX_MATRIX_WIRES wires with one- and two-qubit gates.

    Statevector builds each instruction's full matrix, which a wide controlled gate cannot afford.
    """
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


def final_state(circuit: Circuit) -> NDArray[np.complex128]:
    """Simulate, reversing the qubit order so q0 is the leftmost bit."""
    runnable = _split_wide_instructions(to_qiskit(circuit))
    return Statevector.from_instruction(runnable).reverse_qargs().data


def script(circuit: Circuit, title: str) -> str:
    """Write a script that creates the Qiskit circuit qc, adds its gates line by line and draws it, as the labs do."""
    steps = circuit_steps(circuit)
    gates = python_source.gate_lines(steps, _source)

    code = "\n".join(gates)
    gate_classes = sorted(
        name for name in {name for _, name in _GATES.values()} | {"UnitaryGate"} if python_source.calls(code, name)
    )
    imports = ["from qiskit import QuantumCircuit"]
    if gate_classes:
        imports.append(f"from qiskit.circuit.library import {', '.join(gate_classes)}")
    matrices = python_source.matrix_assignments(steps)
    if matrices:
        imports.insert(0, "import numpy as np")
    if python_source.uses_pi(gates):
        imports[:0] = ["from math import pi", ""]
    sections = [*matrices, [f"qc = QuantumCircuit({circuit.qubits})"], gates, ["print(qc.draw())"]]
    notes = ["Qiskit writes basis states with q0 on the right."]
    return python_source.write_script(title, "Qiskit", imports, sections, notes)
