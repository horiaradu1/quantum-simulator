"""Encode and reconstruct full-precision state vectors and density matrices."""

import numpy as np

from ..quantum import SimulatedState
from ..quantum.density_state import MAX_DENSITY_QUBITS, DensityMatrixState
from ..quantum.state import MAX_STATE_QUBITS, QuantumState
from ..simulation.settings import RunSettings


def state_to_dict(state: SimulatedState) -> dict:
    """List every basis state with its probability, plus its amplitude as [real, imaginary] for a state vector.

    A density matrix has no amplitudes, so its document gives the full matrix instead, with each entry
    as [real, imaginary].
    """
    header = {"qubits": state.n_qubits}
    if state.measurement_basis != "computational":
        header["basis"] = state.measurement_basis
    if isinstance(state, DensityMatrixState):
        outcomes = []
        for basis_index, probability in enumerate(state.probabilities):
            outcomes.append({"basis": format(basis_index, f"0{state.n_qubits}b"), "probability": float(probability)})
        matrix = []
        for row in state.density_matrix():
            matrix.append([[float(entry.real), float(entry.imag)] for entry in row])
        return {
            **header, "kind": "density",
            "outcomes": outcomes, "matrix": matrix,
        }

    outcomes = []
    for outcome in state.outcomes():
        outcomes.append({
            "basis": outcome.basis,
            "amplitude": [outcome.amplitude.real, outcome.amplitude.imag],
            "probability": outcome.probability,
        })
    return {**header, "kind": "state", "outcomes": outcomes}


def state_from_dict(saved: dict, *, seed: int | None = None) -> SimulatedState:
    """Read the numeric state and its default measurement basis from a result document."""
    kind = saved.get("kind")
    if kind not in ("density", "state"):
        raise ValueError("Unsupported state kind.")
    width = saved.get("qubits")
    limit = MAX_DENSITY_QUBITS if kind == "density" else MAX_STATE_QUBITS
    if type(width) is not int or not 1 <= width <= limit:
        raise ValueError("Invalid register width.")
    settings = RunSettings(seed=seed, basis=saved.get("basis", "computational"))
    rng = np.random.default_rng(settings.seed)
    size = 2**width
    if kind == "density":
        matrix = _complex_entries(saved.get("matrix"), (size, size))
        return DensityMatrixState.from_matrix(matrix, rng=rng, basis=settings.basis)
    rows = saved.get("outcomes")
    if not isinstance(rows, list) or len(rows) != size:
        raise ValueError("Provide every amplitude in computational basis order.")
    entries = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or row.get("basis") != format(index, f"0{width}b"):
            raise ValueError("Unexpected basis label.")
        entries.append(row.get("amplitude"))
    amplitudes = _complex_entries(entries, (size,))
    return QuantumState.from_amplitudes(amplitudes, rng=rng, basis=settings.basis)


def _complex_entries(entries, shape):
    pairs = np.asarray(entries)
    if pairs.shape != (*shape, 2) or pairs.dtype.kind not in "iuf":
        raise ValueError("Encode complex entries as [real, imaginary] pairs.")
    return pairs[..., 0] + 1j * pairs[..., 1]
