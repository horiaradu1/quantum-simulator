"""Write a decomposed custom gate matrix as OpenQASM 3 statements."""

from collections.abc import Iterator, Sequence

import numpy as np
from numpy.typing import NDArray
from openqasm3 import ast

from .matrix_decomposition import DecomposedGate, decompose_matrix

_CONTROL_MODIFIERS = {0: ast.GateModifierName.negctrl, 1: ast.GateModifierName.ctrl}


def real_expression(value: float) -> ast.Expression:
    """Write a real number the way the OpenQASM parser reads it, with a leading minus as negation."""
    if value < 0:
        return ast.UnaryExpression(ast.UnaryOperator["-"], ast.FloatLiteral(-float(value)))
    return ast.FloatLiteral(float(value))


def _statement(gate: DecomposedGate[ast.Identifier]) -> ast.QuantumStatement:
    modifiers = [ast.QuantumGateModifier(_CONTROL_MODIFIERS[bit]) for _, bit in gate.controls]
    control_wires = [wire for wire, _ in gate.controls]
    arguments = [real_expression(angle) for angle in gate.angles]
    if gate.kind == "gphase":
        return ast.QuantumPhase(modifiers, arguments[0], control_wires)
    return ast.QuantumGate(modifiers, ast.Identifier(gate.kind), arguments, [*control_wires, gate.target])


def matrix_statements(
    matrix: NDArray[np.complex128], wires: Sequence[ast.Identifier]
) -> Iterator[ast.QuantumStatement]:
    """Yield the decomposition in the simulator's most-significant-wire order."""
    for gate in decompose_matrix(matrix, wires):
        yield _statement(gate)
