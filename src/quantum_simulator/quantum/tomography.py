"""One-qubit and two-qubit state tomography from repeated measurements in the X, Y and Z bases.

`tomography` measures the chosen qubits `shots` times in each of the 3 (one qubit) or 9 (two qubits)
basis settings and rebuilds the density matrix from the Pauli expectation values it estimates.
The first listed qubit is the leftmost bit, as in `density_matrix(*qubits)`.
"""

from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass
from itertools import product
from operator import index

import numpy as np
from numpy.typing import ArrayLike, NDArray

from .density_state import DensityMatrixState
from .state import QuantumState

BASES = ("X", "Y", "Z")

PAULIS = {
    "I": np.eye(2, dtype=np.complex128),
    "X": np.array([[0, 1], [1, 0]], dtype=np.complex128),
    "Y": np.array([[0, -1j], [1j, 0]], dtype=np.complex128),
    "Z": np.array([[1, 0], [0, -1]], dtype=np.complex128),
}

# Applied just before a computational-basis readout: H maps X eigenstates to Z, and H S^dagger maps Y eigenstates to Z.
_BASIS_CHANGE = {
    "X": np.array([[1, 1], [1, -1]], dtype=np.complex128) / np.sqrt(2),
    "Y": np.array([[1, -1j], [1, 1j]], dtype=np.complex128) / np.sqrt(2),
}


@dataclass(frozen=True)
class TomographyResult:
    """What a tomography run measured and rebuilt.

    counts maps each basis setting, such as "XZ", to the number of times each outcome occurred, with the first
    qubit as the most significant bit. expectations and standard_errors map each Pauli string, such as "ZZ" or "IX",
    to its estimate and its statistical error. linear is the direct reconstruction, which can have negative
    eigenvalues, and rho is the closest valid density matrix.
    """

    qubits: tuple[int, ...]
    shots: int
    counts: dict[str, NDArray[np.int64]]
    expectations: dict[str, float]
    standard_errors: dict[str, float]
    linear: NDArray[np.complex128]
    rho: NDArray[np.complex128]

    def fidelity(self, target: "QuantumState | DensityMatrixState | ArrayLike") -> float:
        """Fidelity of the reconstructed matrix with a state vector, density matrix or state."""
        return DensityMatrixState.from_matrix(self.rho).fidelity(target)


def pauli_string_matrix(label: str) -> NDArray[np.complex128]:
    """The tensor product of the Pauli matrices in label, such as "XZ", with the first letter leftmost."""
    matrix = np.ones((1, 1), dtype=np.complex128)
    for letter in label:
        matrix = np.kron(matrix, PAULIS[letter])
    return matrix


def density_from_expectations(expectations: dict[str, float], n_qubits: int) -> NDArray[np.complex128]:
    """Rebuild rho = 2^-n sum_P <P> P over every Pauli string. The identity string always has expectation 1."""
    rho = np.zeros((2**n_qubits, 2**n_qubits), dtype=np.complex128)
    for label in product("IXYZ", repeat=n_qubits):
        label = "".join(label)
        value = 1.0 if set(label) == {"I"} else expectations[label]
        rho += value * pauli_string_matrix(label)
    return rho / 2**n_qubits


def nearest_physical(matrix: ArrayLike) -> NDArray[np.complex128]:
    """The density matrix closest to a Hermitian trace-1 matrix in the Frobenius norm.

    Negative eigenvalues are set to 0 from the smallest up, and each removed amount is shared equally among the
    eigenvalues that remain, which keeps the trace at 1.
    """
    values, vectors = np.linalg.eigh((np.asarray(matrix) + np.asarray(matrix).conj().T) / 2)
    values, vectors = values[::-1], vectors[:, ::-1]
    adjusted = values.copy()
    deficit = 0.0
    for position in range(len(adjusted) - 1, -1, -1):
        remaining = position + 1
        if adjusted[position] + deficit / remaining >= 0:
            adjusted[: position + 1] += deficit / remaining
            break
        deficit += adjusted[position]
        adjusted[position] = 0.0
    return (vectors * adjusted) @ vectors.conj().T


def tomography(
    state: QuantumState | DensityMatrixState, qubits: Sequence[int] = (0,), shots: int = 1000,
    *, rng: np.random.Generator | int | None = None,
) -> TomographyResult:
    """Estimate the reduced state of one or two qubits by measuring them `shots` times in every X, Y, Z setting.

    The state itself is left unchanged. Raise ValueError unless 1 or 2 distinct qubits and a positive
    shot count are given.
    """
    wires = _check_qubits(state, qubits)
    shots = _check_shots(shots)
    generator = rng if isinstance(rng, np.random.Generator) else np.random.default_rng(rng)
    n_qubits = len(wires)

    counts = {}
    for setting in product(BASES, repeat=n_qubits):
        counts["".join(setting)] = _measure(state, wires, setting, shots, generator)

    expectations, standard_errors = _estimate(counts, n_qubits, shots)
    linear = density_from_expectations(expectations, n_qubits)
    return TomographyResult(
        wires, shots, counts, expectations, standard_errors, linear, nearest_physical(linear),
    )


def _measure(state, wires, setting, shots, generator) -> NDArray[np.int64]:
    """Rotate each wire into the Z basis for its setting letter, then draw `shots` outcomes."""
    rotated = deepcopy(state)
    for wire, letter in zip(wires, setting):
        if letter != "Z":
            rotated.apply_gate(_BASIS_CHANGE[letter], wire)
    probabilities = np.clip(rotated.probabilities_of(*wires), 0, None)
    return generator.multinomial(shots, probabilities / probabilities.sum())


def _estimate(counts, n_qubits: int, shots: int) -> tuple[dict[str, float], dict[str, float]]:
    """Estimate every non-identity Pauli string.

    A letter in the string is read from every setting that has that letter on that qubit, and an I places no
    condition on its qubit, so the settings that agree on the other qubits are pooled.
    """
    outcomes = np.arange(2**n_qubits)
    expectations, errors = {}, {}
    for label in product("IXYZ", repeat=n_qubits):
        label = "".join(label)
        if set(label) == {"I"}:
            continue
        total, samples = 0.0, 0
        for setting, outcome_counts in counts.items():
            if all(letter == "I" or letter == basis for letter, basis in zip(label, setting)):
                signs = np.ones(len(outcomes))
                for position, letter in enumerate(label):
                    if letter != "I":
                        bit = (outcomes >> (n_qubits - 1 - position)) & 1
                        signs = signs * (1 - 2 * bit)
                total += float(signs @ outcome_counts)
                samples += shots
        value = total / samples
        expectations[label] = value
        errors[label] = float(np.sqrt(max(1 - value**2, 0.0) / samples))
    return expectations, errors


def _check_qubits(state, qubits: Sequence[int]) -> tuple[int, ...]:
    try:
        wires = tuple(index(wire) for wire in qubits)
    except TypeError:
        raise ValueError("Qubits must be integer indices.") from None
    if len(wires) not in (1, 2) or len(set(wires)) != len(wires):
        raise ValueError("Tomography needs one qubit or two distinct qubits.")
    if any(wire < 0 or wire >= state.n_qubits for wire in wires):
        raise ValueError("Qubits must be within the register.")
    return wires


def _check_shots(shots: int) -> int:
    try:
        shots = index(shots)
    except TypeError:
        raise ValueError("The shot count must be a positive integer.") from None
    if shots < 1:
        raise ValueError("The shot count must be a positive integer.")
    return shots