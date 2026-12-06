"""Define user gates and look up any gate's matrix, label and symbol in one place.

A matrix gate is given by its unitary matrix. A controlled gate adds one control wire before
the wires of an existing gate. A gate from a circuit applies a sequence of other gates to its own
wires. A rotation such as RX gets its angle from each use: a placement, an operation of a gate
from a circuit, or a controlled gate built on it.
"""

import math
import re
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum, auto
from numbers import Real
from typing import ClassVar

import numpy as np
from numpy.typing import ArrayLike, NDArray

from ..config import LIMITS
from ..quantum.gates import BUILTIN_GATE_IDS, gate_matrix, unitary_matrix
from ..quantum.state import QuantumState
from .gate_catalog import GATE_CATALOG, GateSpec, WireMark, angle_label, box_text

# A circuit can have at most this many qubits, so a manually edited file with more fails to open.
# Each simulation mode checks its own, lower limit when the circuit runs.
MAX_QUBITS = LIMITS.max_qubits
MAX_CIRCUIT_GATE_WIRES = LIMITS.max_circuit_gate_wires
MAX_MATRIX_WIRES = LIMITS.max_matrix_wires
MAX_NAME_LENGTH = 8
_GATE_NAME = re.compile(rf"[A-Za-z][A-Za-z0-9_]{{0,{MAX_NAME_LENGTH - 1}}}")


def validate_gate_name(gate_id: object) -> None:
    if not isinstance(gate_id, str) or not _GATE_NAME.fullmatch(gate_id):
        raise ValueError(
            f"Invalid gate name {gate_id!r}. Use 1 to {MAX_NAME_LENGTH} letters, digits or underscores, "
            "starting with a letter."
        )


def checked_angle(angle: object, owner: str) -> float | None:
    """Return an angle in radians as a float, or None for no angle. Raise ValueError unless it is a finite real number."""
    if angle is None:
        return None
    # JSON true and false would otherwise pass as the numbers 1 and 0.
    message = f"{owner}: the angle must be a finite number of radians."
    if isinstance(angle, bool) or not isinstance(angle, Real):
        raise ValueError(message)
    try:
        radians = float(angle)
    except OverflowError as error:
        raise ValueError(message) from error
    if not math.isfinite(radians):
        raise ValueError(message)
    return radians


class MatrixGate:
    """A user gate given by a unitary matrix."""

    kind = "matrix"

    def __init__(self, gate_id: str, matrix: ArrayLike):
        validate_gate_name(gate_id)
        try:
            entries = np.array(matrix, dtype=np.complex128)
        except (TypeError, ValueError):
            raise ValueError(f"{gate_id}: matrix entries must be numbers.") from None

        size = entries.shape[0] if entries.ndim == 2 else 0
        wire_count = size.bit_length() - 1
        if not 1 <= wire_count <= MAX_MATRIX_WIRES or size != 2**wire_count:
            raise ValueError(f"{gate_id}: expected a square gate matrix for 1 to {MAX_MATRIX_WIRES} wires.")
        try:
            self.matrix = unitary_matrix(entries, wire_count)
        except ValueError as error:
            raise ValueError(f"{gate_id}: {error}") from None
        self.gate_id = gate_id

    @property
    def wire_count(self) -> int:
        return self.matrix.shape[0].bit_length() - 1

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, MatrixGate):
            return NotImplemented
        return self.gate_id == other.gate_id and np.array_equal(self.matrix, other.matrix)

    def __repr__(self) -> str:
        return f"MatrixGate({self.gate_id!r}, wire_count={self.wire_count})"

    def to_dict(self) -> dict:
        """Write this gate definition as a dictionary."""
        from ..serialization.gate_document import definition_to_dict

        return definition_to_dict(self)


