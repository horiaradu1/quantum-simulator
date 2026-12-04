"""QuantumState applies gates and measures a register.

Outcome describes one basis state's amplitude and probability.
"""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from operator import index
from typing import Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray

from .gates import gate_matrix

MAX_STATE_QUBITS = 20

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

    def __init__(self, n_qubits: int, *, rng: np.random.Generator | None = None):
        try:
            n_qubits = index(n_qubits)
        except TypeError:
            raise ValueError("The qubit count must be a positive integer.") from None
        if n_qubits < 1:
            raise ValueError("The qubit count must be a positive integer.")
        if n_qubits > MAX_STATE_QUBITS:
            raise ValueError(f"A state vector supports at most {MAX_STATE_QUBITS} qubits, not {n_qubits}.")

        self._n_qubits = n_qubits
        self._rng = rng if rng is not None else np.random.default_rng()
        self._amplitudes = np.zeros(2**n_qubits, dtype=np.complex128)
        self._amplitudes[0] = 1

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

    def sample(self, basis: Basis = "computational") -> str:
        """Draw an outcome in the chosen basis without changing the state."""
        probabilities = np.abs(self._amplitudes_in(basis)) ** 2
        probabilities /= probabilities.sum()
        basis_index = self._rng.choice(probabilities.size, p=probabilities)
        return self._basis_label(basis_index)

    def measure(self, basis: Basis = "computational") -> str:
        """Measure the entire register in the chosen basis and collapse it onto the outcome's basis state."""
        # TODO Measure selected qubits only (task B7). DensityMatrixState.measure already can.
        outcome = self.sample(basis)
        self.initialize(outcome)
        if basis == "hadamard":
            self._apply_hadamard_to_all()
        return outcome

    def apply_flip_noise(self, p: float) -> None:
        """Flip each qubit's bit (X), then its phase (Z), each with probability p."""
        check_probability(p)
        for wire in range(self.n_qubits):
            if self._rng.random() < p:
                self.apply_gate("X", wire)
            if self._rng.random() < p:
                self.apply_gate("Z", wire)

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

    def _amplitudes_in(self, basis: Basis) -> NDArray[np.complex128]:
        """Amplitudes indexed by the outcomes of the chosen basis, computed without changing the register."""
        check_basis(basis)
        if basis == "computational":
            return self._amplitudes
        rotated = QuantumState(self.n_qubits)
        rotated._amplitudes = self.amplitudes
        rotated._apply_hadamard_to_all()
        return rotated._amplitudes

    def _apply_hadamard_to_all(self) -> None:
        """H maps |+⟩ and |−⟩ to |0⟩ and |1⟩, and back."""
        for wire in range(self.n_qubits):
            self.apply_gate("H", wire)

    def _basis_label(self, basis_index: int) -> str:
        return format(basis_index, f"0{self.n_qubits}b")
