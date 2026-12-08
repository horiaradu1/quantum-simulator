"""Apply circuit editing rules for any frontend."""

import logging
from collections.abc import Callable, Iterable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor, wait
from copy import deepcopy
from dataclasses import replace
from enum import Enum, auto
from pathlib import Path
from time import perf_counter

from ..circuits.circuit import (
    Circuit,
    PlacedGate,
    Superposition,
    execution_order,
    validate_cell,
)
from ..circuits.gate_library import (
    CircuitGate,
    GateDefinition,
    GateImport,
    GateLibrary,
    GateOperation,
    NameChooser,
    outermost_gates,
)
from ..quantum import SimulatedState
from ..quantum.state import Basis
from ..simulation.runner import apply_gates, prepare_state
from ..simulation.settings import RunSettings, with_drawn_seed
from ..simulation.simulators import QUIKQUAK, Action, Simulator, run_on
from .result_history import RecordedMeasurement, ResultHistory

logger = logging.getLogger(__name__)

_DEFAULT_GATE = "H"
_WORKER_WAIT_SECONDS = 0.005


class Placement(Enum):
    """What happened when the user chose a wire for the selected gate."""

    WAITING = auto()
    PLACED = auto()
    REPEATED_WIRE = auto()
    BLOCKED = auto()
    NEEDS_ANGLE = auto()


