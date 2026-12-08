"""One-qubit and two-qubit state tomography from repeated measurements in the X, Y and Z bases.

`tomography` measures the chosen qubits `shots` times in each of the 3 (one qubit) or 9 (two qubits)
basis settings and rebuilds the density matrix from the Pauli expectation values it estimates.
The first listed qubit is the leftmost bit, as in `density_matrix(*qubits)`.

The rest of the module judges a reconstruction: fidelity, trace distance and von Neumann entropy against the
exact state (`TomographyResult.compare`), how the error shrinks as the shots grow (`shot_sweep`), and three
two-qubit examples, a product state, an entangled state and a classical mixture (`example_states`).
"""

from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass
from itertools import product
from math import log
from operator import index

import numpy as np
from numpy.typing import ArrayLike, NDArray

from .density_state import DensityMatrixState
from .purity import purity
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

    def entropy(self, base: float = 2.0) -> float:
        """Von Neumann entropy of the reconstructed matrix, in bits by default."""
        return von_neumann_entropy(self.rho, base)

    def compare(self, exact: ArrayLike) -> "Comparison":
        """Compare the reconstructed matrix with the exact density matrix of the same qubits."""
        return compare(self.rho, exact)


@dataclass(frozen=True)
class Comparison:
    """How close a reconstructed matrix is to the exact one, with the entropy (in bits) and purity of each."""

    fidelity: float
    trace_distance: float
    frobenius_distance: float
    entropy: float
    exact_entropy: float
    purity: float
    exact_purity: float


@dataclass(frozen=True)
class SweepPoint:
    """Reconstruction accuracy at one shot count, over repeated tomography runs: mean and standard deviation."""

    shots: int
    fidelity: float
    fidelity_std: float
    trace_distance: float
    trace_distance_std: float
    entropy: float
    entropy_std: float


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
    return _reconstruct(wires, _setting_probabilities(state, wires), shots, _generator(rng))


def exact_density_matrix(state: QuantumState | DensityMatrixState, qubits: Sequence[int]) -> NDArray[np.complex128]:
    """The exact reduced density matrix of the listed qubits, the first listed being the leftmost bit."""
    return state.density_matrix(*_check_qubits(state, qubits))


def von_neumann_entropy(rho: ArrayLike, base: float = 2.0) -> float:
    """S = -Tr(rho log rho), in bits by default. It is 0 for a pure state and n bits for the maximally mixed n qubits."""
    if base <= 0 or base == 1:
        raise ValueError("The logarithm base must be positive and not 1.")
    matrix = np.asarray(rho, dtype=np.complex128)
    eigenvalues = np.linalg.eigvalsh((matrix + matrix.conj().T) / 2)
    eigenvalues = eigenvalues[eigenvalues > 1e-12]
    return float(max(-np.sum(eigenvalues * np.log(eigenvalues)) / log(base), 0.0))


def trace_distance(first: ArrayLike, second: ArrayLike) -> float:
    """Half the sum of the absolute eigenvalues of the difference. It is 0 for equal states and 1 for orthogonal ones."""
    difference = np.asarray(first, dtype=np.complex128) - np.asarray(second, dtype=np.complex128)
    return float(0.5 * np.sum(np.abs(np.linalg.eigvalsh((difference + difference.conj().T) / 2))))


def compare(rho: ArrayLike, exact: ArrayLike) -> Comparison:
    """Fidelity, trace distance, Frobenius distance and the two entropies for a reconstruction and its exact matrix."""
    rho = np.asarray(rho, dtype=np.complex128)
    exact = np.asarray(exact, dtype=np.complex128)
    return Comparison(
        fidelity=DensityMatrixState.from_matrix(rho).fidelity(exact),
        trace_distance=trace_distance(rho, exact),
        frobenius_distance=float(np.linalg.norm(rho - exact)),
        entropy=von_neumann_entropy(rho),
        exact_entropy=von_neumann_entropy(exact),
        purity=purity(rho),
        exact_purity=purity(exact),
    )


def two_qubit_entropies(rho: ArrayLike) -> dict[str, float]:
    """S(AB), S(A), S(B) and the mutual information S(A) + S(B) - S(AB) of a two-qubit matrix, in bits.
    The purities Tr(rho^2) of AB, A and B are included as P_AB, P_A and P_B.

    For a pure two-qubit state S(A) is the entanglement entropy. For a classical mixture S(AB) is not 0.
    """
    matrix = np.asarray(rho, dtype=np.complex128)
    if matrix.shape != (4, 4):
        raise ValueError("Provide a two-qubit density matrix.")
    tensor = matrix.reshape(2, 2, 2, 2)
    # Matrix indices are (row A, row B, column A, column B).
    first = np.trace(tensor, axis1=1, axis2=3)
    second = np.trace(tensor, axis1=0, axis2=2)
    joint = von_neumann_entropy(matrix)
    entropy_first = von_neumann_entropy(first)
    entropy_second = von_neumann_entropy(second)
    return {
        "AB": joint,
        "A": entropy_first,
        "B": entropy_second,
        "mutual": entropy_first + entropy_second - joint,
        "P_AB": purity(matrix),
        "P_A": purity(first),
        "P_B": purity(second),
    }


