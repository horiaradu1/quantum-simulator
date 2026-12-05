"""Read a full-precision simulator result for a stateless HTTP measurement."""

import numpy as np

from .circuit import FORMAT_VERSION
from .density_state import MAX_DENSITY_QUBITS, DensityMatrixState
from .runner import RunSettings, state_to_dict
from .state import MAX_STATE_QUBITS, QuantumState


def _complex_entries(entries, shape):
    pairs = np.asarray(entries)
    if pairs.shape != (*shape, 2) or pairs.dtype.kind not in "iuf":
        raise ValueError("Encode complex entries as [real, imaginary] pairs.")
    return pairs[..., 0] + 1j * pairs[..., 1]


def measure_document(document):
    """Measure a serialized state and return the selected bits and full projected state."""
    if not isinstance(document, dict) or not isinstance(document.get("state"), dict):
        raise ValueError("Provide a state from /simulate or /measure.")
    saved = document["state"]
    kind = saved.get("kind")
    if saved.get("version") != FORMAT_VERSION or kind not in ("density", "state"):
        raise ValueError("Unsupported state kind or version.")
    width = saved.get("qubits")
    limit = MAX_DENSITY_QUBITS if kind == "density" else MAX_STATE_QUBITS
    if type(width) is not int or not 1 <= width <= limit:
        raise ValueError("Invalid register width.")
    wires = document.get("wires", list(range(width)))
    if not isinstance(wires, list) or not wires or any(type(wire) is not int for wire in wires):
        raise ValueError("Provide an ordered list of integer wires.")
    settings = RunSettings(seed=document.get("seed"), basis=saved.get("basis", "computational"))
    rng = np.random.default_rng(settings.seed)
    size = 2**width
    if kind == "density":
        matrix = _complex_entries(saved.get("matrix"), (size, size))
        state = DensityMatrixState.from_matrix(matrix, rng=rng, basis=settings.basis)
    else:
        rows = saved.get("outcomes")
        if not isinstance(rows, list) or len(rows) != size:
            raise ValueError("Provide every amplitude in computational basis order.")
        entries = []
        for index, row in enumerate(rows):
            if not isinstance(row, dict) or row.get("basis") != format(index, f"0{width}b"):
                raise ValueError("Unexpected basis label.")
            entries.append(row.get("amplitude"))
        state = QuantumState.from_amplitudes(_complex_entries(entries, (size,)), rng=rng, basis=settings.basis)
    bits = state.measure(*wires, basis=document.get("basis", settings.basis))
    return {"outcome": bits, "state": state_to_dict(state)}
