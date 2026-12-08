"""Purity Tr(rho^2) of a density matrix, of a whole register or of some of its qubits."""

import numpy as np
from numpy.typing import ArrayLike

from . import SimulatedState
from .register import validate_wires
from .state import QuantumState


def purity(rho: ArrayLike) -> float:
    """Tr(rho^2): 1 for a pure state and 1/d for the maximally mixed state of dimension d."""
    matrix = np.asarray(rho, dtype=np.complex128)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise ValueError("Provide a square density matrix.")
    # Only diagonal entries of the product contribute: sum rho[i,j] * rho[j,i].
    return float(np.sum(matrix * matrix.T).real)


def reduced_purity(state: SimulatedState, *qubits: int) -> float:
    """Return the purity of the selected wires, or of the whole register when none are supplied."""
    if not qubits:
        return 1.0 if isinstance(state, QuantumState) else state.purity
    kept = validate_wires(qubits, state.n_qubits)
    if isinstance(state, QuantumState) and len(kept) > state.n_qubits - len(kept):
        # For a pure state, a subset and its complement have the same Schmidt coefficients and so the same purity.
        kept = tuple(wire for wire in range(state.n_qubits) if wire not in kept)
        if not kept:
            return 1.0
    return purity(state.density_matrix(*kept))