def shot_sweep(
    state: QuantumState | DensityMatrixState, qubits: Sequence[int], shot_counts: Sequence[int],
    repeats: int = 20, *, rng: np.random.Generator | int | None = None,
) -> list[SweepPoint]:
    """Repeat tomography `repeats` times at each shot count and report how close it gets to the exact state.

    The exact outcome probabilities are computed once, so only the random draws are repeated.
    """
    wires = _check_qubits(state, qubits)
    counts = [_check_shots(count) for count in shot_counts]
    repeats = _check_shots(repeats)
    if not counts:
        raise ValueError("Provide at least one shot count.")
    generator = _generator(rng)
    probabilities = _setting_probabilities(state, wires)
    exact = exact_density_matrix(state, wires)

    points = []
    for count in counts:
        fidelities, distances, entropies = [], [], []
        for _ in range(repeats):
            result = _reconstruct(wires, probabilities, count, generator)
            measured = compare(result.rho, exact)
            fidelities.append(measured.fidelity)
            distances.append(measured.trace_distance)
            entropies.append(measured.entropy)
        points.append(SweepPoint(
            count, float(np.mean(fidelities)), float(np.std(fidelities)), float(np.mean(distances)),
            float(np.std(distances)), float(np.mean(entropies)), float(np.std(entropies)),
        ))
    return points


def parse_shot_counts(text: str, limit: int = 12) -> list[int]:
    """Read shot counts such as "10, 100 1000". Raise ValueError unless there are 1 to `limit` positive integers."""
    parts = text.replace(",", " ").split()
    if not parts or len(parts) > limit:
        raise ValueError(f"Enter 1 to {limit} shot counts separated by commas.")
    try:
        counts = [int(part) for part in parts]
    except ValueError:
        raise ValueError("Shot counts must be whole numbers, such as 10, 100, 1000.") from None
    if any(count < 1 for count in counts):
        raise ValueError("Shot counts must be positive.")
    return counts


def example_states() -> dict[str, DensityMatrixState]:
    """Three two-qubit states that show how the shot count matters: a product state, an entangled state, a mixture.

    The product state is |+> on q0 beside cos(pi/8)|0> + sin(pi/8)|1> on q1, so S(AB) = S(A) = S(B) = 0.
    The entangled state is the Bell state (|00> + |11>) / sqrt(2), with S(AB) = 0 but S(A) = S(B) = 1 bit.
    The classical mixture is (|00><00| + |11><11|) / 2, which has the same Z correlations but no coherence,
    with S(AB) = 1 bit and the same mutual information of 1 bit.
    """
    angle = np.pi / 8
    plus = np.array([1, 1]) / np.sqrt(2)
    tilted = np.array([np.cos(angle), np.sin(angle)])
    product = np.kron(plus, tilted)
    bell = np.array([1, 0, 0, 1]) / np.sqrt(2)
    mixture = np.diag([0.5, 0, 0, 0.5]).astype(np.complex128)
    return {
        "Product state": DensityMatrixState.from_matrix(np.outer(product, product.conj())),
        "Entangled (Bell) state": DensityMatrixState.from_matrix(np.outer(bell, bell.conj())),
        "Classical mixture": DensityMatrixState.from_matrix(mixture),
    }


def _generator(rng) -> np.random.Generator:
    return rng if isinstance(rng, np.random.Generator) else np.random.default_rng(rng)


def _setting_probabilities(state, wires) -> dict[str, NDArray[np.float64]]:
    """The exact outcome probabilities of each basis setting, computed once."""
    probabilities = {}
    for setting in product(BASES, repeat=len(wires)):
        rotated = deepcopy(state)
        for wire, letter in zip(wires, setting):
            if letter != "Z":
                rotated.apply_gate(_BASIS_CHANGE[letter], wire)
        weights = np.clip(rotated.probabilities_of(*wires), 0, None)
        probabilities["".join(setting)] = weights / weights.sum()
    return probabilities


def _reconstruct(wires, probabilities, shots: int, generator) -> TomographyResult:
    n_qubits = len(wires)
    counts = {setting: generator.multinomial(shots, weights) for setting, weights in probabilities.items()}
    expectations, standard_errors = _estimate(counts, n_qubits, shots)
    linear = density_from_expectations(expectations, n_qubits)
    return TomographyResult(
        wires, shots, counts, expectations, standard_errors, linear, nearest_physical(linear),
    )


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
