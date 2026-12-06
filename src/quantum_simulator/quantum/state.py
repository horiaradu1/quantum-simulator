"""QuantumState applies gates and measures a register.

Outcome describes one basis state's amplitude and probability.
"""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from operator import index
from typing import Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray

from ..config import LIMITS
from . import bloch
from .gates import gate_matrix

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
    """The bitstring, amplitude, and probability of one computational basis state.

    The dataclass generates the constructor and equality from the fields below.
    `frozen=True` makes the fields read-only, and `slots=True` saves memory per row.
    """

    basis: str
    amplitude: complex
    probability: float

    @property
    def magnitude(self) -> float:
        """Compute the absolute value on access. `@property` makes this method read like a field."""
        return abs(self.amplitude)


class QuantumState:
    """An n-qubit state vector with qubit 0 as the leftmost basis bit.

    The order is big-endian. Quirk and Qiskit are little-endian, so reverse their bitstrings.
    """

    def __init__(self, n_qubits: int, *, rng: np.random.Generator | None = None, basis: Basis = "computational"):
        try:
            n_qubits = index(n_qubits)
        except TypeError:
            raise ValueError("The qubit count must be a positive integer.") from None
        if n_qubits < 1:
            raise ValueError("The qubit count must be a positive integer.")
        if n_qubits > MAX_STATE_QUBITS:
            raise ValueError(f"A state vector supports at most {MAX_STATE_QUBITS} qubits, not {n_qubits}.")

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
        """Return a copy so an inspection of `state.amplitudes` cannot change the register."""
        return self._amplitudes.copy()

    @property
    def probabilities(self) -> NDArray[np.float64]:
        return np.abs(self._amplitudes) ** 2

    def bloch_vector(self, wire: int) -> tuple[float, float, float]:
        """Return the Bloch coordinates of one wire."""
        return bloch.bloch_vector(self, wire)

    def density_matrix(self, wire: int) -> NDArray[np.complex128]:
        """Return one wire's reduced matrix, tracing out the other wires."""
        wires = self._validate_wires((wire,))
        _, groups = self._measurement_groups(wires, "computational")
        return groups @ groups.conj().T

    def initialize(self, bits: str | Iterable[int]) -> None:
        """Reset the register to a computational basis state."""
        if not isinstance(bits, str):
            try:
                values = tuple(index(bit) for bit in bits)
            except TypeError:
                raise ValueError("Basis bits must be 0 or 1.") from None
            if any(bit not in (0, 1) for bit in values):
                raise ValueError("Basis bits must be 0 or 1.")
            bits = "".join(str(bit) for bit in values)

        if len(bits) != self.n_qubits or any(bit not in "01" for bit in bits):
            raise ValueError(f"Provide exactly {self.n_qubits} basis bits (0 or 1).")

        amplitudes = np.zeros_like(self._amplitudes)
        amplitudes[int(bits, 2)] = 1
        self._amplitudes = amplitudes

    def apply_gate(self, gate: str | ArrayLike, *qubits: int, controls: Iterable[int] = ()) -> None:
        """Apply a named gate or unitary matrix in the given wire order.

        Controlled gates such as CNOT and CY take the control first, CNOT10
        takes it second, and Toffoli takes both controls before the target.
        A matrix within 1e-4 of unitary is replaced by the nearest unitary.
        With control wires, the gate acts only where every control is 1, so a
        controlled gate never needs its full matrix.
        """
        gate_wires = self._validate_wires(qubits)
        control_wires = tuple(controls)
        if control_wires:
            control_wires = self._validate_wires(control_wires)
        if set(control_wires) & set(gate_wires):
            raise ValueError("Control wires must differ from the gate's wires.")
        matrix = gate_matrix(gate, len(gate_wires))

        amplitudes_by_wire = self._amplitudes.reshape((2,) * self.n_qubits)
        selection = tuple(1 if wire in control_wires else slice(None) for wire in range(self.n_qubits))
        affected = amplitudes_by_wire[selection]
        target_axes = tuple(wire - sum(control < wire for control in control_wires) for wire in gate_wires)

        leading_axes = tuple(range(len(target_axes)))
        gate_wires_first = np.moveaxis(affected, target_axes, leading_axes)
        amplitude_groups = gate_wires_first.reshape(matrix.shape[1], -1)
        updated_groups = np.dot(matrix, amplitude_groups)

        updated_by_wire = updated_groups.reshape(gate_wires_first.shape)
        amplitudes_by_wire[selection] = np.moveaxis(updated_by_wire, leading_axes, target_axes)
        self._amplitudes = amplitudes_by_wire.reshape(-1)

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
        if len(qubits) == 1 and isinstance(qubits[0], str) and basis is None:
            basis, qubits = qubits[0], ()
        if basis is None:
            basis = self._basis
        check_basis(basis)
        wires = self._validate_wires(qubits) if qubits else tuple(range(self.n_qubits))
        return wires, basis

    def _measurement_groups(self, wires, basis):
        tensor = self._amplitudes.reshape((2,) * self.n_qubits)
        axes = wires + tuple(axis for axis in range(self.n_qubits) if axis not in wires)
        groups = tensor.transpose(axes).reshape(2**len(wires), -1)
        if basis == "hadamard":
            groups = self._rotate_groups(groups, len(wires))
        return axes, groups

    @staticmethod
    def _rotate_groups(groups, wire_count):
        tensor = groups.reshape((2,) * wire_count + (-1,)).copy()
        for wire in range(wire_count):
            pairs = np.moveaxis(tensor, wire, 0)
            zero, one = pairs.copy()
            pairs[0] = (zero + one) / np.sqrt(2)
            pairs[1] = (zero - one) / np.sqrt(2)
        return tensor.reshape(groups.shape)

    def probabilities_of(self, *qubits: int, basis: Basis = "computational") -> NDArray[np.float64]:
        """Return the measurement probabilities of the listed wires, or all wires if omitted."""
        wires, basis = self._measurement_selection(qubits, basis)
        _, groups = self._measurement_groups(wires, basis)
        return self._measurement_weights(groups)

    def sample(self, *qubits: int, basis: Basis | None = None) -> str:
        """Sample ordered wires in the selected basis, preserving the register."""
        wires, basis = self._measurement_selection(qubits, basis)
        _, groups = self._measurement_groups(wires, basis)
        return self._draw(groups, len(wires))

    @staticmethod
    def _measurement_weights(groups):
        weights = (np.abs(groups) ** 2).sum(axis=1)
        return weights / weights.sum()

    def _draw(self, groups, width):
        weights = self._measurement_weights(groups)
        outcome = self._rng.choice(len(weights), p=weights)
        return format(outcome, f"0{width}b")

    def measure(self, *qubits: int, basis: Basis | None = None) -> str:
        """Project onto the selected outcome and retain every wire in its original position."""
        wires, basis = self._measurement_selection(qubits, basis)
        axes, groups = self._measurement_groups(wires, basis)
        bits = self._draw(groups, len(wires))
        outcome = int(bits, 2)
        projected = np.zeros_like(groups)
        if len(wires) == self.n_qubits:
            projected[outcome, 0] = 1
        else:
            branch = groups[outcome]
            projected[outcome] = branch / np.linalg.norm(branch)
        if basis == "hadamard":
            projected = self._rotate_groups(projected, len(wires))
        ordered = projected.reshape((2,) * self.n_qubits)
        self._amplitudes = ordered.transpose(np.argsort(axes)).reshape(-1)
        return bits

    def apply_flip_noise(self, p: float, *qubits: int) -> dict[int, str]:
        """Flip each listed qubit's bit (X), then its phase (Z), each with probability p. No qubits means every qubit.

        Return the flips drawn: each flipped wire's X, Z or XZ, in the order applied.
        """
        check_probability(p)
        wires = self._validate_wires(qubits) if qubits else range(self.n_qubits)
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
                basis=self._basis_label(basis_index),
                amplitude=complex(amplitude),
                probability=float(probabilities[basis_index]),
            )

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

    def _basis_label(self, basis_index: int) -> str:
        return format(basis_index, f"0{self.n_qubits}b")