@dataclass(frozen=True)
class ControlledGate:
    """A user gate that adds one control wire before the wires of its base gate.

    A rotation base gets its angle here, so every placement applies the same rotation.
    """

    gate_id: str
    base: str
    wire_count: int
    angle: float | None = None

    kind: ClassVar[str] = "controlled"

    def __post_init__(self):
        validate_gate_name(self.gate_id)
        if not isinstance(self.base, str):
            raise ValueError(f"{self.gate_id}: the base gate must be a gate name.")
        if type(self.wire_count) is not int or self.wire_count < 2:
            raise ValueError(f"{self.gate_id}: a controlled gate acts on at least 2 wires.")
        object.__setattr__(self, "angle", checked_angle(self.angle, self.gate_id))

    def to_dict(self) -> dict:
        """Write this gate definition as a dictionary."""
        from ..serialization.gate_document import definition_to_dict

        return definition_to_dict(self)


@dataclass(frozen=True)
class GateOperation:
    """One step of a gate from a circuit: a gate, the local wires it acts on in gate order, and a rotation's angle."""

    gate: str
    wires: tuple[int, ...]
    angle: float | None = None

    def __post_init__(self):
        if not isinstance(self.gate, str):
            raise ValueError("Each operation must name a gate.")
        if not isinstance(self.wires, (list, tuple)):
            raise ValueError(f"The wires of {self.gate} must be a list of wire indices.")
        object.__setattr__(self, "wires", tuple(self.wires))
        object.__setattr__(self, "angle", checked_angle(self.angle, self.gate))


@dataclass(frozen=True)
class CircuitGate:
    """A user gate that applies other gates in order to its local wires, numbered from 0."""

    gate_id: str
    wire_count: int
    operations: tuple[GateOperation, ...]

    kind: ClassVar[str] = "circuit_gate"

    def __post_init__(self):
        validate_gate_name(self.gate_id)
        if type(self.wire_count) is not int or not 1 <= self.wire_count <= MAX_CIRCUIT_GATE_WIRES:
            raise ValueError(f"{self.gate_id}: a gate from a circuit acts on 1 to {MAX_CIRCUIT_GATE_WIRES} wires.")
        object.__setattr__(self, "operations", tuple(self.operations))
        if not self.operations:
            raise ValueError(f"{self.gate_id}: a gate from a circuit needs at least one gate placed in it.")
        for number, operation in enumerate(self.operations, start=1):
            wires = operation.wires
            in_range = all(type(wire) is int and 0 <= wire < self.wire_count for wire in wires)
            if not wires or not in_range:
                raise ValueError(
                    f"{self.gate_id}: operation {number} ({operation.gate}) needs wires from 0 to {self.wire_count - 1}."
                )
            if len(set(wires)) != len(wires):
                raise ValueError(f"{self.gate_id}: operation {number} ({operation.gate}) repeats a wire.")

    def to_dict(self) -> dict:
        """Write this gate definition as a dictionary."""
        from ..serialization.gate_document import definition_to_dict

        return definition_to_dict(self)


type GateDefinition = MatrixGate | ControlledGate | CircuitGate


class ClashChoice(Enum):
    """An answer to a name clash other than a new name."""

    USE_LOCAL = auto()


@dataclass(frozen=True)
class NameClash:
    """An incoming gate whose name is taken, a free name to suggest, and whether the local gate can stand in."""

    incoming: GateDefinition
    problem: str
    suggestion: str
    can_use_local: bool


type NameChooser = Callable[[NameClash], str | ClashChoice | None]


@dataclass(frozen=True, eq=False)
class MatrixOperation:
    """A matrix applied to target wires, only where every control wire is 1."""

    matrix: NDArray[np.complex128]
    targets: tuple[int, ...]
    controls: tuple[int, ...] = ()


@dataclass(frozen=True)
class GateImport:
    """What an import changes: the gates it adds, the incoming gates it renamed, and those replaced by local gates."""

    definitions: tuple[GateDefinition, ...]
    renames: dict[str, str] = field(default_factory=dict)
    replaced_by_local: dict[str, str] = field(default_factory=dict)

    def new_name(self, gate_id: str) -> str:
        """The name an incoming placement or reference to this gate uses after the import."""
        return self.renames.get(gate_id) or self.replaced_by_local.get(gate_id, gate_id)


