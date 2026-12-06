"""Decompose custom gate matrices into OpenQASM 3 statements."""

from collections.abc import Iterator, Sequence
from itertools import product
from math import atan2

import numpy as np
from numpy.typing import NDArray
from openqasm3 import ast
from scipy.linalg import cossin

type Controls = tuple[tuple[ast.Identifier, int], ...]


def real_expression(value: float) -> ast.Expression:
    """Write a real number the way the OpenQASM parser reads it, with a leading minus as negation."""
    if value < 0:
        return ast.UnaryExpression(ast.UnaryOperator["-"], ast.FloatLiteral(-float(value)))
    return ast.FloatLiteral(float(value))


def _control_modifiers(controls: Controls) -> list[ast.QuantumGateModifier]:
    names = {0: ast.GateModifierName.negctrl, 1: ast.GateModifierName.ctrl}
    return [ast.QuantumGateModifier(names[bit]) for _, bit in controls]


def _controlled_phase(phase: float, controls: Controls) -> ast.QuantumPhase:
    control_wires = [wire for wire, _ in controls]
    return ast.QuantumPhase(_control_modifiers(controls), real_expression(phase), control_wires)


def _controlled_gate(
    name: str, angles: Sequence[float], target: ast.Identifier, controls: Controls
) -> ast.QuantumGate:
    qubits = [wire for wire, _ in controls] + [target]
    arguments = [real_expression(angle) for angle in angles]
    return ast.QuantumGate(_control_modifiers(controls), ast.Identifier(name), arguments, qubits)


def matrix_statements(
    matrix: NDArray[np.complex128], wires: Sequence[ast.Identifier], controls: Controls = ()
) -> Iterator[ast.QuantumStatement]:
    """Yield the cosine-sine decomposition in the simulator's most-significant-wire order."""
    first, *rest = wires
    if not rest:
        a, c = matrix[:, 0]
        phase = np.angle(a) if abs(a) > 1e-15 else np.angle(c)
        theta = 2 * atan2(abs(c), abs(a))
        phi = np.angle(c) - phase
        lam = np.angle(np.linalg.det(matrix)) - 2 * phase - phi
        if phase != 0:
            yield _controlled_phase(phase, controls)
        yield _controlled_gate("U", (theta, phi, lam), first, controls)
        return

    half = len(matrix) // 2
    left, angles, right = cossin(matrix, p=half, q=half, separate=True)
    for bit, block in enumerate(right):
        yield from matrix_statements(block, rest, (*controls, (first, bit)))
    for bits, angle in zip(product((0, 1), repeat=len(rest)), angles, strict=True):
        if angle != 0:
            selected = (*controls, *zip(rest, bits))
            yield _controlled_gate("ry", (2 * angle,), first, selected)
    for bit, block in enumerate(left):
        yield from matrix_statements(block, rest, (*controls, (first, bit)))
