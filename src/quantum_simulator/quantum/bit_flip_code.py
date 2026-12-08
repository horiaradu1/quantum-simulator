"""Three-qubit bit-flip correction using CNOTs in Lab 2's control-first wire order."""

from collections.abc import Iterable
from operator import index
from typing import NamedTuple

import numpy as np
from numpy.typing import ArrayLike, NDArray

from .density_state import DensityMatrixState
from .state import check_probability

DATA = (0, 1, 2)
ANCILLAS = (3, 4)

# Syndrome "s0 s1" -> position (0, 1 or 2) of the data qubit to flip. "00" means no error.
CORRECTIONS = {"10": 0, "11": 1, "01": 2}

_ANCILLA_TOLERANCE = 1e-9


class MemoryResult(NamedTuple):
    """Fidelities with the stored state after the noisy rounds."""

    unprotected: float
    protected: float


def logical_error_probability(p: float) -> float:
    """Probability that two or three of the three data qubits flip in one round: 3p^2 - 2p^3."""
    check_probability(p)
    return 3 * p**2 - 2 * p**3


def prepare(
    state: DensityMatrixState, amplitudes: ArrayLike, data: Iterable[int] = DATA,
    ancillas: Iterable[int] = ANCILLAS,
) -> None:
    """Encode a|0> + b|1> as a|000> + b|111> on initially zero data and ancilla wires."""
    a, b = _normalized_amplitudes(amplitudes)
    first, second, third = _check_wires(state, data, 3)
    ancilla_a, ancilla_b = _check_wires(state, ancillas, 2, others=(first, second, third))
    _require_zero(state, (first, second, third), "The data qubits must start in |000>.")
    _require_zero(state, (ancilla_a, ancilla_b), "The ancilla qubits must start in |00>.")

    state.apply_gate(np.array([[a, -np.conj(b)], [b, np.conj(a)]]), first)
    state.apply_gate("CNOT", first, second)
    state.apply_gate("CNOT", first, third)


def decode(state: DensityMatrixState, data: Iterable[int] = DATA) -> None:
    """Undo `prepare`, returning the logical qubit to the first data qubit and the other two to |0>."""
    first, second, third = _check_wires(state, data, 3)
    state.apply_gate("CNOT", first, third)
    state.apply_gate("CNOT", first, second)


def extract_syndrome(
    state: DensityMatrixState, data: Iterable[int] = DATA, ancillas: Iterable[int] = ANCILLAS,
) -> None:
    """Copy the two adjacent data parities to ancillas initialized to |00>."""
    first, second, third = _check_wires(state, data, 3)
    ancilla_a, ancilla_b = _check_wires(state, ancillas, 2, others=(first, second, third))
    _require_zero(state, (ancilla_a, ancilla_b), "The ancilla qubits must start in |00>.")

    state.apply_gate("CNOT", first, ancilla_a)
    state.apply_gate("CNOT", second, ancilla_a)
    state.apply_gate("CNOT", second, ancilla_b)
    state.apply_gate("CNOT", third, ancilla_b)


def reset(state: DensityMatrixState, *qubits: int) -> None:
    """Reset the qubits to |0>, whatever they hold. The channel has Kraus operators |0><0| and |0><1|."""
    operators = [np.array([[1, 0], [0, 0]]), np.array([[0, 1], [0, 0]])]
    for wire in qubits:
        state.apply_channel(operators, wire)


def correct(
    state: DensityMatrixState, data: Iterable[int] = DATA, ancillas: Iterable[int] = ANCILLAS,
) -> None:
    """Correct each syndrome coherently, then reset the ancillas to average over outcomes."""
    first, second, third = _check_wires(state, data, 3)
    ancilla_a, ancilla_b = _check_wires(state, ancillas, 2, others=(first, second, third))
    extract_syndrome(state, (first, second, third), (ancilla_a, ancilla_b))

    # Syndrome "10": the ancilla pair is (1, 0), so flip ancilla_b around the control to test for a 0.
    state.apply_gate("X", ancilla_b)
    state.apply_gate("X", first, controls=(ancilla_a, ancilla_b))
    state.apply_gate("X", ancilla_b)
    # Syndrome "11".
    state.apply_gate("X", second, controls=(ancilla_a, ancilla_b))
    # Syndrome "01".
    state.apply_gate("X", ancilla_a)
    state.apply_gate("X", third, controls=(ancilla_a, ancilla_b))
    state.apply_gate("X", ancilla_a)

    reset(state, ancilla_a, ancilla_b)


