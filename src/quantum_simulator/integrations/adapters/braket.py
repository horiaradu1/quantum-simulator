"""Build and export Braket circuits, and read Braket circuits back into the editor.

Identity gates retain idle wires in the local state vector. The local simulator can misapply
control modifiers on some wire layouts. Use a bounded unitary matrix for controlled gates
without a named Braket operation."""

from math import pi

import numpy as np
from braket.circuits import Circuit as BraketCircuit
from braket.circuits import Gate as BraketGate
from braket.circuits import Instruction as BraketInstruction
from braket.circuits import gates
from braket.devices import LocalSimulator
from numpy.typing import NDArray

from ...circuits.circuit import Circuit, place_in_columns
from ...circuits.gate_library import MAX_NAME_LENGTH, GateLibrary, GateOperation, MatrixGate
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
# Braket rotations and the QuikQuak gates that take the same angle.
_BRAKET_ROTATIONS = {"Rx": "RX", "Ry": "RY", "Rz": "RZ"}
# Short editor names for Braket gates that become matrix gates. Editor names have at most 8 characters.
_MATRIX_GATE_NAMES = {
    "Si": "Sdg",
    "Ti": "Tdg",
    "Vi": "Vdg",
    "PhaseShift": "P",
    "CPhaseShift": "CP",
    "CPhaseShift00": "CP00",
    "CPhaseShift01": "CP01",
    "CPhaseShift10": "CP10",
    "CSwap": "CSWAP",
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


def circuit_from_braket(braket_circuit: BraketCircuit) -> Circuit:
    """Rebuild a Braket circuit for the editor, with Braket qubit k on wire qk.

    Each gate becomes the QuikQuak gate with the same matrix, or a matrix gate where QuikQuak has none.
    Identity gates, global phases and result types are left out.
    """
    library = GateLibrary()
    operations = []
    for instruction in braket_circuit.instructions:
        operation = _operation_from_braket(instruction, library)
        if operation is not None:
            operations.append(operation)
    qubits = max(int(qubit) for qubit in braket_circuit.qubits) + 1
    placed = place_in_columns(operations, qubits)
    return Circuit(qubits, "0" * qubits, placed, definitions=library.user_definitions)


def _operation_from_braket(instruction: BraketInstruction, library: GateLibrary) -> GateOperation | None:
    gate = instruction.operator
    if not isinstance(gate, BraketGate) or instruction.power != 1 or 0 in instruction.control_state:
        raise ValueError(f"{instruction} is not a gate the editor can show.")
    # A global phase (GPhase on no qubits) multiplies the whole state by e^(i phi), which no measurement can see.
    if gate.name == "I" or (gate.name == "GPhase" and not instruction.target):
        return None
    controls = tuple(int(qubit) for qubit in instruction.control)
    wires = (*controls, *(int(qubit) for qubit in instruction.target))
    if gate.name in _BRAKET_ROTATIONS and not controls:
        return GateOperation(_BRAKET_ROTATIONS[gate.name], wires, float(gate.angle))
    matrix = _controlled(gate.to_matrix(), len(controls))
    return GateOperation(_gate_with_matrix("C" * len(controls) + gate.name, matrix, library), wires)


def _gate_with_matrix(braket_name: str, matrix: NDArray[np.complex128], library: GateLibrary) -> str:
    """Return a built-in or earlier added gate with this matrix, or add a matrix gate named after the Braket gate."""
    for gate_id in library.gate_ids():
        if library.spec(gate_id).takes_angle:
            continue
        known = library.matrix(gate_id)
        if known.shape == matrix.shape and np.allclose(known, matrix):
            return gate_id
    name = _MATRIX_GATE_NAMES.get(braket_name, braket_name[:MAX_NAME_LENGTH])
    if library.name_problem(name) is not None:
        # The underscore keeps CP01 with another angle as CP01_2 rather than CP012.
        name = library.suggest_name(f"{name}_")
    library.add(MatrixGate(name, matrix))
    return name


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
