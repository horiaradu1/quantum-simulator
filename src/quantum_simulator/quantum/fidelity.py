"""Compare simulated quantum states at full precision."""

import numpy as np

from . import SimulatedState
from .density_state import DensityMatrixState


def fidelity(first: SimulatedState, second: SimulatedState) -> float:
    """Compare equal-width registers, using direct overlap for two pure vectors."""
    if first.n_qubits != second.n_qubits:
        raise ValueError("Fidelity requires registers of the same width.")
    if isinstance(first, DensityMatrixState):
        return first.fidelity(second)
    if isinstance(second, DensityMatrixState):
        return second.fidelity(first)
    return float(min(1, abs(np.vdot(first.amplitudes, second.amplitudes)) ** 2))