class EditorSession:
    """Manage circuit edits, pending placements and run history. The simulator choice persists across documents.

    The initial bits live in the frontend, but the wires that start in a superposition live here.
    """

    def __init__(self, qubits: int):
        self.qubits = qubits
        self.gates: list[PlacedGate] = []
        self.superpositions: tuple[Superposition, ...] = ()
        self.selected_gate = _DEFAULT_GATE
        self.pending_step: int | None = None
        self.pending_wires: tuple[int, ...] = ()
        self.library = GateLibrary()
        self.settings: RunSettings | None = None
        self.simulator: Simulator = QUIKQUAK
        self.result: SimulatedState | None = None
        self.noise_flips: list[tuple[PlacedGate, dict[int, str]]] = []
        self.results = ResultHistory()
        self.modified = False
        self._saved_files: dict[Path, dict[str, GateDefinition]] = {}
        self.open_gate: str | None = None
        self._column_count = 0
        self._run_number = 0
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="simulator")

    @property
    def column_count(self) -> int:
        """The number of columns, including empty columns at the end of an opened circuit."""
        occupied_columns = max((gate.step + 1 for gate in self.gates), default=0)
        return max(self._column_count, occupied_columns)

    @property
    def run_settings(self) -> RunSettings:
        """The settings the next run uses. Without any, the circuit runs as an ideal state vector."""
        return self.settings or RunSettings()

    @property
    def pending_gate(self) -> PlacedGate | None:
        """The selected gate on the wires chosen so far, or None when no gate is waiting for more wires."""
        if self.pending_step is None:
            return None
        return PlacedGate(self.pending_step, self.selected_gate, self.pending_wires)

    def fits(self, gate_id: str) -> bool:
        """Whether the register has enough wires for the gate."""
        return self.library.spec(gate_id).wire_count <= self.qubits

    def can_place(self, gate_id: str) -> bool:
        """Whether the gate fits the register and, while a gate is edited, is not built from that gate."""
        if not self.fits(gate_id):
            return False
        if self.open_gate is None:
            return True
        # Placing the open gate inside itself, even through another gate, would make a cycle.
        used_gates = {definition.gate_id for definition in self.library.definitions_for([gate_id])}
        return self.open_gate not in used_gates

    def set_qubit_count(self, qubits: int) -> None:
        """Resize the register and remove gates on wires that no longer exist."""
        if qubits != self.qubits:
            self.modified = True
        self.qubits = qubits
        self.gates = [gate for gate in self.gates if max(gate.wires) < qubits]
        self.superpositions = tuple(s for s in self.superpositions if s.wire < qubits)
        if self.settings is not None and any(c.wire is not None and c.wire >= qubits for c in self.settings.channels):
            kept = tuple(c for c in self.settings.channels if c.wire is None or c.wire < qubits)
            self.settings = replace(self.settings, channels=kept)
        if not self.fits(self.selected_gate):
            self.selected_gate = _DEFAULT_GATE
        self.reset_placement()
        self.invalidate_result()

    def set_superpositions(self, superpositions: Iterable[Superposition]) -> None:
        """Replace the wires that start in a superposition. Every other wire starts in its bit.

        Raise ValueError, changing nothing, if a wire is outside the register or listed twice.
        """
        chosen = tuple(superpositions)
        Circuit(self.qubits, "0" * self.qubits, initial_superpositions=chosen)
        self.superpositions = tuple(sorted(chosen, key=lambda superposition: superposition.wire))
        self.modified = True

    def select_gate(self, gate_id: str) -> None:
        self.selected_gate = gate_id
        self.reset_placement()

    def reset_placement(self) -> None:
        self.pending_step = None
        self.pending_wires = ()

    def place(self, step: int, wire: int, angle: float | None = None) -> Placement:
        """Add a wire to the selected gate, and place the gate once it has all its wires and, for a rotation, its angle."""
        validate_cell(step, wire, self.qubits)
        # Choosing another column starts a new gate at its first wire.
        if self.pending_step is not None and self.pending_step != step:
            self.reset_placement()

        if wire in self.pending_wires:
            return Placement.REPEATED_WIRE

        spec = self.library.spec(self.selected_gate)
        if angle is not None and not spec.takes_angle:
            raise ValueError(f"{self.selected_gate} does not take an angle.")
        chosen_wires = self.pending_wires + (wire,)
        gate = PlacedGate(step, self.selected_gate, chosen_wires, angle)
        if any(gate.overlaps(placed_gate) for placed_gate in self.gates):
            return Placement.BLOCKED

        if len(chosen_wires) < spec.wire_count:
            self.pending_step = step
            self.pending_wires = chosen_wires
            return Placement.WAITING
        if spec.takes_angle and angle is None:
            return Placement.NEEDS_ANGLE

        self.gates.append(gate)
        self.modified = True
        self.reset_placement()
        self.invalidate_result()
        return Placement.PLACED

    def gate_at(self, step: int, wire: int) -> PlacedGate | None:
        """Return the placed gate that crosses this cell, or None."""
        for gate in self.gates:
            if gate.step == step and wire in gate.wire_span:
                return gate
        return None

    def set_angle(self, step: int, wire: int, angle: float) -> None:
        """Change the angle of the rotation placed on this cell. Raise ValueError if no rotation is there."""
        gate = self.gate_at(step, wire)
        if gate is None or gate.angle is None:
            raise ValueError("Only a placed rotation has an angle to change.")
        self.gates[self.gates.index(gate)] = replace(gate, angle=angle)
        self.modified = True
        self.reset_placement()
        self.invalidate_result()

    def remove_at(self, step: int, wire: int) -> bool:
        """Remove the gate that crosses this cell. Return whether a gate was removed."""
        self.reset_placement()
        gate = self.gate_at(step, wire)
        if gate is None:
            return False
        self.gates.remove(gate)
        self.modified = True
        self.invalidate_result()
        return True

    def clear(self) -> None:
        """Remove every gate from the open circuit or gate. Saving it again keeps the change."""
        if self.gates:
            self.modified = True
        self.gates.clear()
        self._column_count = 0
        self.reset_placement()
        self.invalidate_result()

    def new_circuit(self) -> None:
        """Replace whatever is open with an empty, unsaved circuit on the same number of qubits."""
        self.open_gate = None
        self.gates = []
        self.superpositions = ()
        self._column_count = 0
        self.settings = None
        self.modified = False
        self.reset_placement()
        self.invalidate_result()

    def load(
        self, circuit: Circuit, settings: RunSettings | None = None, choose_name: NameChooser | None = None
    ) -> bool:
        """Open a circuit with its saved settings and resolve its custom gates through GateLibrary.plan_import.
        Return False if the user cancels, preserving the current document.
        """
        gate_import = self.library.plan_import(circuit.definitions, choose_name)
        if gate_import is None:
            return False
        self.apply_import(gate_import)
        self.open_gate = None
        self.qubits = circuit.qubits
        self.gates = [replace(gate, name=gate_import.new_name(gate.name)) for gate in circuit.gates]
        self.superpositions = circuit.initial_superpositions
        self._column_count = circuit.column_count
        self.settings = settings
        self.modified = bool(gate_import.replaced_by_local)
        if not self.fits(self.selected_gate):
            self.selected_gate = _DEFAULT_GATE
        self.reset_placement()
        self.invalidate_result()
        return True

    def import_gates(
        self, definitions: Sequence[GateDefinition], choose_name: NameChooser | None = None
    ) -> GateImport | None:
        """Resolve incoming gates and return the resulting name mappings, or None on cancellation."""
        gate_import = self.library.plan_import(definitions, choose_name)
        if gate_import is not None:
            self.apply_import(gate_import)
        return gate_import

    def apply_import(self, gate_import: GateImport) -> None:
        """Add the gates an import planned with GateLibrary.plan_import."""
        self.library.add(*gate_import.definitions)

    def gates_to_edit(self, definitions: Sequence[GateDefinition], gate_import: GateImport) -> list[str]:
        """Return outermost circuit gates that are still editable after resolving import conflicts."""
        added_circuit_gates = {
            definition.gate_id for definition in gate_import.definitions if isinstance(definition, CircuitGate)
        }
        editable = []
        for definition in outermost_gates(definitions):
            gate_id = gate_import.new_name(definition.gate_id)
            if gate_id in added_circuit_gates or self.library.circuit_gate(gate_id) is not None:
                editable.append(gate_id)
        return editable

    def add_gate(self, definition: GateDefinition) -> None:
        """Add a new custom gate. It stays unsaved until a saved circuit or gate file holds it."""
        self.library.add(definition)

    def record_file(self, path: Path, definitions: Iterable[GateDefinition]) -> None:
        """Remember the definitions in the latest successful read or write at this path."""
        self._saved_files[path.resolve()] = {gate.gate_id: gate for gate in definitions}

    @property
    def unsaved_gates(self) -> set[str]:
        missing = set()
        for gate in self.library.user_definitions:
            dependencies = self.library.definitions_for([gate.gate_id])
            if not any(all(saved.get(d.gate_id) == d for d in dependencies)
                       for saved in self._saved_files.values()):
                missing.add(gate.gate_id)
        return missing

    def gates_removed_by(self, qubits: int) -> list[PlacedGate]:
        """Return the placed gates that a register of this size would remove."""
        return [gate for gate in self.gates if max(gate.wires) >= qubits]

    def deletion_blocker(self, gate_id: str) -> str | None:
        """Explain why a gate cannot be deleted, or return None if it can."""
        if self.library.is_builtin(gate_id):
            return "Built-in gates cannot be deleted."
        if gate_id == self.open_gate:
            return f"{gate_id} is open for editing. Open a circuit or start a new one first."
        placements = sum(gate.name == gate_id for gate in self.gates)
        if placements:
            return f"Remove {gate_id} from the circuit first. It is placed {placements} time(s)."
        dependents = self.library.dependents(gate_id)
        if dependents:
            return f"{', '.join(dependents)} is built from {gate_id}. Delete {', '.join(dependents)} first."
        return None

    def delete_gate(self, gate_id: str) -> None:
        """Delete an unused user gate. Raise ValueError with the reason if it is in use."""
        blocker = self.deletion_blocker(gate_id)
        if blocker is not None:
            raise ValueError(blocker)
        self.library.remove(gate_id)
        if self.selected_gate == gate_id:
            self.selected_gate = _DEFAULT_GATE
            self.reset_placement()

    def invalidate_result(self) -> None:
        """Discard the result and prevent an earlier run from publishing another."""
        self._run_number += 1
        self.result = None
        self.noise_flips = []

    def gate_from_circuit(self, gate_id: str) -> CircuitGate:
        """Build a gate from completed placements in execution order. Initial bits and run settings belong to
        the register.
        """
        operations = tuple(GateOperation(gate.name, gate.wires, gate.angle) for gate in execution_order(self.gates))
        return CircuitGate(gate_id, self.qubits, operations)

    def edit_gate(self, gate_id: str) -> None:
        """Open a circuit gate for editing with one operation per column."""
        gate = self.library.circuit_gate(gate_id)
        if gate is None:
            raise ValueError(f"{gate_id} is not a gate from a circuit.")
        self.open_gate = gate_id
        self.qubits = gate.wire_count
        self.gates = [
            PlacedGate(step, operation.gate, operation.wires, operation.angle)
            for step, operation in enumerate(gate.operations)
        ]
        self.superpositions = ()
        self._column_count = 0
        self.settings = None
        self.modified = False
        if not self.can_place(self.selected_gate):
            self.selected_gate = _DEFAULT_GATE
        self.reset_placement()
        self.invalidate_result()

    def save_gate(
        self, write: Callable[[GateLibrary], Iterable[GateDefinition]] = lambda library: ()
    ) -> CircuitGate:
        """Publish the edited gate after write succeeds. The callback receives a staged library
        and returns the definitions it saved. A failed validation or write leaves the edits pending.
        """
        gate = self.gate_from_circuit(self.open_gate)
        edited_library = self.library.copy()
        edited_library.update_circuit_gate(gate)
        write(edited_library)

        self.library.update_circuit_gate(gate)
        self.modified = False
        return gate

    def circuit(self, initial_bits: str) -> Circuit:
        """Return the placed gates, superpositions and the user gates they need. A gate still waiting for wires is left out."""
        definitions = self.library.definitions_for(gate.name for gate in self.gates)
        return Circuit(
            self.qubits, initial_bits, tuple(self.gates), self.column_count, definitions, self.superpositions,
        )

    def run_steps(self, initial_bits: str, name: str = "Untitled") -> Iterator[None]:
        """Capture the circuit and settings now. Yield between native gates or while an SDK runs.
        Only a completed, current run enters the result history.
        """
        self.invalidate_result()
        circuit = self.circuit(initial_bits)
        settings = self.run_settings
        logger.info(
            "Run %s on %s: qubits=%d gates=%d mode=%s p=%g seed=%s",
            name, self.simulator.name, circuit.qubits, len(circuit.gates),
            "density" if settings.density else "state", settings.p, settings.seed,
        )
        return self._run_circuit(circuit, name, self.simulator, settings, self._run_number)

    def _run_circuit(
        self, circuit: Circuit, name: str, simulator: Simulator, settings: RunSettings, run_number: int
    ) -> Iterator[None]:
        if run_number != self._run_number:
            return
        started = perf_counter()
        noise_flips = []
        if simulator is not QUIKQUAK:
            external_run = self._worker.submit(run_on, simulator, circuit, settings)
            try:
                while not external_run.done():
                    wait((external_run,), timeout=_WORKER_WAIT_SECONDS)
                    yield
                    if run_number != self._run_number:
                        return
            finally:
                external_run.cancel()
            state = external_run.result()
        else:
            settings = with_drawn_seed(settings)
            state = prepare_state(circuit, settings)
            for gate, flips in apply_gates(state, circuit, settings.p, settings.idle_noise, settings.channels):
                if flips:
                    noise_flips.append((gate, flips))
                yield
                if run_number != self._run_number:
                    return
        self.result = state
        self.noise_flips = noise_flips
        self.results.record_run(state, name, settings, simulator)
        logger.info("Run %s finished on %s in %.0f ms", name, simulator.name, (perf_counter() - started) * 1000)

    def measure(self, wires: Sequence[int], basis: Basis) -> str:
        """Return outcome bits in wire order, measuring all wires by default.
        Collapse a copy so the previous result remains available for comparison.
        """
        unsupported = self.results.current.simulator.unsupported_note(Action.MEASURE)
        if unsupported is not None:
            raise ValueError(unsupported)
        measured = deepcopy(self.result)
        bits = measured.measure(*wires, basis=basis)
        self.result = measured
        self.results.record_measurement(measured, RecordedMeasurement(tuple(wires), bits, basis))
        measured_wires = ", ".join(f"q{wire}" for wire in wires) or "all wires"
        logger.info("Measured %s in the %s basis: %s", measured_wires, basis, bits)
        return bits
