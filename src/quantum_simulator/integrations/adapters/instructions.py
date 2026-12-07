"""Expand custom gates into instructions shared by local execution and Python export."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from ...circuits.circuit import Circuit, PlacedGate
from ...circuits.gate_catalog import GATE_CATALOG
from ...circuits.gate_library import ControlledGate, GateDefinition, MatrixGate

# A built-in controlled gate is its base gate with this many of its own wires as controls.
_BASES = {
    "CNOT": ("X", 1),
    "CH": ("H", 1),
    "CY": ("Y", 1),
    "CZ": ("Z", 1),
    "CS": ("S", 1),
    "CT": ("T", 1),
    "TOFFOLI": ("X", 2),
}


@dataclass(frozen=True, eq=False)
class Instruction:
    """A built-in gate or a matrix gate on register wires, applied only where every control wire is 1.

    wires are the gate's own wires in gate order. controls come from the controlled gates around it.
    A matrix gate's instruction carries its matrix, with wires[0] as the leftmost basis bit.
    """

    gate: str
    wires: tuple[int, ...]
    controls: tuple[int, ...] = ()
    angle: float | None = None
    matrix: NDArray[np.complex128] | None = None

    def base_form(self) -> tuple[str, tuple[int, ...], tuple[int, ...]]:
        """Return the uncontrolled base gate, every control wire and the target wires.

        For example, CNOT on (0, 1) under a control on 2 is X on 1, controlled by 2 and 0.
        """
        base, own_controls = _BASES.get(self.gate, (self.gate, 0))
        return base, (*self.controls, *self.wires[:own_controls]), self.wires[own_controls:]


@dataclass(frozen=True)
class Step:
    """The initial state or one placed gate, and the instructions that apply it.

    comment names a step whose code does not name it: the initial bits, or a custom gate and its
    wires. A built-in gate's own line names it, so its comment is None. gate is the placed gate,
    or None for the initial state.
    """

    comment: str | None
    instructions: tuple[Instruction, ...]
    gate: PlacedGate | None = None


def circuit_steps(circuit: Circuit) -> list[Step]:
    """Prepare the initial bits with X, then apply the placed gates in execution order."""
    steps = []
    ones = [wire for wire, bit in enumerate(circuit.initial_bits) if bit == "1"]
    if ones:
        preparation = tuple(Instruction("X", (wire,)) for wire in ones)
        steps.append(Step(f"Initial state {circuit.initial_bits}", preparation))

    library = circuit.gate_library()
    definitions = {definition.gate_id: definition for definition in circuit.definitions}
    for gate in circuit.execution_order():
        instructions = tuple(_expand(gate.name, gate.wires, gate.angle, (), definitions))
        comment = None
        if gate.name not in GATE_CATALOG:
            label = library.spec(gate.name).label
            wires = ", ".join(f"q{wire}" for wire in gate.wires)
            comment = f"{label} on {wires}"
        steps.append(Step(comment, instructions, gate))
    return steps


def circuit_instructions(circuit: Circuit) -> list[Instruction]:
    """Every instruction of the circuit, in the order a framework applies them."""
    return [instruction for step in circuit_steps(circuit) for instruction in step.instructions]


def matrices_used(steps: list[Step]) -> dict[str, NDArray[np.complex128]]:
    """The matrix of each matrix gate the steps use, by gate ID, in order of first use."""
    matrices = {}
    for step in steps:
        for instruction in step.instructions:
            if instruction.matrix is not None:
                matrices.setdefault(instruction.gate, instruction.matrix)
    return matrices


def _expand(
    gate_id: str,
    wires: tuple[int, ...],
    angle: float | None,
    controls: tuple[int, ...],
    definitions: Mapping[str, GateDefinition],
) -> Iterator[Instruction]:
    if gate_id in GATE_CATALOG:
        yield Instruction(gate_id, wires, controls, angle)
        return
    definition = definitions[gate_id]
    if isinstance(definition, MatrixGate):
        yield Instruction(gate_id, wires, controls, matrix=definition.matrix)
    elif isinstance(definition, ControlledGate):
        control, *base_wires = wires
        yield from _expand(definition.base, tuple(base_wires), definition.angle, (*controls, control), definitions)
    else:
        for operation in definition.operations:
            # Local wire i of a gate from a circuit is the i-th wire it is placed on.
            operation_wires = tuple(wires[local_wire] for local_wire in operation.wires)
            yield from _expand(operation.gate, operation_wires, operation.angle, controls, definitions)
