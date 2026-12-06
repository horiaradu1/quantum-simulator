"""List the simulators that can run a circuit, what each supports, and whether one can run with the chosen settings.

"""

from dataclasses import dataclass
from enum import Enum, auto
from importlib.util import find_spec

import numpy as np

from ..circuits.circuit import Circuit
from ..quantum.state import QuantumState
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
    """A simulator's name, the run options and actions it supports, and how to install it when it is optional.

    description tells the user what a run supports once the settings fit.
    """

    name: str
    noise: bool
    density: bool
    actions: frozenset[Action]
    description: str = ""
    package: str | None = None
    install_command: str | None = None

    @property
    def available(self) -> bool:
        """Whether the package it needs is installed. Finding a package does not import it, so this stays fast."""
        return self.package is None or find_spec(self.package) is not None

    def unsupported_note(self, action: Action) -> str | None:
        """Why this simulator cannot do the action, or None if it can."""
        if action in self.actions:
            return None
        return _UNSUPPORTED_NOTES[action].format(name=self.name)


QUIKQUAK = Simulator("QuikQuak", noise=True, density=True, actions=frozenset(Action))
QISKIT = Simulator(
    "Qiskit",
    noise=False,
    density=False,
    actions=frozenset(),
    description="Qiskit only supports state vector runs.",
    package="qiskit",
    install_command="uv sync --extra qiskit",
)
SIMULATORS = (QUIKQUAK, QISKIT)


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
            f"{simulator.name} needs the {simulator.package} package. To enable it, run "
            f"{simulator.install_command} and restart the app, or select {QUIKQUAK.name}.",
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


def run_on_qiskit(circuit: Circuit, settings: RunSettings) -> QuantumState:
    """Run an ideal circuit with Qiskit and return its final state with q0 as the leftmost bit.

    Raise ValueError if Qiskit cannot run with these settings, or above the state-vector qubit
    limit, before Qiskit allocates the vector.
    """
    check = check_run(QISKIT, settings)
    if not check.can_run:
        raise ValueError(check.message)

    from ..integrations.qiskit_circuit import qiskit_amplitudes

    amplitudes = qiskit_amplitudes(circuit)
    return QuantumState.from_amplitudes(amplitudes, rng=np.random.default_rng(settings.seed), basis=settings.basis)
