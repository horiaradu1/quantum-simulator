"""Describe and validate the gates placed in a circuit."""

from collections.abc import Iterable
from dataclasses import dataclass

from .gate_library import (
    MAX_QUBITS,
    GateDefinition,
    GateLibrary,
    GateOperation,
    checked_angle,
)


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
    """A validated register, starting bits and placed gates with their custom definitions."""

    qubits: int
    initial_bits: str
    gates: tuple[PlacedGate, ...] = ()
    column_count: int | None = None
    definitions: tuple[GateDefinition, ...] = ()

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
