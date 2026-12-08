"""Group expanded instructions by placement for SDK execution and script export."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from ...circuits.circuit import Circuit, PlacedGate
from ...circuits.gate_catalog import GATE_CATALOG
from ...circuits.instruction import Instruction


@dataclass(frozen=True)
class Step:
    """Instructions for initial-state preparation or one placed gate. The optional comment labels the group in
    exports.
    """

    comment: str | None
    instructions: tuple[Instruction, ...]
    gate: PlacedGate | None = None


def circuit_steps(circuit: Circuit) -> list[Step]:
    """Prepare the initial bits with X, then apply the placed gates in execution order.

    A wire that starts in a superposition gets its exact preparation matrix instead of its bit.
    """
    steps = []
    superpositions = {superposition.wire: superposition for superposition in circuit.initial_superpositions}
    preparation = []
    for wire, bit in enumerate(circuit.initial_bits):
        if wire in superpositions:
            matrix = superpositions[wire].preparation_matrix
            preparation.append(Instruction(f"init_q{wire}", (wire,), matrix=matrix))
        elif bit == "1":
            preparation.append(Instruction("X", (wire,)))
    if preparation:
        comment = f"Initial state {circuit.initial_bits}"
        if superpositions:
            wires = ", ".join(f"q{wire}" for wire in superpositions)
            comment += f", with {wires} in a superposition"
        steps.append(Step(comment, tuple(preparation)))

    library = circuit.gate_library()
    for gate in circuit.execution_order():
        instructions = tuple(library.instructions(gate.name, gate.wires, gate.angle))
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
