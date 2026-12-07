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
    # For pure states F = |<psi|phi>|^2, so a global phase cancels.
    overlap = np.vdot(first.amplitudes, second.amplitudes)
    return float(min(1, abs(overlap) ** 2))
