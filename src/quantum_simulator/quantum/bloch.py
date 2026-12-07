"""Compute the Bloch vector of one wire in a simulated register."""

from typing import TYPE_CHECKING

import numpy as np
from numpy.typing import NDArray

if TYPE_CHECKING:
    from . import SimulatedState


def bloch_vector(state: "SimulatedState", wire: int) -> tuple[float, float, float]:
    """Return one wire's X, Y and Z expectation values."""
    return coordinates(state.density_matrix(wire))


def coordinates(matrix: NDArray[np.complex128]) -> tuple[float, float, float]:
    """Return the X, Y and Z expectation values of a single-qubit density matrix."""
    # rho = (I + xX + yY + zZ)/2 gives rho[0,1] = (x - iy)/2.
    coherence = matrix[0, 1]
    return (
        float(2 * coherence.real),
        float(-2 * coherence.imag),
        float((matrix[0, 0] - matrix[1, 1]).real),
    )
