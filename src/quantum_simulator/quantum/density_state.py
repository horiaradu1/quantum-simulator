"""Density matrices, reduced states and exact evolution under quantum channels."""

from collections.abc import Iterable, Sequence

import numpy as np
from numpy.typing import ArrayLike, NDArray

from ..config import LIMITS
from . import bloch
from .gates import gate_matrix
from .register import (
    apply_hadamards,
    apply_to_axes,
    basis_index,
    gate_wires,
    register_width,
    select_bits,
    validate_wires,
)
from .state import Basis, QuantumState, check_basis, check_probability

MAX_DENSITY_QUBITS = LIMITS.max_density_qubits


def _psd_sqrt(matrix: NDArray[np.complex128]) -> NDArray[np.complex128]:
    """Square root of a positive semidefinite matrix. Tiny negative eigenvalues from rounding become 0."""
    hermitian = (matrix + matrix.conj().T) / 2
    eigenvalues, eigenvectors = np.linalg.eigh(hermitian)
    roots = np.sqrt(np.clip(eigenvalues, 0, None))
    return (eigenvectors * roots) @ eigenvectors.conj().T


class DensityMatrixState:
    """An n-qubit density matrix with q0 leftmost. The first n axes index rows and the next n index columns.
    Applying U to the row axes and its conjugate to the column axes gives U @ rho @ U.conj().T.
    """

    def __init__(self, n_qubits: int, *, rng: np.random.Generator | None = None, basis: Basis = "computational"):
        n_qubits = register_width(n_qubits, MAX_DENSITY_QUBITS, "A density matrix")
        check_basis(basis)
        self._basis = basis
        self._n_qubits = n_qubits
        self._rng = rng if rng is not None else np.random.default_rng()
        self._tensor = np.zeros((2,) * (2 * n_qubits), dtype=np.complex128)
        self._tensor[(0,) * (2 * n_qubits)] = 1

    @classmethod
    def from_state(cls, state: QuantumState, *, rng: np.random.Generator | None = None) -> "DensityMatrixState":
        """Build the pure-state density matrix |psi><psi| from a state vector."""
        result = cls(state.n_qubits, rng=rng)
        amplitudes = state.amplitudes
        result._tensor = np.outer(amplitudes, amplitudes.conj()).reshape(result._tensor.shape)
        return result

    @property
    def measurement_basis(self) -> Basis:
        return self._basis

    @property
    def n_qubits(self) -> int:
        return self._n_qubits

    @property
    def probabilities(self) -> NDArray[np.float64]:
        """The computational basis probabilities, which are the diagonal of the matrix."""
        return np.clip(np.real(np.diag(self._full_view())), 0, None)

    @property
    def trace(self) -> float:
        return float(np.real(np.trace(self._full_view())))

    @property
    def purity(self) -> float:
        """Tr(rho^2) equals the sum of |rho[i, j]|^2 because rho is Hermitian. It is 1 for a pure state."""
        return float(np.sum(np.abs(self._full_view()) ** 2))

    def initialize(self, bits: str | Iterable[int]) -> None:
        """Reset the register to a computational basis state."""
        position = basis_index(bits, self.n_qubits)
        matrix = self._full_view()
        matrix.fill(0)
        matrix[position, position] = 1

    def density_matrix(self, *qubits: int) -> NDArray[np.complex128]:
        """Return the full matrix, or the reduced matrix of the listed qubits (all others traced out).

        The rows and columns of a reduced matrix follow the listed wire order.
        """
        if not qubits:
            return self._full_view().copy()

        kept = validate_wires(qubits, self.n_qubits)
        rows = list(range(self.n_qubits))
        columns = rows.copy()
        for wire in kept:
            columns[wire] = self.n_qubits + wire
        # A shared row/column index sums rho[i,k; j,k] over the discarded bits k.
        # Distinct output indices keep both populations and coherences in the requested order.
        output = [rows[wire] for wire in kept] + [columns[wire] for wire in kept]
        reduced = np.einsum(self._tensor, rows + columns, output)
        size = 2 ** len(kept)
        return reduced.copy().reshape(size, size)

    def qubit_matrices(self) -> list[NDArray[np.complex128]]:
        """The reduced 2x2 matrix of every qubit, in wire order."""
        return [self.density_matrix(wire) for wire in range(self.n_qubits)]

    def bloch_vector(self, wire: int) -> tuple[float, float, float]:
        """Return the Bloch coordinates of one wire, tracing out the other wires."""
        return bloch.bloch_vector(self, wire)

    def apply_gate(self, gate: str | ArrayLike, *qubits: int, controls: Iterable[int] = ()) -> None:
        """Apply a named gate or unitary matrix, with the same wire rules as QuantumState.apply_gate."""
        targets, controls = gate_wires(qubits, controls, self.n_qubits)
        matrix = gate_matrix(gate, len(targets))

        # In U @ rho @ U.conj().T the ket and bra controls select their respective axes independently.
        rows = self._tensor
        columns = self._tensor
        if controls:
            rows = select_bits(rows, ((wire, 1) for wire in controls))
            columns = select_bits(columns, ((wire, 1) for wire in self._column_axes(controls)))
        apply_to_axes(rows, matrix, targets)
        apply_to_axes(columns, matrix.conj(), self._column_axes(targets))

    def apply_channel(self, kraus_operators: Sequence[ArrayLike], *qubits: int) -> None:
        """Apply the channel rho -> sum_k K rho K^dagger to the listed qubits.

        The operators need not be unitary, but they must satisfy sum_k K^dagger K = I.
        """
        wires = validate_wires(qubits, self.n_qubits)
        size = 2 ** len(wires)
        operators = [np.asarray(operator, dtype=np.complex128) for operator in kraus_operators]
        if not operators or any(operator.shape != (size, size) for operator in operators):
            raise ValueError(f"Provide Kraus operators of shape {size}x{size} for {len(wires)} qubit(s).")
        completeness = sum(operator.conj().T @ operator for operator in operators)
        if not np.allclose(completeness, np.eye(size), atol=1e-9):
            raise ValueError("The Kraus operators must satisfy sum K^dagger K = I.")

        updated = np.zeros_like(self._tensor)
        for operator in operators:
            branch = self._tensor.copy()
            apply_to_axes(branch, operator, wires)
            apply_to_axes(branch, operator.conj(), self._column_axes(wires))
            updated += branch
        self._tensor = updated

    def bit_flip(self, p: float, *qubits: int) -> None:
        """Flip each listed qubit independently with probability p: rho -> (1-p) rho + p X rho X."""
        check_probability(p)
        for wire in validate_wires(qubits, self.n_qubits):
            # X rho X swaps this qubit's 0 and 1 rows, and its 0 and 1 columns.
            flipped = np.flip(self._tensor, axis=(wire, self.n_qubits + wire))
            self._tensor = (1 - p) * self._tensor + p * flipped

    def phase_flip(self, p: float, *qubits: int) -> None:
        """Flip each listed qubit's phase independently with probability p: rho -> (1-p) rho + p Z rho Z."""
        check_probability(p)
        for wire in validate_wires(qubits, self.n_qubits):
            # Z rho Z negates the entries whose row and column differ on this qubit, so the average
            # scales those entries by 1 - 2p and keeps the rest.
            for row_bit, column_bit in ((0, 1), (1, 0)):
                coherence = select_bits(self._tensor, [(wire, row_bit), (self.n_qubits + wire, column_bit)])
                coherence *= 1 - 2 * p

    def bit_phase_flip(self, p: float, *qubits: int) -> None:
        """Flip both the bit and the phase, equivalent to an Y=i*Z*X with probability p: rho->(1-p)rho+p Y rho Y"""
        if not 0 <= p <= 1:
            raise ValueError("p must be between 0 and 1.")
        operators = [np.sqrt(1 - p) * np.eye(2), np.sqrt(p) * gate_matrix("Y", 1)]
        for wire in validate_wires(qubits, self.n_qubits):
            self.apply_channel(operators, wire)

    def depolarizing(self, p: float, *qubits: int) -> None:
        """A qubit loses all information, becoming fully mixed I/2 with probability p"""
        if not 0 <= p <= 1:
            raise ValueError("p must be between 0 and 1")
        operators = [np.sqrt(p / 4) * gate_matrix(gate, 1) for gate in ("XYZ")] + [np.sqrt(1 - 0.75 * p) * np.eye(2)]
        for wire in validate_wires(qubits, self.n_qubits):
            self.apply_channel(operators, wire)

    def amplitude_damping(self, angle: float, *qubits: int) -> None:
        """For a photon QC, some photons are -lost-"""
        if not 0 <= angle <= np.pi / 2:
            raise ValueError("angle must be an angle from 0 to Pi/2")
        E0 = np.array([
            [1, 0],
            [0, np.cos(angle)],
        ])
        E1 = np.array([
            [0, np.sin(angle)],
            [0, 0],
        ])
        operators = [E0, E1]
        for wire in validate_wires(qubits, self.n_qubits):
            self.apply_channel(operators, wire)

    def general_amplitude_damping(self, p: float, angle: float, *qubits: int) -> None:
        """General amplitude damping"""
        if not 0 <= angle <= np.pi / 2:
            raise ValueError("angle must be an angle from 0 to Pi/2")
        if not 0 <= p <= 1:
            raise ValueError("p must be between 0 and 1")
        E0 = np.array([
            [1, 0],
            [0, np.cos(angle)],
        ])
        E1 = np.array([
            [0, np.sin(angle)],
            [0, 0],
        ])
        E2 = np.array([
            [np.cos(angle), 0],
            [0, 1],
        ])
        E3 = np.array([
            [0, 0],
            [np.sin(angle), 0],
        ])
        operators = [np.sqrt(p) * E0, np.sqrt(p) * E1, np.sqrt(1 - p) * E2, np.sqrt(1 - p) * E3]
        for wire in validate_wires(qubits, self.n_qubits):
            self.apply_channel(operators, wire)

    def phase_damping(self, angle: float, *qubits: int) -> None:
        """Loss of information without loss of energy-very very VERY nice"""
        if not 0 <= angle <= np.pi / 2:
            raise ValueError("angle must be between 0 and pi/2")
        E0 = np.array([
            [1, 0],
            [0, np.cos(angle)],
        ])
        E1 = np.array([
            [0, 0],
            [0, np.sin(angle)],
        ])
        operators = [E0, E1]
        for wire in validate_wires(qubits, self.n_qubits):
            self.apply_channel(operators, wire)

    def apply_flip_noise(self, p: float, *qubits: int) -> dict[int, str]:
        """Apply the exact average of independent X and Z flips on each selected wire, defaulting to all wires.
        Return an empty flip record because density evolution averages over all outcomes.
        """
        wires = qubits or tuple(range(self.n_qubits))
        self.bit_flip(p, *wires)
        self.phase_flip(p, *wires)
        return {}

    def probabilities_of(self, *qubits: int, basis: Basis = "computational") -> NDArray[np.float64]:
        """Outcome probabilities of measuring the listed qubits (all if none) without changing the state.

        Outcome i has the listed qubits as its bits, with the first listed qubit leftmost.
        """
        check_basis(basis)
        wires = self._measured_wires(qubits)
        if basis == "computational":
            # The diagonal already contains every joint probability. Sum over spectator bits.
            joint = self._full_view().diagonal().real.reshape((2,) * self.n_qubits)
            ordered = np.moveaxis(joint, wires, range(len(wires)))
            marginal = ordered.reshape(2 ** len(wires), -1).sum(axis=1)
            return self._normalized(marginal)
        reduced = self.density_matrix(*wires)
        wire_count = len(wires)
        tensor = reduced.reshape((2,) * (2 * wire_count))
        apply_hadamards(tensor, range(2 * wire_count))
        return self._normalized(np.real(np.diag(reduced)))

    def sample(self, *qubits: int, basis: Basis | None = None) -> str:
        """Draw an outcome for the listed qubits (all if none) without changing the state.

        In the Hadamard basis, 0 means |+> and 1 means |->.
        """
        basis = self._basis if basis is None else basis
        probabilities = self.probabilities_of(*qubits, basis=basis)
        outcome = int(self._rng.choice(probabilities.size, p=probabilities))
        width = len(qubits) or self.n_qubits
        return format(outcome, f"0{width}b")

    def measure(self, *qubits: int, basis: Basis | None = None) -> str:
        """Measure the listed qubits (all if none) and collapse the state onto the outcome.

        The other qubits keep their conditional state. In the Hadamard basis, 0 means |+> and 1 means |->.
        """
        basis = self._basis if basis is None else basis
        check_basis(basis)
        wires = self._measured_wires(qubits)

        # H maps the Hadamard basis onto the computational basis, so measure there and map back.
        basis_axes = (*wires, *self._column_axes(wires))
        if basis == "hadamard":
            apply_hadamards(self._tensor, basis_axes)
        bits = self.sample(*wires, basis="computational")

        # P rho P keeps only rows and columns consistent with the outcome.
        for wire, bit in zip(wires, bits):
            opposite = 1 - int(bit)
            select_bits(self._tensor, [(wire, opposite)])[...] = 0
            select_bits(self._tensor, [(self.n_qubits + wire, opposite)])[...] = 0
        self._tensor /= self.trace

        if basis == "hadamard":
            apply_hadamards(self._tensor, basis_axes)
        return bits

    def fidelity(self, target: "QuantumState | DensityMatrixState | ArrayLike", *qubits: int) -> float:
        """Compute squared fidelity with a vector or density matrix of the same width as the selected wires.
        For a pure target it is <psi|rho|psi>. For a mixed target sigma it is (Tr sqrt(sqrt(rho) @ sigma @ sqrt(rho)))^2.
        """
        rho = self.density_matrix(*qubits)
        size = rho.shape[0]

        if isinstance(target, QuantumState):
            target = target.amplitudes
        elif isinstance(target, DensityMatrixState):
            target = target.density_matrix()
        target = np.asarray(target, dtype=np.complex128)

        if target.ndim == 1:
            if target.shape != (size,) or not np.isclose(np.linalg.norm(target), 1, atol=1e-6):
                raise ValueError(f"The target must be a normalized state vector of length {size}.")
            value = np.real(target.conj() @ rho @ target)
        elif target.ndim == 2:
            self._check_matrix(target, size)
            root = _psd_sqrt(rho)
            inner = root @ target @ root
            eigenvalues = np.linalg.eigvalsh((inner + inner.conj().T) / 2)
            # The trace of the square root is the sum of the square roots of its eigenvalues.
            root_trace = np.sqrt(np.clip(eigenvalues, 0, None)).sum()
            value = root_trace**2
        else:
            raise ValueError("The target must be a state vector or a density matrix.")
        return float(min(max(value, 0.0), 1.0))

    @staticmethod
    def _check_matrix(matrix, size):
        if (
            matrix.shape != (size, size)
            or not np.isfinite(matrix).all()
            or not np.allclose(matrix, matrix.conj().T, atol=1e-8, rtol=0)
            or not np.isclose(np.trace(matrix), 1, atol=1e-8, rtol=0)
        ):
            raise ValueError("Expected a Hermitian, unit-trace density matrix of matching width.")
        if np.linalg.eigvalsh(matrix)[0] < -1e-10:
            raise ValueError("The density matrix must be positive semidefinite.")

    @classmethod
    def from_matrix(cls, matrix: ArrayLike, **settings) -> "DensityMatrixState":
        """Construct a state from a physical matrix in computational basis order."""
        matrix = np.asarray(matrix, dtype=np.complex128)
        if matrix.ndim != 2 or not matrix.shape[0]:
            raise ValueError("Expected a square density matrix.")
        state = cls(matrix.shape[0].bit_length() - 1, **settings)
        cls._check_matrix(matrix, 2**state.n_qubits)
        state._tensor = matrix.copy().reshape(state._tensor.shape)
        return state

    def _full_view(self) -> NDArray[np.complex128]:
        dimension = 2**self.n_qubits
        return self._tensor.reshape(dimension, dimension)

    def _column_axes(self, wires: tuple[int, ...]) -> tuple[int, ...]:
        return tuple(self.n_qubits + wire for wire in wires)

    def _measured_wires(self, qubits: tuple[int, ...]) -> tuple[int, ...]:
        return validate_wires(qubits, self.n_qubits) if qubits else tuple(range(self.n_qubits))

    @staticmethod
    def _normalized(probabilities: NDArray[np.float64]) -> NDArray[np.float64]:
        probabilities = np.clip(probabilities, 0, None)
        return probabilities / probabilities.sum()
