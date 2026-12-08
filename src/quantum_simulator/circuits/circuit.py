"""Describe and validate the gates placed in a circuit."""

import cmath
import math
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from .gate_library import (
    MAX_QUBITS,
    GateDefinition,
    GateLibrary,
    GateOperation,
    checked_angle,
)

_NORMALIZATION_TOLERANCE = 1e-8


def validate_cell(step: int, wire: int, qubits: int) -> None:
    """Check a column and wire before accepting a placement."""
    if type(step) is not int or step < 0:
        raise ValueError("A column index must be a nonnegative integer.")
    if type(wire) is not int or not 0 <= wire < qubits:
        raise ValueError(f"columns[{step}]: wire indices must be integers from 0 to {qubits - 1}.")


@dataclass(frozen=True)
class PlacedGate:
    """A gate's circuit column, catalog ID, wires in gate order, and a rotation's angle in radians."""

    step: int
    name: str
    wires: tuple[int, ...]
    angle: float | None = None

    def __post_init__(self):
        object.__setattr__(self, "angle", checked_angle(self.angle, f"columns[{self.step}]: {self.name}"))

    @property
    def wire_span(self) -> range:
        """Rows crossed by the gate's symbol."""
        return range(min(self.wires), max(self.wires) + 1)

    def overlaps(self, other: "PlacedGate") -> bool:
        if self.step != other.step:
            return False
        first = self.wire_span
        second = other.wire_span
        return first.start < second.stop and second.start < first.stop


@dataclass(frozen=True)
class Superposition:
    """A wire's starting state alpha|0> + beta|1>, which replaces the wire's bit in the circuit's initial bits.

    The amplitudes must be normalized, so |alpha|^2 + |beta|^2 = 1.
    """

    wire: int
    alpha: complex
    beta: complex

    def __post_init__(self):
        if type(self.wire) is not int or self.wire < 0:
            raise ValueError("A superposition wire must be a non-negative integer.")
        try:
            alpha, beta = complex(self.alpha), complex(self.beta)
        except (TypeError, ValueError):
            raise ValueError(f"The amplitudes of q{self.wire} must be numbers.") from None
        if not (cmath.isfinite(alpha) and cmath.isfinite(beta)):
            raise ValueError(f"The amplitudes of q{self.wire} must be finite numbers.")
        norm_squared = abs(alpha) ** 2 + abs(beta) ** 2
        if abs(norm_squared - 1) > _NORMALIZATION_TOLERANCE:
            raise ValueError(
                f"The amplitudes of q{self.wire} must satisfy |alpha|^2 + |beta|^2 = 1, not {norm_squared:g}."
            )
        object.__setattr__(self, "alpha", alpha)
        object.__setattr__(self, "beta", beta)

    @classmethod
    def normalized(cls, wire: int, alpha: complex, beta: complex) -> "Superposition":
        """Scale the amplitudes to unit length. Raise ValueError if both are zero or not finite."""
        alpha, beta = complex(alpha), complex(beta)
        length = math.hypot(abs(alpha), abs(beta))
        if length == 0 or not math.isfinite(length):
            raise ValueError(f"The amplitudes of q{wire} must be finite and not both zero.")
        return cls(wire, alpha / length, beta / length)

    @property
    def bloch_angles(self) -> tuple[float, float]:
        """The polar angle theta and relative phase phi of cos(theta/2)|0> + e^(i phi) sin(theta/2)|1>.

        The state equals this up to a global phase, so Ry(theta) and then Rz(phi) prepare it from |0>.
        The phase is 0 when either amplitude is 0, because it has no meaning there.
        """
        theta = 2 * math.atan2(abs(self.beta), abs(self.alpha))
        if self.alpha == 0 or self.beta == 0:
            return theta, 0.0
        return theta, cmath.phase(self.beta / self.alpha)

    @property
    def preparation_matrix(self) -> NDArray[np.complex128]:
        """A unitary that turns |0> into this state: its first column holds alpha and beta."""
        return np.array([
            [self.alpha, -self.beta.conjugate()],
            [self.beta,   self.alpha.conjugate()],
        ], dtype=complex)


def execution_order(gates: Iterable[PlacedGate]) -> list[PlacedGate]:
    """Order gates by column. Gates in the same column keep their placement order."""
    return sorted(gates, key=lambda gate: gate.step)


