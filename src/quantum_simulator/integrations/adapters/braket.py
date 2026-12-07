"""Build and export Braket circuits. Identity gates retain idle wires in the local state vector.

The local simulator can misapply control modifiers on some wire layouts. Use a bounded
unitary matrix for controlled gates without a named Braket operation."""

from math import pi

import numpy as np
from braket.circuits import Circuit as BraketCircuit
from braket.circuits import gates
from braket.devices import LocalSimulator
from numpy.typing import NDArray

from ...circuits.circuit import Circuit
from . import python_source
from .instructions import Instruction, circuit_instructions, circuit_steps

_DEVICE = "braket_sv"
_MAX_MATRIX_WIRES = 10
# Gates Braket names, used when no control is added around them: the method and any fixed angle.
_NAMED = {
    "H": ("h", None),
    "X": ("x", None),
    "Y": ("y", None),
    "Z": ("z", None),
    "S": ("s", None),
    "T": ("t", None),
    "RX": ("rx", None),
    "RY": ("ry", None),
    "RZ": ("rz", None),
    "CNOT": ("cnot", None),
    "CY": ("cy", None),
    "CZ": ("cz", None),
    "CS": ("cphaseshift", pi / 2),
    "CT": ("cphaseshift", pi / 4),
    "SWAP": ("swap", None),
    "TOFFOLI": ("ccnot", None),
}
_BASE_CLASSES = {
    "H": "H",
    "X": "X",
    "Y": "Y",
    "Z": "Z",
    "S": "S",
    "T": "T",
    "SWAP": "Swap",
    "RX": "Rx",
    "RY": "Ry",
    "RZ": "Rz",
}
_CONTROLLED_HELPER = [
    "def controlled(matrix, controls):",
    '    """Add control wires before a matrix\'s wires, so it applies only where every control is 1."""',
    "    size = len(matrix) * 2**controls",
    "    full = np.eye(size, dtype=complex)",
    "    full[-len(matrix):, -len(matrix):] = matrix",
    "    return full",
]


def _controlled(matrix: NDArray[np.complex128], controls: int) -> NDArray[np.complex128]:
    size = len(matrix) * 2**controls
    full = np.eye(size, dtype=complex)
    full[-len(matrix):, -len(matrix):] = matrix
    return full


def _is_named(instruction: Instruction) -> bool:
    return instruction.matrix is None and not instruction.controls and instruction.gate in _NAMED


def _unitary_parts(instruction: Instruction) -> tuple[list[int], int]:
    """The wires of a controlled unitary, controls first, and how many are controls."""
    if instruction.matrix is not None:
        controls, targets = instruction.controls, instruction.wires
    else:
        _, controls, targets = instruction.base_form()
    wires = [*controls, *targets]
    if len(wires) > _MAX_MATRIX_WIRES:
        raise ValueError(
            f"Amazon Braket runs a controlled {instruction.gate} as one matrix here, which is limited to "
            f"{_MAX_MATRIX_WIRES} wires, not {len(wires)}."
        )
    return wires, len(controls)


def convert(circuit: Circuit) -> BraketCircuit:
    """Build the Braket circuit, with an identity on each idle wire."""
    converted = BraketCircuit()
    instructions = circuit_instructions(circuit)
    for instruction in instructions:
        if _is_named(instruction):
            method, fixed_angle = _NAMED[instruction.gate]
            angle = instruction.angle if fixed_angle is None else fixed_angle
            arguments = () if angle is None else (angle,)
            getattr(converted, method)(*instruction.wires, *arguments)
            continue
        wires, controls = _unitary_parts(instruction)
        if instruction.matrix is not None:
            base = instruction.matrix
        else:
            base_class = getattr(gates, _BASE_CLASSES[instruction.base_form()[0]])
            base = (base_class() if instruction.angle is None else base_class(instruction.angle)).to_matrix()
        converted.unitary(matrix=_controlled(base, controls), targets=wires)
    for wire in _idle_wires(circuit.qubits, instructions):
        converted.i(wire)
    return converted


def final_state(circuit: Circuit) -> NDArray[np.complex128]:
    with_state = convert(circuit).state_vector()
    return LocalSimulator(_DEVICE).run(with_state, shots=0).result().values[0]


def _idle_wires(qubits: int, instructions: list[Instruction]) -> list[int]:
    used = {wire for instruction in instructions for wire in (*instruction.controls, *instruction.wires)}
    return [wire for wire in range(qubits) if wire not in used]


def _source(instruction: Instruction) -> str:
    if _is_named(instruction):
        method, fixed_angle = _NAMED[instruction.gate]
        angle = instruction.angle if fixed_angle is None else fixed_angle
        arguments = [str(wire) for wire in instruction.wires]
        if angle is not None:
            arguments.append(python_source.angle(angle))
        return f"qc.{method}({', '.join(arguments)})"
    wires, controls = _unitary_parts(instruction)
    if instruction.matrix is not None:
        base = python_source.matrix_name(instruction.gate)
    else:
        angle = "" if instruction.angle is None else python_source.angle(instruction.angle)
        base = f"gates.{_BASE_CLASSES[instruction.base_form()[0]]}({angle}).to_matrix()"
    return f"qc.unitary(matrix=controlled({base}, {controls}), targets={wires})"


def script(circuit: Circuit, title: str) -> str:
    """Write a script that builds the Braket circuit qc, then runs it from all zeros."""
    steps = circuit_steps(circuit)
    gates = python_source.gate_lines(steps, _source)
    idle = _idle_wires(circuit.qubits, circuit_instructions(circuit))
    if idle:
        if gates:
            gates.append("")
        gates.append("# Keep the wires without gates in the circuit")
        gates.extend(f"qc.i({wire})" for wire in idle)

    code = "\n".join(gates)
    uses_controlled = python_source.calls(code, "controlled")
    matrices = python_source.matrix_assignments(steps)
    imports = [
        f"from braket.circuits import Circuit{', gates' if python_source.calls(code, 'gates') else ''}",
        "from braket.devices import LocalSimulator",
    ]
    if matrices or uses_controlled:
        imports.insert(0, "import numpy as np")
    if python_source.uses_pi(gates):
        imports[:0] = ["from math import pi", ""]
    helpers = [_CONTROLLED_HELPER] if uses_controlled else []
    run_lines = [
        f'state = LocalSimulator("{_DEVICE}").run(qc.copy().state_vector(), shots=0).result().values[0]',
        "print(state)",
    ]
    sections = [*matrices, *helpers, ["qc = Circuit()"], gates, run_lines]
    return python_source.write_script(title, "Amazon Braket", imports, sections)
