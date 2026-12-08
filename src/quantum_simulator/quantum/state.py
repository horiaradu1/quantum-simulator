"""Pure-state amplitudes, unitary evolution and projective measurement."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Literal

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

MAX_STATE_QUBITS = LIMITS.max_state_qubits

type Basis = Literal["computational", "hadamard"]
BASES: tuple[Basis, ...] = ("computational", "hadamard")


def check_basis(basis: object) -> None:
    if basis not in BASES:
        raise ValueError('The basis must be "computational" or "hadamard".')


def check_probability(p: object) -> None:
    if isinstance(p, bool) or not isinstance(p, (int, float)) or not 0 <= p <= 1:
        raise ValueError("The noise probability p must be a number from 0 to 1.")


@dataclass(frozen=True, slots=True)
class Outcome:
    """One computational basis label and its amplitude and probability."""

    basis: str
    amplitude: complex
    probability: float

    @property
    def magnitude(self) -> float:
        return abs(self.amplitude)


class QuantumState:
    """An n-qubit state vector with q0 as the leftmost basis bit."""

    def __init__(self, n_qubits: int, *, rng: np.random.Generator | None = None, basis: Basis = "computational"):
        n_qubits = register_width(n_qubits, MAX_STATE_QUBITS, "A state vector")
        check_basis(basis)
        self._basis = basis
        self._n_qubits = n_qubits
        self._rng = rng if rng is not None else np.random.default_rng()
        self._amplitudes = np.zeros(2**n_qubits, dtype=np.complex128)
        self._amplitudes[0] = 1

    @property
    def measurement_basis(self) -> Basis:
        return self._basis

    @property
    def n_qubits(self) -> int:
        return self._n_qubits

    @property
    def amplitudes(self) -> NDArray[np.complex128]:
        """Return a copy of the amplitudes in computational basis order."""
        return self._amplitudes.copy()

    @property
    def probabilities(self) -> NDArray[np.float64]:
        return np.abs(self._amplitudes) ** 2

    def bloch_vector(self, wire: int) -> tuple[float, float, float]:
        """Return the Bloch coordinates of one wire."""
        return bloch.bloch_vector(self, wire)

    def density_matrix(self, wire: int | None = None, *other_wires: int) -> NDArray[np.complex128]:
        """Return |psi><psi|, or the reduced matrix of the listed wires with every other wire traced out.

        The rows and columns of a reduced matrix follow the listed wire order, as in DensityMatrixState.
        """
        if wire is None and not other_wires:
            return np.outer(self._amplitudes, self._amplitudes.conj())
        wires = validate_wires((wire, *other_wires), self.n_qubits)
        groups = self._measurement_groups(wires, "computational")
        # Summing A[i, k] A[j, k]* over spectator bits k traces them out of |psi><psi|.
        return groups @ groups.conj().T

    def initialize(self, bits: str | Iterable[int]) -> None:
        """Reset the register to a computational basis state."""
        position = basis_index(bits, self.n_qubits)
        self._amplitudes.fill(0)
        self._amplitudes[position] = 1

    def apply_gate(self, gate: str | ArrayLike, *qubits: int, controls: Iterable[int] = ()) -> None:
        """Apply a unitary in target-wire order wherever every extra control is 1."""
        targets, controls = gate_wires(qubits, controls, self.n_qubits)
        matrix = gate_matrix(gate, len(targets))
        tensor = self._amplitudes.reshape((2,) * self.n_qubits)
        if controls:
            tensor = select_bits(tensor, ((wire, 1) for wire in controls))
        apply_to_axes(tensor, matrix, targets)

    @classmethod
    def from_amplitudes(cls, amplitudes: ArrayLike, **settings) -> "QuantumState":
        """Construct a state from normalized amplitudes in computational basis order."""
        vector = np.asarray(amplitudes, dtype=np.complex128)
        if vector.ndim != 1 or vector.size < 2 or vector.size & (vector.size - 1):
            raise ValueError("Expected a power-of-two state vector.")
        if not np.isclose(np.linalg.norm(vector), 1, rtol=0, atol=1e-8):
            raise ValueError("Expected a normalized state vector.")
        state = cls(vector.size.bit_length() - 1, **settings)
        state._amplitudes = vector.copy()
        return state

    def _measurement_selection(self, qubits, basis):
        # sample("hadamard") and measure("hadamard") select that basis on every wire.
        if len(qubits) == 1 and isinstance(qubits[0], str) and basis is None:
            basis, qubits = qubits[0], ()
        if basis is None:
            basis = self._basis
        check_basis(basis)
        wires = validate_wires(qubits, self.n_qubits) if qubits else tuple(range(self.n_qubits))
        return wires, basis

    def _measurement_groups(self, wires, basis):
        """Group amplitudes by outcome (rows) and unmeasured bit pattern (columns)."""
        tensor = self._amplitudes.reshape((2,) * self.n_qubits)
        measured_first = np.moveaxis(tensor, wires, range(len(wires)))
        if basis == "hadamard":
            measured_first = measured_first.copy()
            apply_hadamards(measured_first, range(len(wires)))
        return measured_first.reshape(2**len(wires), -1)

    def probabilities_of(self, *qubits: int, basis: Basis = "computational") -> NDArray[np.float64]:
        """Return the measurement probabilities of the listed wires, or all wires if omitted."""
        wires, basis = self._measurement_selection(qubits, basis)
        groups = self._measurement_groups(wires, basis)
        return self._measurement_weights(groups)

    def sample(self, *qubits: int, basis: Basis | None = None) -> str:
        """Sample ordered wires in the selected basis, preserving the register."""
        wires, basis = self._measurement_selection(qubits, basis)
        groups = self._measurement_groups(wires, basis)
        outcome = self._draw(groups)
        return format(outcome, f"0{len(wires)}b")

    @staticmethod
    def _measurement_weights(groups):
        # Born rule summed over every unmeasured bit pattern in the outcome row.
        weights = (np.abs(groups) ** 2).sum(axis=1)
        return weights / weights.sum()

    def _draw(self, groups):
        weights = self._measurement_weights(groups)
        return self._rng.choice(len(weights), p=weights)

    def measure(self, *qubits: int, basis: Basis | None = None) -> str:
        """Project onto the selected outcome and retain every wire in its original position."""
        wires, basis = self._measurement_selection(qubits, basis)
        groups = self._measurement_groups(wires, basis)
        outcome = self._draw(groups)
        projected = np.zeros_like(groups)
        if len(wires) == self.n_qubits:
            # A full measurement fixes every bit, so the selected ket can have amplitude +1.
            projected[outcome, 0] = 1
        else:
            # Preserve relative phases among the unmeasured wires in this branch.
            branch = groups[outcome]
            projected[outcome] = branch / np.linalg.norm(branch)
        ordered = projected.reshape((2,) * self.n_qubits)
        if basis == "hadamard":
            apply_hadamards(ordered, range(len(wires)))
        self._amplitudes = np.moveaxis(ordered, range(len(wires)), wires).reshape(-1)
        return format(outcome, f"0{len(wires)}b")

    def apply_flip_noise(self, p: float, *qubits: int) -> dict[int, str]:
        """Draw independent X and Z flips in that order on each selected wire, defaulting to all wires.
        Return the nonempty flip sequence for each affected wire.
        """
        check_probability(p)
        wires = validate_wires(qubits, self.n_qubits) if qubits else range(self.n_qubits)
        flips = {}
        for wire in wires:
            drawn = ""
            if self._rng.random() < p:
                self.apply_gate("X", wire)
                drawn += "X"
            if self._rng.random() < p:
                self.apply_gate("Z", wire)
                drawn += "Z"
            if drawn:
                flips[wire] = drawn
        return flips

    def outcomes(self) -> Iterator[Outcome]:
        """Yield every computational basis outcome, including zero amplitudes."""
        probabilities = self.probabilities
        for basis_index, amplitude in enumerate(self._amplitudes):
            yield Outcome(
                basis=format(basis_index, f"0{self.n_qubits}b"),
                amplitude=complex(amplitude),
                probability=float(probabilities[basis_index]),
            )