def renamed(definition: GateDefinition, names: Mapping[str, str]) -> GateDefinition:
    """Return the definition with its ID and every gate it references changed according to names."""

    def new_name(gate_id: str) -> str:
        return names.get(gate_id, gate_id)

    if isinstance(definition, MatrixGate):
        return MatrixGate(new_name(definition.gate_id), definition.matrix)
    if isinstance(definition, ControlledGate):
        return ControlledGate(
            new_name(definition.gate_id), new_name(definition.base), definition.wire_count, definition.angle
        )
    operations = tuple(
        GateOperation(new_name(operation.gate), operation.wires, operation.angle)
        for operation in definition.operations
    )
    return CircuitGate(new_name(definition.gate_id), definition.wire_count, operations)


def outermost_gates(definitions: Sequence[GateDefinition]) -> list[GateDefinition]:
    """Return the definitions that no other definition in the list is built from.

    In a gate file, that is the gate the file was saved for, after the gates it uses.
    """
    used_gates = {reference for definition in definitions for reference in _references(definition)}
    return [definition for definition in definitions if definition.gate_id not in used_gates]


def _references(definition: GateDefinition) -> tuple[str, ...]:
    """The gates a definition is built from."""
    if isinstance(definition, ControlledGate):
        return (definition.base,)
    if isinstance(definition, CircuitGate):
        return tuple(operation.gate for operation in definition.operations)
    return ()


def _in_dependency_order(definitions: Iterable[GateDefinition]) -> list[GateDefinition]:
    """Order definitions so each comes after the definitions it references. Raise ValueError on a cycle."""
    by_id: dict[str, GateDefinition] = {}
    for definition in definitions:
        earlier = by_id.setdefault(definition.gate_id, definition)
        if earlier != definition:
            raise ValueError(f"Two different gates are named {definition.gate_id}.")

    ordered: list[GateDefinition] = []
    ordered_ids: set[str] = set()
    visiting: list[str] = []

    def visit(gate_id: str) -> None:
        definition = by_id.get(gate_id)
        if definition is None or gate_id in ordered_ids:
            return
        if gate_id in visiting:
            cycle = [*visiting[visiting.index(gate_id):], gate_id]
            raise ValueError(f"Gate definitions form a cycle: {' -> '.join(cycle)}.")
        visiting.append(gate_id)
        for reference in _references(definition):
            visit(reference)
        visiting.pop()
        ordered.append(definition)
        ordered_ids.add(gate_id)

    for gate_id in by_id:
        visit(gate_id)
    return ordered


