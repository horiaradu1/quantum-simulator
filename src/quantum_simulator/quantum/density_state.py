"""DensityMatrixState evolves a mixed state, so noise channels act exactly without averaging random runs.

Qubit 0 is the leftmost basis bit, as in QuantumState. The matrix has 4**n entries, so the register
is limited to MAX_DENSITY_QUBITS qubits.
"""

from collections.abc import Iterable, Sequence
from operator import index
from string import ascii_letters

import numpy as np
from numpy.typing import ArrayLike, NDArray

from . import bloch
from .gates import gate_matrix
from .state import Basis, QuantumState, check_basis, check_probability

# 4**10 entries take 16 MiB, the same as the largest state vector.
MAX_DENSITY_QUBITS = 10


def _apply_to_axes(
    tensor: NDArray[np.complex128], matrix: NDArray[np.complex128], targets: tuple[int, ...],
    controls: tuple[int, ...] = (),
) -> None:
    """Multiply `matrix` into the target axes of `tensor` in place, only where every control axis is 1."""
    selection = tuple(1 if axis in controls else slice(None) for axis in range(tensor.ndim))
    affected = tensor[selection]
    target_axes = tuple(axis - sum(control < axis for control in controls) for axis in targets)

    leading_axes = tuple(range(len(target_axes)))
    targets_first = np.moveaxis(affected, target_axes, leading_axes)
    updated_groups = matrix @ targets_first.reshape(matrix.shape[1], -1)
    tensor[selection] = np.moveaxis(updated_groups.reshape(targets_first.shape), leading_axes, target_axes)


def _psd_sqrt(matrix: NDArray[np.complex128]) -> NDArray[np.complex128]:
    """Square root of a positive semidefinite matrix. Tiny negative eigenvalues from rounding become 0."""
    values, vectors = np.linalg.eigh((matrix + matrix.conj().T) / 2)
    return (vectors * np.sqrt(np.clip(values, 0, None))) @ vectors.conj().T