def correct_measured(
    state: DensityMatrixState, data: Iterable[int] = DATA, ancillas: Iterable[int] = ANCILLAS,
) -> str:
    """Measure the syndrome, correct the indicated wire, reset the ancillas and return the syndrome."""
    first, second, third = _check_wires(state, data, 3)
    ancilla_a, ancilla_b = _check_wires(state, ancillas, 2, others=(first, second, third))
    extract_syndrome(state, (first, second, third), (ancilla_a, ancilla_b))

    syndrome = state.measure(ancilla_a, ancilla_b)
    if syndrome in CORRECTIONS:
        state.apply_gate("X", (first, second, third)[CORRECTIONS[syndrome]])
    reset(state, ancilla_a, ancilla_b)
    return syndrome


def logical_fidelity(state: DensityMatrixState, amplitudes: ArrayLike, data: Iterable[int] = DATA) -> float:
    """Fidelity of the three data qubits with the ideal encoded state a|000> + b|111>."""
    wires = _check_wires(state, data, 3)
    a, b = _normalized_amplitudes(amplitudes)
    ideal = np.zeros(8, dtype=np.complex128)
    ideal[0], ideal[7] = a, b
    return state.fidelity(ideal, *wires)


def memory_experiment(p: float, amplitudes: ArrayLike = (1, 0), rounds: int = 1) -> MemoryResult:
    """Compare bare and encoded storage under independent bit flips and noiseless recovery."""
    check_probability(p)
    rounds = _check_rounds(rounds)
    stored = _normalized_amplitudes(amplitudes)

    bare = DensityMatrixState(1)
    prepare_single(bare, stored)
    for _ in range(rounds):
        bare.bit_flip(p, 0)

    protected = DensityMatrixState(len(DATA) + len(ANCILLAS))
    prepare(protected, stored)
    for _ in range(rounds):
        protected.bit_flip(p, *DATA)
        correct(protected)
    return MemoryResult(bare.fidelity(stored), logical_fidelity(protected, stored))


def prepare_single(state: DensityMatrixState, amplitudes: ArrayLike, wire: int = 0) -> None:
    """Prepare a|0> + b|1> on a wire initialized to |0>."""
    a, b = _normalized_amplitudes(amplitudes)
    (wire,) = _check_wires(state, (wire,), 1)
    _require_zero(state, (wire,), "The qubit must start in |0>.")
    state.apply_gate(np.array([[a, -np.conj(b)], [b, np.conj(a)]]), wire)


def _check_rounds(rounds: int) -> int:
    try:
        rounds = index(rounds)
    except TypeError:
        raise ValueError("rounds must be a positive integer.") from None
    if rounds < 1:
        raise ValueError("rounds must be a positive integer.")
    return rounds


def _normalized_amplitudes(amplitudes: ArrayLike) -> NDArray[np.complex128]:
    values = np.asarray(amplitudes, dtype=np.complex128)
    if values.shape != (2,) or not np.isclose(np.linalg.norm(values), 1, atol=1e-9):
        raise ValueError("The amplitudes must be two numbers (a, b) with |a|^2 + |b|^2 = 1.")
    return values


def _require_zero(state: DensityMatrixState, wires: tuple[int, ...], message: str) -> None:
    if state.probabilities_of(*wires)[0] < 1 - _ANCILLA_TOLERANCE:
        raise ValueError(message)


def _check_wires(
    state: DensityMatrixState, wires: Iterable[int], count: int, others: tuple[int, ...] = (),
) -> tuple[int, ...]:
    try:
        wires = tuple(index(wire) for wire in wires)
    except TypeError:
        raise ValueError("Wires must be integer indices.") from None
    everything = wires + others
    if len(wires) != count or len(set(everything)) != len(everything):
        raise ValueError(f"Provide {count} distinct wires that do not overlap the other register wires.")
    if any(wire < 0 or wire >= state.n_qubits for wire in everything):
        raise ValueError("Wires must be within the register.")
    return wires


if __name__ == "__main__":
    print(f"{'p':>6} {'unprotected':>12} {'protected':>10} {'1 - P_L':>9}")
    for flip_probability in (0.01, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7):
        result = memory_experiment(flip_probability)
        print(f"{flip_probability:>6} {result.unprotected:>12.4f} {result.protected:>10.4f} "
              f"{1 - logical_error_probability(flip_probability):>9.4f}")