class GateLibrary:
    """Built-in gates plus user definitions, in palette order."""

    def __init__(self, definitions: Iterable[GateDefinition] = ()):
        self._definitions: dict[str, GateDefinition] = {}
        for definition in _in_dependency_order(definitions):
            self._register(definition)

    @property
    def user_definitions(self) -> tuple[GateDefinition, ...]:
        return tuple(self._definitions.values())

    def copy(self) -> "GateLibrary":
        """Return a separate library with the same user gates, to try a change without making it."""
        return GateLibrary(self.user_definitions)

    def gate_ids(self) -> list[str]:
        return [*GATE_CATALOG, *self._definitions]

    def circuit_gate(self, gate_id: str) -> CircuitGate | None:
        """Return the gate from a circuit with this ID, or None if there is none."""
        definition = self._definitions.get(gate_id)
        return definition if isinstance(definition, CircuitGate) else None

    def update_circuit_gate(self, gate: CircuitGate) -> None:
        """Replace a gate from a circuit with an edited version, which every use then applies.

        Raise ValueError, changing nothing, if the name or wire count differs or the edit makes a cycle.
        """
        original = self.circuit_gate(gate.gate_id)
        if original is None or original.wire_count != gate.wire_count:
            raise ValueError("An edited gate must keep its name and wire count.")
        updated = GateLibrary(gate if definition is original else definition for definition in self.user_definitions)
        self._definitions = updated._definitions

    def __contains__(self, gate_id: object) -> bool:
        return gate_id in GATE_CATALOG or gate_id in self._definitions

    def check(self, *definitions: GateDefinition) -> None:
        """Raise ValueError if the definitions cannot be added together."""
        staging = GateLibrary(self.user_definitions)
        for definition in _in_dependency_order(definitions):
            staging._register(definition)

    def add(self, *definitions: GateDefinition) -> None:
        """Add the definitions together, in any order. If any is invalid, raise ValueError and add none."""
        self.check(*definitions)
        for definition in _in_dependency_order(definitions):
            self._register(definition)

    def check_name(self, gate_id: object) -> None:
        """Raise ValueError unless the name is valid and no gate uses it, ignoring case."""
        validate_gate_name(gate_id)
        if gate_id.upper() in BUILTIN_GATE_IDS:
            raise ValueError(f"{gate_id} is already the name of a built-in gate.")
        existing = self._find_ignoring_case(gate_id)
        if existing is not None:
            raise ValueError(f"A gate named {existing.gate_id} already exists.")

    def name_problem(self, gate_id: object) -> str | None:
        """Explain why a new gate cannot use this name, or return None if it can."""
        try:
            self.check_name(gate_id)
        except ValueError as error:
            return str(error)
        return None

    def suggest_name(self, gate_id: str) -> str:
        """Return a free name made from gate_id and a number, such as Rot2."""
        number = 2
        while True:
            suffix = str(number)
            candidate = gate_id[: MAX_NAME_LENGTH - len(suffix)] + suffix
            if self.name_problem(candidate) is None:
                return candidate
            number += 1

    def spec(self, gate_id: str) -> GateSpec:
        """Return how editors label, place and draw the gate."""
        if gate_id in GATE_CATALOG:
            return GATE_CATALOG[gate_id]
        definition = self._definition(gate_id)
        if isinstance(definition, MatrixGate):
            description = "A custom gate defined by its matrix."
            return GateSpec(gate_id, definition.wire_count, description=description)
        if isinstance(definition, CircuitGate):
            labels = [self._label(operation.gate, operation.angle) for operation in definition.operations]
            description = f"Applies {', '.join(labels)} in order."
            return GateSpec(gate_id, definition.wire_count, description=description)
        return self._controlled_spec(definition)

    def angle_problem(self, gate_id: str, angle: float | None) -> str | None:
        """Explain why a use of the gate needs an angle or must not have one, or return None if it is right."""
        takes_angle = self.spec(gate_id).takes_angle
        if takes_angle and angle is None:
            return f"{gate_id} needs an angle in radians."
        if not takes_angle and angle is not None:
            return f"{gate_id} does not take an angle."
        return None

    def is_builtin(self, gate_id: str) -> bool:
        return gate_id in GATE_CATALOG

    def dependents(self, gate_id: str) -> list[str]:
        """Return the user gates built directly from this gate."""
        return [
            definition.gate_id
            for definition in self._definitions.values()
            if gate_id in _references(definition)
        ]

    def remove(self, gate_id: str) -> None:
        """Remove a user gate. Raise ValueError if it is built in, unknown, or another gate uses it."""
        if self.is_builtin(gate_id):
            raise ValueError(f"{gate_id} is a built-in gate.")
        self._definition(gate_id)
        dependents = self.dependents(gate_id)
        if dependents:
            raise ValueError(f"{', '.join(dependents)} is built from {gate_id}.")
        del self._definitions[gate_id]

    def matrix_operations(
        self, gate_id: str, wires: Sequence[int], angle: float | None = None
    ) -> Iterator[MatrixOperation]:
        """Break a placed gate into its component matrices, binding any rotation angle.

        Controls and gates from circuits are applied one matrix at a time, so a wide gate never needs
        its full matrix.
        """
        wires = tuple(wires)
        if gate_id in GATE_CATALOG:
            yield MatrixOperation(gate_matrix(gate_id, len(wires), angle), wires)
            return
        if angle is not None:
            raise ValueError(f"{gate_id} does not take an angle.")
        definition = self._definition(gate_id)
        if isinstance(definition, MatrixGate):
            yield MatrixOperation(definition.matrix, wires)
        elif isinstance(definition, ControlledGate):
            control, *base_wires = wires
            for operation in self.matrix_operations(definition.base, base_wires, definition.angle):
                yield MatrixOperation(operation.matrix, operation.targets, (control, *operation.controls))
        else:
            for operation in definition.operations:
                # Local wire i of a gate from a circuit is the i-th wire it is placed on.
                register_wires = tuple(wires[local_wire] for local_wire in operation.wires)
                yield from self.matrix_operations(operation.gate, register_wires, operation.angle)

    def matrix(self, gate_id: str) -> NDArray[np.complex128]:
        """Return the gate's full matrix. It has 4^wires entries, so use it only for small gates."""
        if gate_id in GATE_CATALOG:
            return gate_matrix(gate_id, GATE_CATALOG[gate_id].wire_count)
        definition = self._definition(gate_id)
        if isinstance(definition, MatrixGate):
            return definition.matrix

        # Column j of the matrix is the state the gate makes from basis input j.
        wire_count = definition.wire_count
        operations = list(self.matrix_operations(gate_id, range(wire_count)))
        columns = []
        for basis_index in range(2**wire_count):
            state = QuantumState(wire_count)
            state.initialize(format(basis_index, f"0{wire_count}b"))
            for operation in operations:
                state.apply_gate(operation.matrix, *operation.targets, controls=operation.controls)
            columns.append(state.amplitudes)
        matrix = np.column_stack(columns)
        matrix.setflags(write=False)
        return matrix

    def definitions_for(self, gate_ids: Iterable[str]) -> tuple[GateDefinition, ...]:
        """Return the user definitions these gates need, each once, after the gates it uses."""
        needed: dict[str, GateDefinition] = {}
        for gate_id in gate_ids:
            self._collect(gate_id, needed)
        return tuple(needed.values())

    def plan_import(
        self, definitions: Sequence[GateDefinition], choose_name: NameChooser | None = None
    ) -> GateImport | None:
        """Work out how to add definitions from a file or circuit, without changing this library.

        An incoming gate identical to a local one, including its dependencies, reuses the local
        gate. When an incoming gate's name is taken, choose_name gives it a new name or, if the
        local gate of that name has the same wire count, uses the local gate instead. Every
        incoming reference follows either choice. Without choose_name, a taken name raises
        ValueError. Return None if choose_name cancels.
        """
        GateLibrary(definitions)
        staging = GateLibrary(self.user_definitions)
        renames: dict[str, str] = {}
        replaced_by_local: dict[str, str] = {}
        added = []
        for incoming in _in_dependency_order(definitions):
            definition = renamed(incoming, renames | replaced_by_local)
            local = staging._find_ignoring_case(definition.gate_id)
            if local == definition:
                continue

            choice = staging._settle_clash(definition, choose_name)
            if choice is None:
                return None
            if choice is ClashChoice.USE_LOCAL:
                replaced_by_local[incoming.gate_id] = local.gate_id
                continue
            if choice != definition.gate_id:
                renames[incoming.gate_id] = choice
                definition = renamed(incoming, renames | replaced_by_local)
            staging._register(definition)
            added.append(definition)
        return GateImport(tuple(added), renames, replaced_by_local)

    def _settle_clash(self, definition: GateDefinition, choose_name: NameChooser | None) -> str | ClashChoice | None:
        """Return a free name for an incoming definition, USE_LOCAL, or None if the user cancels."""
        gate_id = definition.gate_id
        problem = self.name_problem(gate_id)
        local = self._find_ignoring_case(gate_id)
        can_use_local = local is not None and local.wire_count == definition.wire_count
        while problem is not None:
            if choose_name is None:
                raise ValueError(problem)
            clash = NameClash(definition, problem, self.suggest_name(definition.gate_id), can_use_local)
            choice = choose_name(clash)
            if choice is None or (choice is ClashChoice.USE_LOCAL and can_use_local):
                return choice
            gate_id = choice
            problem = self.name_problem(gate_id)
        return gate_id

    def _collect(self, gate_id: str, needed: dict[str, GateDefinition]) -> None:
        definition = self._definitions.get(gate_id)
        if definition is None or gate_id in needed:
            return
        for reference in _references(definition):
            self._collect(reference, needed)
        needed[gate_id] = definition

    @staticmethod
    def _label(gate_id: str, angle: float | None = None) -> str:
        # A custom gate is labelled with its ID.
        label = GATE_CATALOG[gate_id].label if gate_id in GATE_CATALOG else gate_id
        return label if angle is None else angle_label(label, angle)

    def _definition(self, gate_id: str) -> GateDefinition:
        try:
            return self._definitions[gate_id]
        except KeyError:
            raise ValueError(f"Unknown gate {gate_id!r}.") from None

    def _controlled_spec(self, definition: ControlledGate) -> GateSpec:
        base = self.spec(definition.base)
        gate_id = definition.gate_id
        wire_count = base.wire_count + 1
        base_wires = "the last wire" if base.wire_count == 1 else f"the last {base.wire_count} wires"
        base_label = self._label(definition.base, definition.angle)
        description = f"Applies {base_label} to {base_wires} when the control is 1."

        if base.symbols is not None:
            return GateSpec(gate_id, wire_count, (WireMark.CONTROL, *base.symbols), description)
        if base.wire_count == 1:
            symbol = box_text(base.label, definition.angle)
            return GateSpec(gate_id, wire_count, (WireMark.CONTROL, symbol), description)
        # A multi-wire base keeps its box, and the new control adds a dot before it.
        return GateSpec(
            gate_id, wire_count, description=description,
            control_count=base.control_count + 1, box_label=base.box_label or base.label,
        )

    def _register(self, definition: GateDefinition) -> None:
        if not isinstance(definition, (MatrixGate, ControlledGate, CircuitGate)):
            raise ValueError("Gate definitions must be matrix gates, controlled gates or gates from circuits.")
        gate_id = definition.gate_id
        # Opening a circuit again may repeat a definition the library already has.
        if self._find_ignoring_case(gate_id) == definition:
            return
        self.check_name(gate_id)

        if isinstance(definition, ControlledGate):
            if definition.base not in self:
                raise ValueError(f"{gate_id} controls an unknown gate {definition.base!r}.")
            expected_wires = self.spec(definition.base).wire_count + 1
            if definition.wire_count != expected_wires:
                raise ValueError(f"{gate_id} acts on {expected_wires} wires: one control plus {definition.base}.")
            angle_problem = self.angle_problem(definition.base, definition.angle)
            if angle_problem is not None:
                raise ValueError(f"{gate_id}: {angle_problem}")
        elif isinstance(definition, CircuitGate):
            self._check_operations(definition)
        self._definitions[gate_id] = definition

    def _check_operations(self, definition: CircuitGate) -> None:
        for number, operation in enumerate(definition.operations, start=1):
            location = f"{definition.gate_id}: operation {number}"
            if operation.gate not in self:
                raise ValueError(f"{location} uses an unknown gate {operation.gate!r}.")
            expected_wires = self.spec(operation.gate).wire_count
            if len(operation.wires) != expected_wires:
                raise ValueError(
                    f"{location}: {operation.gate} acts on {expected_wires} wire(s), not {len(operation.wires)}."
                )
            angle_problem = self.angle_problem(operation.gate, operation.angle)
            if angle_problem is not None:
                raise ValueError(f"{location}: {angle_problem}")

    def _find_ignoring_case(self, gate_id: str) -> GateDefinition | None:
        for definition in self._definitions.values():
            if definition.gate_id.upper() == gate_id.upper():
                return definition
        return None
