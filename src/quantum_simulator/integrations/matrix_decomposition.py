"""Decompose a unitary matrix into phases, U and Ry gates, each applied where other wires of the matrix have given bits.

The cosine-sine decomposition splits the matrix on its leftmost wire into half-size blocks on the
other wires and Ry rotations on the leftmost wire. Recursing reaches 2 x 2 blocks, each a phase
times U(theta, phi, lambda). The gates keep the matrix's global phase, so a controlled use of them
stays exact.
"""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import product
from math import atan2

import numpy as np
from numpy.typing import NDArray
from scipy.linalg import cossin


@dataclass(frozen=True)
class DecomposedGate[Wire]:
    """One gate of a decomposed matrix, applied only where each control wire has its bit.

    kind is "gphase", a phase on everything the controls select, or "U" or "ry" on the target wire.
    """

    kind: str
    angles: tuple[float, ...]
    target: Wire
    controls: tuple[tuple[Wire, int], ...]


def decompose_matrix[Wire](
    matrix: NDArray[np.complex128], wires: Sequence[Wire], controls: tuple[tuple[Wire, int], ...] = ()
) -> Iterator[DecomposedGate[Wire]]:
    """Yield the gates in order, with wires[0] as the matrix's most significant wire."""
    first, *rest = wires
    if not rest:
        a, c = matrix[:, 0]
        phase = np.angle(a) if abs(a) > 1e-15 else np.angle(c)
        theta = 2 * atan2(abs(c), abs(a))
        phi = np.angle(c) - phase
        lam = np.angle(np.linalg.det(matrix)) - 2 * phase - phi
        if phase != 0:
            yield DecomposedGate("gphase", (float(phase),), first, controls)
        yield DecomposedGate("U", (theta, float(phi), float(lam)), first, controls)
        return

    half = len(matrix) // 2
    left, angles, right = cossin(matrix, p=half, q=half, separate=True)
    for bit, block in enumerate(right):
        yield from decompose_matrix(block, rest, (*controls, (first, bit)))
    for bits, angle in zip(product((0, 1), repeat=len(rest)), angles, strict=True):
        if angle != 0:
            yield DecomposedGate("ry", (2 * float(angle),), first, (*controls, *zip(rest, bits)))
    for bit, block in enumerate(left):
        yield from decompose_matrix(block, rest, (*controls, (first, bit)))
