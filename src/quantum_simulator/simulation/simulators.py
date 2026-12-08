"""List simulator capabilities and load external SDK adapters on first use."""

from dataclasses import dataclass, replace
from enum import Enum, auto
from importlib import import_module
from importlib.util import find_spec
from types import ModuleType

import numpy as np

from ..circuits.circuit import Circuit
from ..quantum import SimulatedState
from ..quantum.density_state import MAX_DENSITY_QUBITS, DensityMatrixState
from ..quantum.state import MAX_STATE_QUBITS, QuantumState
from .settings import RunSettings
from .shots import ShotResult


class Action(Enum):
    """Optional operations a backend can provide in addition to circuit execution."""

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
    """Backend capabilities and SDK requirements. noise_needs_density restricts noisy state inspection.
    Shot batches can still use state-vector trajectories.
    """

    name: str
    noise: bool
    density: bool
    actions: frozenset[Action]
    description: str = ""
    adapter: str | None = None
    package: str | None = None
    noise_needs_density: bool = False

    @property
    def available(self) -> bool:
        """Whether the required SDK package can be found."""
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
QISKIT_AER = Simulator(
    "Qiskit Aer",
    noise=True,
    density=True,
    actions=frozenset({Action.SHOTS}),
    description=(
        "Noise uses Pauli errors only: a bit flip, then a phase flip. "
        "For exact probabilities with noise, choose Density matrix and click Run. For sampled counts, open Simulation plots."
    ),
    adapter="aer",
    package="qiskit_aer",
    noise_needs_density=True,
)
TKET = _state_vector_simulator("TKET (WIP)", "tket", "pytket")
CIRQ = _state_vector_simulator("Cirq", "cirq", "cirq")
QSHARP = _state_vector_simulator("Q# (WIP)", "qsharp", "qdk")
PENNYLANE = _state_vector_simulator("PennyLane", "pennylane", "pennylane")
BRAKET = _state_vector_simulator("Amazon Braket", "braket", "braket.circuits")
SIMULATORS = (QUIKQUAK, QISKIT, QISKIT_AER, TKET, CIRQ, QSHARP, PENNYLANE, BRAKET)
EXTERNAL_SIMULATORS = SIMULATORS[1:]

# Aer runs the circuit the Qiskit script builds, so it has no script of its own.
PYTHON_EXPORT_SIMULATORS = tuple(simulator for simulator in EXTERNAL_SIMULATORS if simulator is not QISKIT_AER)


@dataclass(frozen=True)
class RunCheck:
    """Run availability and the message shown for the selected settings."""

    can_run: bool
    message: str


def check_run(simulator: Simulator, settings: RunSettings, debug: bool = False) -> RunCheck:
    """Return the backend's capabilities or the changes needed to run this circuit configuration."""
    if not simulator.available:
        return RunCheck(
            False,
            f"{simulator.name} needs the {simulator.package} package. To install the project's dependencies, "
            f"run uv sync --locked and restart the app, or select {QUIKQUAK.name}.",
        )
    changes = []
    if settings.p > 0 and not simulator.noise:
        changes.append("set Noise p to 0")
    elif settings.p > 0 and simulator.noise_needs_density and not settings.density:
        changes.append("choose Density matrix or set Noise p to 0")
    if settings.density and not simulator.density:
        changes.append("choose State vector")
    # Noise channels run only in QuikQuak, as density matrices.
    if settings.has_channels and simulator is not QUIKQUAK:
        changes.append("clear the noise channels")
    elif settings.has_channels and not settings.density:
        changes.append("choose Density matrix for the noise channels")
    if debug and Action.DEBUG not in simulator.actions:
        changes.append("turn off Debug Mode")
    if changes and simulator is QUIKQUAK:
        return RunCheck(False, f"To run with {simulator.name}, {_join(changes)}.")
    if changes:
        return RunCheck(False, f"To run with {simulator.name}, {_join(changes)}, or select {QUIKQUAK.name}.")
    return RunCheck(True, simulator.description)


def _join(changes: list[str]) -> str:
    if len(changes) == 1:
        return changes[0]
    return f"{', '.join(changes[:-1])} and {changes[-1]}"


def adapter(simulator: Simulator) -> ModuleType:
    """Import the integration module that runs an external simulator, which imports its SDK."""
    return import_module(f"..integrations.adapters.{simulator.adapter}", __package__)


def check_size(circuit: Circuit, density: bool = False) -> None:
    """Raise ValueError above the qubit limit of the simulation, before a simulator allocates the state."""
    if density and circuit.qubits > MAX_DENSITY_QUBITS:
        raise ValueError(f"A density matrix supports at most {MAX_DENSITY_QUBITS} qubits, not {circuit.qubits}.")
    if circuit.qubits > MAX_STATE_QUBITS:
        raise ValueError(f"A state vector supports at most {MAX_STATE_QUBITS} qubits, not {circuit.qubits}.")


def run_on(simulator: Simulator, circuit: Circuit, settings: RunSettings) -> SimulatedState:
    """Run a circuit on an external simulator and return its final state with q0 as the leftmost bit.

    Raise ValueError if the simulator cannot run with these settings or the circuit is too large.
    """
    check = check_run(simulator, settings)
    if not check.can_run:
        raise ValueError(check.message)
    check_size(circuit, settings.density)
    rng = np.random.default_rng(settings.seed)
    if settings.density:
        matrix = adapter(simulator).density_matrix(circuit, settings.p, settings.idle_noise)
        return DensityMatrixState.from_matrix(matrix, rng=rng, basis=settings.basis)
    amplitudes = adapter(simulator).final_state(circuit)
    return QuantumState.from_amplitudes(amplitudes, rng=rng, basis=settings.basis)


def shots_on(simulator: Simulator, circuit: Circuit, settings: RunSettings, shots: int) -> ShotResult:
    """Sample shots on an external simulator, with exact probabilities from its density matrix when the circuit fits.

    Raise ValueError if the simulator cannot run shots or the circuit is too large.
    """
    unsupported = simulator.unsupported_note(Action.SHOTS)
    if unsupported is not None:
        raise ValueError(unsupported)
    check_size(circuit, settings.density)
    counts = adapter(simulator).shot_counts(circuit, settings, shots)
    exact = None
    if circuit.qubits <= MAX_DENSITY_QUBITS:
        reference = run_on(simulator, circuit, replace(settings, density=True))
        exact = reference.probabilities_of(basis=settings.basis)
    return ShotResult(counts, exact)