class DensityMatrixState:
    """An n-qubit density matrix with qubit 0 as the leftmost basis bit.

    The matrix is stored as a tensor with n row axes followed by n column axes, so a gate acting on
    some qubits never builds a 2**n x 2**n matrix. It multiplies U into the row axes and U* into the
    column axes, which is rho -> U rho U^dagger.
    """

    def __init__(self, n_qubits: int, *, rng: np.random.Generator | None = None, basis: Basis = "computational"):
        try:
            n_qubits = index(n_qubits)
        except TypeError:
            raise ValueError("The qubit count must be a positive integer.") from None
        if n_qubits < 1:
            raise ValueError("The qubit count must be a positive integer.")
        if n_qubits > MAX_DENSITY_QUBITS:
            raise ValueError(f"A density matrix supports at most {MAX_DENSITY_QUBITS} qubits, not {n_qubits}.")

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
        """Tr(rho^2), which is 1 for a pure state and 1/2**n for the maximally mixed state."""
        return float(np.sum(np.abs(self._full_view()) ** 2))

    def initialize(self, bits: str | Iterable[int]) -> None:
        """Reset the register to a computational basis state."""
        scratch = QuantumState(self.n_qubits)
        scratch.initialize(bits)
        amplitudes = scratch.amplitudes
        self._tensor = np.outer(amplitudes, amplitudes.conj()).reshape(self._tensor.shape)

    def density_matrix(self, *qubits: int) -> NDArray[np.complex128]:
        """Return the full matrix, or the reduced matrix of the listed qubits (all others traced out).

        The rows and columns of a reduced matrix follow the listed wire order.
        """
        if not qubits:
            return self._full_view().copy()

        kept = self._validate_wires(qubits)
        row_letters = list(ascii_letters[: self.n_qubits])
        column_letters = list(row_letters)
        extra_letters = iter(ascii_letters[self.n_qubits:])
        for wire in kept:
            column_letters[wire] = next(extra_letters)

        # A traced qubit reuses its row letter on the column axis, so einsum sums the diagonal.
        subscripts = "".join(row_letters + column_letters)
        output = "".join(row_letters[wire] for wire in kept) + "".join(column_letters[wire] for wire in kept)
        reduced = np.einsum(f"{subscripts}->{output}", self._tensor)
        return reduced.reshape(2 ** len(kept), 2 ** len(kept)).copy()

    def qubit_matrices(self) -> list[NDArray[np.complex128]]:
        """The reduced 2x2 matrix of every qubit, in wire order."""
        return [self.density_matrix(wire) for wire in range(self.n_qubits)]

    def bloch_vector(self, wire: int) -> tuple[float, float, float]:
        """Return the Bloch coordinates of one wire, tracing out the other wires."""
        return bloch.bloch_vector(self, wire)

    def apply_gate(self, gate: str | ArrayLike, *qubits: int, controls: Iterable[int] = ()) -> None:
        """Apply a named gate or unitary matrix, with the same wire rules as QuantumState.apply_gate."""
        gate_wires = self._validate_wires(qubits)
        control_wires = tuple(controls)
        if control_wires:
            control_wires = self._validate_wires(control_wires)
        if set(control_wires) & set(gate_wires):
            raise ValueError("Control wires must differ from the gate's wires.")
        matrix = gate_matrix(gate, len(gate_wires))

        # U rho acts on the row axes. (U rho) U^dagger then acts on the column axes with U conjugated.
        _apply_to_axes(self._tensor, matrix, gate_wires, control_wires)
        _apply_to_axes(
            self._tensor, matrix.conj(), self._column_axes(gate_wires), self._column_axes(control_wires),
        )

    def apply_channel(self, kraus_operators: Sequence[ArrayLike], *qubits: int) -> None:
        """Apply the channel rho -> sum_k K rho K^dagger to the listed qubits.

        The operators need not be unitary, but they must satisfy sum_k K^dagger K = I.
        """
        wires = self._validate_wires(qubits)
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
            _apply_to_axes(branch, operator, wires)
            _apply_to_axes(branch, operator.conj(), self._column_axes(wires))
            updated += branch
        self._tensor = updated

    def bit_flip(self, p: float, *qubits: int) -> None:
        """Flip each listed qubit independently with probability p: rho -> (1-p) rho + p X rho X."""
        check_probability(p)
        for wire in self._validate_wires(qubits):
            # X rho X swaps this qubit's 0 and 1 rows, and its 0 and 1 columns.
            flipped = np.flip(self._tensor, axis=(wire, self.n_qubits + wire))
            self._tensor = (1 - p) * self._tensor + p * flipped

    def phase_flip(self, p: float, *qubits: int) -> None:
        """Flip each listed qubit's phase independently with probability p: rho -> (1-p) rho + p Z rho Z."""
        check_probability(p)
        for wire in self._validate_wires(qubits):
            # Z rho Z negates the entries whose row and column differ on this qubit, so the average
            # scales those entries by 1 - 2p and keeps the rest.
            for row_bit, column_bit in ((0, 1), (1, 0)):
                selection = [slice(None)] * self._tensor.ndim
                selection[wire] = row_bit
                selection[self.n_qubits + wire] = column_bit
                self._tensor[tuple(selection)] *= 1 - 2 * p

    def apply_flip_noise(self, p: float, *qubits: int) -> dict[int, str]:
        """Apply a bit flip, then a phase flip, to each listed qubit, each with probability p. No qubits means every qubit.

        This is the exact average over the random flips that QuantumState.apply_flip_noise draws.
        No flip is drawn, so it reports none.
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
        if basis == "computational" and not qubits:
            return self._normalized(self.probabilities)
        reduced = self.density_matrix(*wires)
        if basis == "hadamard":
            wire_count = len(wires)
            tensor = reduced.reshape((2,) * (2 * wire_count))
            hadamard = gate_matrix("H", 1)
            for wire in range(wire_count):
                _apply_to_axes(tensor, hadamard, (wire,))
                _apply_to_axes(tensor, hadamard, (wire_count + wire,))
        return self._normalized(np.real(np.diag(reduced)))

    def sample(self, *qubits: int, basis: Basis | None = None) -> str:
        """Draw an outcome for the listed qubits (all if none) without changing the state.

        In the Hadamard basis, 0 means |+> and 1 means |->.
        """
        probabilities = self.probabilities_of(*qubits, basis=self._basis if basis is None else basis)
        outcome = int(self._rng.choice(probabilities.size, p=probabilities))
        return format(outcome, f"0{len(self._measured_wires(qubits))}b")

    def measure(self, *qubits: int, basis: Basis | None = None) -> str:
        """Measure the listed qubits (all if none) and collapse the state onto the outcome.

        The other qubits keep their conditional state. In the Hadamard basis, 0 means |+> and 1 means |->.
        """
        basis = self._basis if basis is None else basis
        check_basis(basis)
        wires = self._measured_wires(qubits)

        # H maps the Hadamard basis onto the computational basis, so measure there and map back.
        if basis == "hadamard":
            self._apply_hadamard(wires)
        probabilities = self._normalized(np.real(np.diag(self.density_matrix(*wires))))
        outcome = int(self._rng.choice(probabilities.size, p=probabilities))
        bits = format(outcome, f"0{len(wires)}b")

        for wire, bit in zip(wires, bits):
            for axis in (wire, self.n_qubits + wire):
                selection = [slice(None)] * self._tensor.ndim
                selection[axis] = 1 - int(bit)
                self._tensor[tuple(selection)] = 0
        self._tensor /= self.trace

        if basis == "hadamard":
            self._apply_hadamard(wires)
        return bits

    def fidelity(self, target: "QuantumState | DensityMatrixState | ArrayLike", *qubits: int) -> float:
        """Return the fidelity F = (Tr sqrt(sqrt(rho) sigma sqrt(rho)))^2 with a target state.

        The target can be a QuantumState, a state vector, a DensityMatrixState or a density matrix.
        With qubits listed, rho is the reduced matrix of those qubits and the target must match their count.
        F is 1 for identical states and 0 for orthogonal ones. For a pure target it equals <psi|rho|psi>.
        """
        wires = self._validate_wires(qubits) if qubits else tuple(range(self.n_qubits))
        size = 2 ** len(wires)
        rho = self.density_matrix(*qubits)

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
            value = np.sum(np.sqrt(np.clip(eigenvalues, 0, None))) ** 2
        else:
            raise ValueError("The target must be a state vector or a density matrix.")
        return float(min(max(value, 0.0), 1.0))

    @staticmethod
    def _check_matrix(matrix, size):
        if (matrix.shape != (size, size) or not np.isfinite(matrix).all()
                or not np.allclose(matrix, matrix.conj().T, atol=1e-8, rtol=0)
                or not np.isclose(np.trace(matrix), 1, atol=1e-8, rtol=0)):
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

    def _apply_hadamard(self, wires: tuple[int, ...]) -> None:
        for wire in wires:
            self.apply_gate("H", wire)

    def _measured_wires(self, qubits: tuple[int, ...]) -> tuple[int, ...]:
        return self._validate_wires(qubits) if qubits else tuple(range(self.n_qubits))

    @staticmethod
    def _normalized(probabilities: NDArray[np.float64]) -> NDArray[np.float64]:
        probabilities = np.clip(probabilities, 0, None)
        return probabilities / probabilities.sum()

    def _validate_wires(self, qubits: tuple[int, ...]) -> tuple[int, ...]:
        try:
            wires = tuple(index(qubit) for qubit in qubits)
        except TypeError:
            raise ValueError("Gate wires must be integer indices.") from None
        if not wires or any(wire < 0 or wire >= self.n_qubits for wire in wires):
            raise ValueError("Gate wires must be within the register.")
        if len(set(wires)) != len(wires):
            raise ValueError("Gate wires must be distinct.")
        return wires
