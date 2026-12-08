"""Three-qubit phase-flip correction uses H Z H = X to reuse the bit-flip circuit."""

from collections.abc import Iterable
from contextlib import contextmanager

import numpy as np
from numpy.typing import ArrayLike

from . import bit_flip_code as bit_flip
from .bit_flip_code import ANCILLAS, CORRECTIONS, DATA, MemoryResult, logical_error_probability, reset
from .density_state import DensityMatrixState
from .state import check_probability

__all__ = [
    "ANCILLAS", "CORRECTIONS", "DATA", "MemoryResult", "correct", "correct_measured", "decode", "extract_syndrome",
    "logical_error_probability", "logical_fidelity", "memory_experiment", "prepare", "reset",
]

_PLUS = np.array([1, 1]) / np.sqrt(2)
_MINUS = np.array([1, -1]) / np.sqrt(2)


def prepare(
    state: DensityMatrixState, amplitudes: ArrayLike, data: Iterable[int] = DATA,
    ancillas: Iterable[int] = ANCILLAS,
) -> None:
    """Encode a|0> + b|1> as a|+++> + b|---> on initially zero data and ancilla wires."""
    wires = bit_flip._check_wires(state, data, 3)
    bit_flip.prepare(state, amplitudes, wires, ancillas)
    _hadamards(state, wires)


def decode(state: DensityMatrixState, data: Iterable[int] = DATA) -> None:
    """Undo `prepare`, returning the logical qubit to the first data qubit and the other two to |0>."""
    wires = bit_flip._check_wires(state, data, 3)
    _hadamards(state, wires)
    bit_flip.decode(state, wires)


def extract_syndrome(
    state: DensityMatrixState, data: Iterable[int] = DATA, ancillas: Iterable[int] = ANCILLAS,
) -> None:
    """Copy adjacent Hadamard-basis parities to ancillas initialized to |00>."""
    wires = bit_flip._check_wires(state, data, 3)
    with _computational_basis(state, wires):
        bit_flip.extract_syndrome(state, wires, ancillas)


def correct(
    state: DensityMatrixState, data: Iterable[int] = DATA, ancillas: Iterable[int] = ANCILLAS,
) -> None:
    """Apply bit-flip recovery in the Hadamard basis and reset the ancillas."""
    wires = bit_flip._check_wires(state, data, 3)
    with _computational_basis(state, wires):
        bit_flip.correct(state, wires, ancillas)


def correct_measured(
    state: DensityMatrixState, data: Iterable[int] = DATA, ancillas: Iterable[int] = ANCILLAS,
) -> str:
    """Measure the phase-error syndrome, apply recovery and return the syndrome."""
    wires = bit_flip._check_wires(state, data, 3)
    with _computational_basis(state, wires):
        return bit_flip.correct_measured(state, wires, ancillas)


def logical_fidelity(state: DensityMatrixState, amplitudes: ArrayLike, data: Iterable[int] = DATA) -> float:
    """Fidelity of the three data qubits with the ideal encoded state a|+++> + b|--->."""
    wires = bit_flip._check_wires(state, data, 3)
    a, b = bit_flip._normalized_amplitudes(amplitudes)
    plus = np.kron(np.kron(_PLUS, _PLUS), _PLUS)
    minus = np.kron(np.kron(_MINUS, _MINUS), _MINUS)
    return state.fidelity(a * plus + b * minus, *wires)


def memory_experiment(p: float, amplitudes: ArrayLike = (1, 0), rounds: int = 1) -> MemoryResult:
    """Compare a bare qubit in state a|+> + b|-> with its encoded counterpart under phase noise."""
    check_probability(p)
    rounds = bit_flip._check_rounds(rounds)
    stored = bit_flip._normalized_amplitudes(amplitudes)

    bare = DensityMatrixState(1)
    bit_flip.prepare_single(bare, stored)
    bare.apply_gate("H", 0)
    for _ in range(rounds):
        bare.phase_flip(p, 0)

    protected = DensityMatrixState(len(DATA) + len(ANCILLAS))
    prepare(protected, stored)
    for _ in range(rounds):
        protected.phase_flip(p, *DATA)
        correct(protected)
    a, b = stored
    bare_target = a * _PLUS + b * _MINUS
    return MemoryResult(bare.fidelity(bare_target), logical_fidelity(protected, stored))


@contextmanager
def _computational_basis(state, wires):
    """Restore the encoded basis even when syndrome validation rejects the ancillas."""
    _hadamards(state, wires)
    try:
        yield
    finally:
        _hadamards(state, wires)


def _hadamards(state: DensityMatrixState, wires: tuple[int, ...]) -> None:
    for wire in wires:
        state.apply_gate("H", wire)


if __name__ == "__main__":
    print(f"{'p':>6} {'unprotected':>12} {'protected':>10} {'1 - P_L':>9}")
    for flip_probability in (0.01, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7):
        result = memory_experiment(flip_probability)
        print(f"{flip_probability:>6} {result.unprotected:>12.4f} {result.protected:>10.4f} "
              f"{1 - logical_error_probability(flip_probability):>9.4f}")
