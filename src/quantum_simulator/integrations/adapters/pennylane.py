"""Build and export PennyLane circuits using lightning.qubit for controlled matrices."""

import numpy as np
import pennylane as qml
from numpy.typing import NDArray

from ...circuits.circuit import Circuit
from . import python_source
from .instructions import Instruction, circuit_instructions, circuit_steps

_DEVICE = "lightning.qubit"
# Editor gate ID: the PennyLane operation, and how many of the editor gate's wires are its controls.
_OPERATIONS = {
    "H": ("Hadamard", 0),
    "X": ("PauliX", 0),
    "Y": ("PauliY", 0),
    "Z": ("PauliZ", 0),
    "S": ("S", 0),
    "T": ("T", 0),
    "RX": ("RX", 0),
    "RY": ("RY", 0),
    "RZ": ("RZ", 0),
    "CNOT": ("CNOT", 0),
    "CH": ("CH", 0),
    "CY": ("CY", 0),
    "CZ": ("CZ", 0),
    "SWAP": ("SWAP", 0),
    "TOFFOLI": ("Toffoli", 0),
    "CS": ("S", 1),
    "CT": ("T", 1),
}


def final_state(circuit: Circuit) -> NDArray[np.complex128]:
    operations = [_operation(instruction) for instruction in circuit_instructions(circuit)]

    @qml.qnode(qml.device(_DEVICE, wires=circuit.qubits))
    def state():
        for operation in operations:
            qml.apply(operation)
        return qml.state()

    return np.asarray(state(), dtype=np.complex128)


def _operation(instruction: Instruction) -> qml.operation.Operator:
    if instruction.matrix is not None:
        operation = qml.QubitUnitary(instruction.matrix, wires=list(instruction.wires))
        own_controls = 0
    else:
        name, own_controls = _OPERATIONS[instruction.gate]
        arguments = () if instruction.angle is None else (instruction.angle,)
        operation = getattr(qml, name)(*arguments, wires=list(instruction.wires[own_controls:]))
    controls = [*instruction.controls, *instruction.wires[:own_controls]]
    return qml.ctrl(operation, control=controls) if controls else operation


def _operation_source(instruction: Instruction) -> str:
    if instruction.matrix is not None:
        name, own_controls = "QubitUnitary", 0
        arguments = [python_source.matrix_name(instruction.gate)]
    else:
        name, own_controls = _OPERATIONS[instruction.gate]
        arguments = [] if instruction.angle is None else [python_source.angle(instruction.angle)]
    targets = instruction.wires[own_controls:]
    arguments.append(f"wires={_wire_list(targets)}")
    source = f"qml.{name}({', '.join(arguments)})"
    controls = (*instruction.controls, *instruction.wires[:own_controls])
    return f"qml.ctrl({source}, control={_wire_list(controls)})" if controls else source


def _wire_list(wires: tuple[int, ...]) -> str:
    return str(wires[0]) if len(wires) == 1 else f"[{', '.join(map(str, wires))}]"


def script(circuit: Circuit, title: str) -> str:
    """Write a script whose function circuit applies the gates line by line. The QNode run_circuit runs it from editable zero bits.

    The start state stays out of circuit, so drawing circuit shows only the gates.
    """
    steps = circuit_steps(circuit)
    gates = python_source.gate_lines(steps, _operation_source, indent="    ")
    device = [f'device = qml.device("{_DEVICE}", wires={circuit.qubits})']
    define_circuit = ["def circuit():", *(gates or ["    pass"])]
    zeros = ", ".join("0" * circuit.qubits)
    define_run = [
        "@qml.qnode(device)",
        "def run_circuit():",
        f"    qml.BasisState([{zeros}], wires=range({circuit.qubits}))",
        "    circuit()",
        "    return qml.state()",
    ]
    matrices = python_source.matrix_assignments(steps)
    imports = ["import numpy as np", "import pennylane as qml"] if matrices else ["import pennylane as qml"]
    if python_source.uses_pi(gates):
        imports[:0] = ["from math import pi", ""]
    sections = [*matrices, device, define_circuit, define_run, ["state = run_circuit()", "print(state)"]]
    return python_source.write_script(title, "PennyLane", imports, sections)
