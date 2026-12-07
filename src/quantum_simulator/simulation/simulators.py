"""List simulator capabilities and load external SDK adapters on first use."""

from dataclasses import dataclass
from enum import Enum, auto
from importlib import import_module
from importlib.util import find_spec
from types import ModuleType

import numpy as np

from ..circuits.circuit import Circuit
from ..quantum.state import MAX_STATE_QUBITS, QuantumState
from .settings import RunSettings


class Action(Enum):
    """Something done with a circuit or its result besides running it."""

    MEASURE = auto()
    SHOTS = auto()
    DEBUG = auto()


_UNSUPPORTED_NOTES = {
    Action.MEASURE: "{name} results cannot be measured yet. Select QuikQuak and run again to measure.",
    Action.SHOTS: "{name} cannot run shots yet. Select QuikQuak to plot shots.",
    Action.DEBUG: "{name} cannot step through a circuit yet. Select QuikQuak to debug.",
}


@dataclass(frozen=True)
class Simulator:
    """A simulator's name, the run options and actions it supports, and the adapter and package it needs.

    description tells the user what a run supports once the settings fit.
    """

    name: str
    noise: bool
    density: bool
    actions: frozenset[Action]
    description: str = ""
    adapter: str | None = None
    package: str | None = None

    @property
    def available(self) -> bool:
        """Whether the package it needs is installed. Finding a package does not import it, so this stays fast."""
        try:
            return self.package is None or find_spec(self.package) is not None
        except ModuleNotFoundError:
            # A dotted package such as braket.circuits also needs its parent package.
            return False

    def unsupported_note(self, action: Action) -> str | None:
        """Why this simulator cannot do the action, or None if it can."""
        if action in self.actions:
            return None
        return _UNSUPPORTED_NOTES[action].format(name=self.name)


def _state_vector_simulator(name: str, adapter: str, package: str) -> Simulator:
    return Simulator(
        name,
        noise=False,
        density=False,
        actions=frozenset(),
        description=f"{name} only supports state vector runs.",
        adapter=adapter,
        package=package,
    )


QUIKQUAK = Simulator("QuikQuak", noise=True, density=True, actions=frozenset(Action))
QISKIT = _state_vector_simulator("Qiskit", "qiskit", "qiskit")
TKET = _state_vector_simulator("TKET (WIP)", "tket", "pytket")
CIRQ = _state_vector_simulator("Cirq", "cirq", "cirq")
QSHARP = _state_vector_simulator("Q# (WIP)", "qsharp", "qdk")
PENNYLANE = _state_vector_simulator("PennyLane", "pennylane", "pennylane")
BRAKET = _state_vector_simulator("Amazon Braket", "braket", "braket.circuits")
SIMULATORS = (QUIKQUAK, QISKIT, TKET, CIRQ, QSHARP, PENNYLANE, BRAKET)
EXTERNAL_SIMULATORS = SIMULATORS[1:]


@dataclass(frozen=True)
class RunCheck:
    """Whether a simulator can run with the chosen settings, and a message that says so or how to fix it."""

    can_run: bool
    message: str


def check_run(simulator: Simulator, settings: RunSettings, debug: bool = False) -> RunCheck:
    """Check a run before it starts. Displays required actions for it to work.
    """
    if not simulator.available:
        return RunCheck(
            False,
            f"{simulator.name} needs the {simulator.package} package. To install the project's dependencies, "
            f"run uv sync --locked and restart the app, or select {QUIKQUAK.name}.",
        )
    changes = []
    if settings.p > 0 and not simulator.noise:
        changes.append("set Noise p to 0")
    if settings.density and not simulator.density:
        changes.append("choose State vector")
    if debug and Action.DEBUG not in simulator.actions:
        changes.append("turn off Debug Mode")
    if changes:
        return RunCheck(False, f"To run with {simulator.name}, {_join(changes)}, or select {QUIKQUAK.name}.")
    return RunCheck(True, simulator.description)


def _join(changes: list[str]) -> str:
    """Join changes as a list, such as "a, b and c"."""
    if len(changes) == 1:
        return changes[0]
    return f"{', '.join(changes[:-1])} and {changes[-1]}"


def adapter(simulator: Simulator) -> ModuleType:
    """Import the integration module that runs an external simulator, which imports its SDK."""
    return import_module(f"..integrations.adapters.{simulator.adapter}", __package__)


def check_size(circuit: Circuit) -> None:
    """Raise ValueError above the state-vector qubit limit, before a simulator allocates the vector."""
    if circuit.qubits > MAX_STATE_QUBITS:
        raise ValueError(f"A state vector supports at most {MAX_STATE_QUBITS} qubits, not {circuit.qubits}.")


def run_on(simulator: Simulator, circuit: Circuit, settings: RunSettings) -> QuantumState:
    """Run an ideal circuit on an external simulator and return its final state with q0 as the leftmost bit.

    Raise ValueError if the simulator cannot run with these settings or the circuit is too large.
    """
    check = check_run(simulator, settings)
    if not check.can_run:
        raise ValueError(check.message)
    check_size(circuit)
    amplitudes = adapter(simulator).final_state(circuit)
    return QuantumState.from_amplitudes(amplitudes, rng=np.random.default_rng(settings.seed), basis=settings.basis)