def place_in_columns(operations: Iterable[GateOperation], qubits: int) -> tuple[PlacedGate, ...]:
    """Place each operation, in order, in the first column after every earlier operation that crosses its wires."""
    next_free_column = [0] * qubits
    placements = []
    for operation in operations:
        span = range(min(operation.wires), max(operation.wires) + 1)
        column = max(next_free_column[wire] for wire in span)
        for wire in span:
            next_free_column[wire] = column + 1
        placements.append(PlacedGate(column, operation.gate, operation.wires, operation.angle))
    return tuple(placements)


@dataclass(frozen=True)
class Circuit:
    """A validated register, starting bits and placed gates with their custom definitions.

    A wire listed in initial_superpositions starts in its superposition instead of its bit.
    """

    qubits: int
    initial_bits: str
    gates: tuple[PlacedGate, ...] = ()
    column_count: int | None = None
    definitions: tuple[GateDefinition, ...] = ()
    initial_superpositions: tuple[Superposition, ...] = ()

    def __post_init__(self):
        self._check_register()
        library = self.gate_library()
        for gate in self.gates:
            self._check_gate(gate, library)
        self._check_overlaps()

        occupied_columns = max((gate.step + 1 for gate in self.gates), default=0)
        if self.column_count is None:
            object.__setattr__(self, "column_count", occupied_columns)
        elif type(self.column_count) is not int or self.column_count < occupied_columns:
            raise ValueError("The column count must be a nonnegative integer covering every gate.")

    def gate_library(self) -> GateLibrary:
        """Return the built-in gates plus this circuit's definitions."""
        return GateLibrary(self.definitions)

    def execution_order(self) -> list[PlacedGate]:
        """Order gates by column. Gates in the same column keep their placement order."""
        return execution_order(self.gates)

    def to_dict(self) -> dict:
        from ..serialization.circuit_document import circuit_to_dict

        return circuit_to_dict(self)

    @classmethod
    def from_dict(cls, document: object) -> "Circuit":
        from ..serialization.circuit_document import circuit_from_dict

        return circuit_from_dict(document, circuit_class=cls)

    def _check_register(self) -> None:
        if type(self.qubits) is not int or not 1 <= self.qubits <= MAX_QUBITS:
            raise ValueError(f'"qubits" must be an integer from 1 to {MAX_QUBITS}.')
        is_bit_string = isinstance(self.initial_bits, str) and set(self.initial_bits) <= {"0", "1"}
        if not is_bit_string or len(self.initial_bits) != self.qubits:
            raise ValueError(f'"initial_bits" must be {self.qubits} characters, each 0 or 1.')
        self._check_superpositions()

    def _check_superpositions(self) -> None:
        if not all(isinstance(superposition, Superposition) for superposition in self.initial_superpositions):
            raise ValueError('"superpositions" must be a list of superpositions.')
        wires = [superposition.wire for superposition in self.initial_superpositions]
        if any(wire >= self.qubits for wire in wires):
            raise ValueError(f"Superposition wires must be integers from 0 to {self.qubits - 1}.")
        if len(set(wires)) != len(wires):
            raise ValueError("Each wire can have only one superposition.")
        ordered = sorted(self.initial_superpositions, key=lambda superposition: superposition.wire)
        object.__setattr__(self, "initial_superpositions", tuple(ordered))

    def _check_gate(self, gate: PlacedGate, library: GateLibrary) -> None:
        location = f"columns[{gate.step}]"
        if gate.name not in library:
            raise ValueError(f"{location}: unknown gate {gate.name!r}.")
        wire_count = library.spec(gate.name).wire_count
        if len(gate.wires) != wire_count:
            raise ValueError(f"{location}: {gate.name} acts on {wire_count} wire(s), not {len(gate.wires)}.")
        for wire in gate.wires:
            validate_cell(gate.step, wire, self.qubits)
        if len(set(gate.wires)) != len(gate.wires):
            raise ValueError(f"{location}: gate wires must be distinct.")
        angle_problem = library.angle_problem(gate.name, gate.angle)
        if angle_problem is not None:
            raise ValueError(f"{location}: {angle_problem}")

    def _check_overlaps(self) -> None:
        columns: dict[int, list[PlacedGate]] = {}
        for gate in self.gates:
            column = columns.setdefault(gate.step, [])
            for earlier_gate in column:
                if gate.overlaps(earlier_gate):
                    raise ValueError(
                        f"columns[{gate.step}]: {earlier_gate.name} and {gate.name} cross the same wires."
                    )
            column.append(gate)
