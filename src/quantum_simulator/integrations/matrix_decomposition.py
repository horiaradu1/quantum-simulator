"""Decompose custom unitaries into controlled phases, U gates and Y rotations for export."""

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
    """Split on the most significant wire until each block is a one-qubit unitary.
    Retain its global phase because an enclosing control makes that phase relative.
    """
    first, *rest = wires
    if not rest:
        # det(U(theta, phi, lambda)) = exp(i(phi + lambda)). A global phase adds twice its angle to arg(det).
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
    # Matrix products act right to left. The middle cosine-sine block gives Ry(2 * theta) on the first wire.
    for bit, block in enumerate(right):
        yield from decompose_matrix(block, rest, (*controls, (first, bit)))
    for bits, angle in zip(product((0, 1), repeat=len(rest)), angles, strict=True):
        if angle != 0:
            yield DecomposedGate("ry", (2 * float(angle),), first, (*controls, *zip(rest, bits)))
    for bit, block in enumerate(left):
        yield from decompose_matrix(block, rest, (*controls, (first, bit)))
