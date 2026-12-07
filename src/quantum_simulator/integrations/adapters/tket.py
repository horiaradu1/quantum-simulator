"""Build and export TKET circuits, converting rotation angles from radians to half-turns."""

from math import pi

import numpy as np
from numpy.typing import NDArray
from pytket import Circuit as TketCircuit
from pytket import OpType
from pytket.circuit import Op, QControlBox, Unitary1qBox, Unitary2qBox, Unitary3qBox

from ...circuits.circuit import Circuit
from . import python_source
from .instructions import Instruction, circuit_instructions, circuit_steps

# Editor gate ID: the TKET operation and any fixed parameter in half-turns. Rotations add their angle.
_OPERATIONS = {
    "H": ("H", ()),
    "X": ("X", ()),
    "Y": ("Y", ()),
    "Z": ("Z", ()),
    "S": ("S", ()),
    "T": ("T", ()),
    "RX": ("Rx", ()),
    "RY": ("Ry", ()),
    "RZ": ("Rz", ()),
    "CNOT": ("CX", ()),
    "CH": ("CH", ()),
    "CY": ("CY", ()),
    "CZ": ("CZ", ()),
    "CS": ("CS", ()),
    "CT": ("CU1", (0.25,)),
    "SWAP": ("SWAP", ()),
    "TOFFOLI": ("CCX", ()),
}
_BOXES = {1: Unitary1qBox, 2: Unitary2qBox, 3: Unitary3qBox}


def convert(circuit: Circuit) -> TketCircuit:
    """Build a TKET circuit from the editor instructions."""
    converted = TketCircuit(circuit.qubits)
    for instruction in circuit_instructions(circuit):
        wires = [*instruction.controls, *instruction.wires]
        if instruction.matrix is not None:
            box_type = _box_type(instruction)
            box = box_type(instruction.matrix)
            if instruction.controls:
                converted.add_qcontrolbox(QControlBox(box, len(instruction.controls)), wires)
            else:
                getattr(converted, f"add_unitary{len(instruction.wires)}qbox")(box, *wires)
            continue
        name, parameters = _operation(instruction)
        if instruction.controls:
            operation = Op.create(getattr(OpType, name), list(parameters))
            converted.add_qcontrolbox(QControlBox(operation, len(instruction.controls)), wires)
        else:
            getattr(converted, name)(*parameters, *wires)
    return converted


def final_state(circuit: Circuit) -> NDArray[np.complex128]:
    return convert(circuit).get_statevector()


def _operation(instruction: Instruction) -> tuple[str, tuple[float, ...]]:
    name, parameters = _OPERATIONS[instruction.gate]
    if instruction.angle is not None:
        parameters = (instruction.angle / pi,)
    return name, parameters


def _box_type(instruction: Instruction):
    box = _BOXES.get(len(instruction.wires))
    if box is None:
        raise ValueError(f"TKET unitary boxes hold at most 3 wires, but {instruction.gate} acts on {len(instruction.wires)}.")
    return box


def _source(instruction: Instruction) -> str:
    wires = [*instruction.controls, *instruction.wires]
    if instruction.matrix is not None:
        box = f"{_box_type(instruction).__name__}({python_source.matrix_name(instruction.gate)})"
        if instruction.controls:
            return f"qc.add_qcontrolbox(QControlBox({box}, {len(instruction.controls)}), {wires})"
        return f"qc.add_unitary{len(instruction.wires)}qbox({box}, {', '.join(map(str, wires))})"
    name, parameters = _operation(instruction)
    parameter_text = [python_source.number(parameter) for parameter in parameters]
    if instruction.controls:
        created = f"OpType.{name}"
        if parameters:
            created += f", [{', '.join(parameter_text)}]"
        return f"qc.add_qcontrolbox(QControlBox(Op.create({created}), {len(instruction.controls)}), {wires})"
    return f"qc.{name}({', '.join([*parameter_text, *map(str, wires)])})"


def script(circuit: Circuit, title: str) -> str:
    """Write a script that creates the TKET circuit qc, adds its gates line by line and lists them.

    pytket draws circuits only as HTML for notebooks, so the script prints its commands instead.
    """
    steps = circuit_steps(circuit)
    gates = python_source.gate_lines(steps, _source)

    code = "\n".join(gates)
    box_names = [box.__name__ for box in _BOXES.values() if python_source.calls(code, box.__name__)]
    circuit_names = [name for name in ("Op", "QControlBox") if python_source.calls(code, name)] + box_names
    imports = [f"from pytket import Circuit{', OpType' if 'OpType.' in code else ''}"]
    if circuit_names:
        imports.append(f"from pytket.circuit import {', '.join(circuit_names)}")
    matrices = python_source.matrix_assignments(steps)
    if matrices:
        imports.insert(0, "import numpy as np")
    sections = [*matrices, [f"qc = Circuit({circuit.qubits})"], gates, ["print(qc.get_commands())"]]
    return python_source.write_script(title, "TKET", imports, sections)
