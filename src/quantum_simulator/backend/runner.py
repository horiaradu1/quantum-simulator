"""Run a circuit gate by gate and report its final state as plain data."""

from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np

from .circuit import FORMAT_VERSION, Circuit, PlacedGate
from .density_state import DensityMatrixState
from .state import Basis, QuantumState, check_basis, check_probability

type SimulatedState = QuantumState | DensityMatrixState


@dataclass(frozen=True)
class RunSettings:
    """Options shared by Python, HTTP and saved files. The defaults give an ideal state-vector run.

    With p above 0, after each placed gate its participating qubits get a bit flip and then a phase flip, each
    with probability p. With idle_noise on, idle qubits get them too. A state-vector run
    draws one random outcome of that noise, and a density-matrix run gives the exact average.
    Measuring the result uses basis.
    """

    seed: int | None = None
    p: float = 0
    density: bool = False
    basis: Basis = "computational"
    idle_noise: bool = False

    def __post_init__(self):
        if self.seed is not None and (type(self.seed) is not int or self.seed < 0):
            raise ValueError("The seed must be a non-negative integer.")
        check_probability(self.p)
        if type(self.density) is not bool:
            raise ValueError("The density setting must be true or false.")
        check_basis(self.basis)
        if type(self.idle_noise) is not bool:
            raise ValueError("The idle noise setting must be true or false.")

    @classmethod
    def from_dict(cls, settings: object) -> "RunSettings":
        """Read optional settings. Missing settings give an ideal state-vector run."""
        if settings is None:
            return cls()
        if not isinstance(settings, dict):
            raise ValueError('"settings" must be an object.')
        return cls(
            seed=settings.get("seed"),
            p=settings.get("p", 0),
            density=settings.get("density", False),
            basis=settings.get("basis", "computational"),
            idle_noise=settings.get("idle_noise", cls.idle_noise),
        )

    def to_dict(self) -> dict:
        return {
            "seed": self.seed,
            "p": self.p,
            "density": self.density,
            "basis": self.basis,
            "idle_noise": self.idle_noise,
        }


def prepare_state(circuit: Circuit, settings: RunSettings | None = None) -> SimulatedState:
    """Create the register in the circuit's initial basis state, as a state vector or a density matrix.

    Raise ValueError if the circuit has more qubits than the chosen simulation supports.
    """
    if settings is None:
        settings = RunSettings()
    state_class = DensityMatrixState if settings.density else QuantumState
    state = state_class(circuit.qubits, rng=np.random.default_rng(settings.seed), basis=settings.basis)
    state.initialize(circuit.initial_bits)
    return state


def apply_gates(
    state: SimulatedState, circuit: Circuit, p: float = 0, idle_noise: bool = False
) -> Iterator[tuple[PlacedGate, dict[int, str]]]:
    """Apply the circuit's gates in execution order, yielding each placed gate after it runs with the flips after it.

    A gate from a circuit or a controlled gate runs as its smaller matrices, but still counts as one
    gate, so flip noise with probability p follows it once. The noise reaches every qubit, or only
    the gate's wires when idle_noise is off. The flips map each flipped wire to X, Z or XZ. A density
    matrix applies the average of every flip instead, so it reports none.
    """
    library = circuit.gate_library()
    for gate in circuit.execution_order():
        for operation in library.matrix_operations(gate.name, gate.wires):
            state.apply_gate(operation.matrix, *operation.targets, controls=operation.controls)
        # Skipping p = 0 keeps an ideal run fast and its seeded measurements unchanged.
        noisy_wires = range(state.n_qubits) if idle_noise else gate.wires
        flips = state.apply_flip_noise(p, *noisy_wires) if p > 0 else {}
        yield gate, flips


def run(circuit: Circuit, settings: RunSettings | None = None) -> SimulatedState:
    """Run the whole circuit and return its final state at full precision."""
    if settings is None:
        settings = RunSettings()
    state = prepare_state(circuit, settings)
    for _ in apply_gates(state, circuit, settings.p, settings.idle_noise):
        pass
    return state


def fidelity(first: SimulatedState, second: SimulatedState) -> float:
    """Compare equal-width registers, using direct overlap for two pure vectors."""
    if first.n_qubits != second.n_qubits:
        raise ValueError("Fidelity requires registers of the same width.")
    if isinstance(first, DensityMatrixState):
        return first.fidelity(second)
    if isinstance(second, DensityMatrixState):
        return second.fidelity(first)
    return float(min(1, abs(np.vdot(first.amplitudes, second.amplitudes)) ** 2))


def state_to_dict(state: SimulatedState) -> dict:
    """List every basis state with its probability, plus its amplitude as [real, imaginary] for a state vector.

    A density matrix has no amplitudes, so its document gives the full matrix instead, with each entry
    as [real, imaginary].
    """
    header = {"version": FORMAT_VERSION, "qubits": state.n_qubits}
    if state.measurement_basis != "computational":
        header["basis"] = state.measurement_basis
    if isinstance(state, DensityMatrixState):
        outcomes = []
        for basis_index, probability in enumerate(state.probabilities):
            outcomes.append({"basis": format(basis_index, f"0{state.n_qubits}b"), "probability": float(probability)})
        matrix = []
        for row in state.density_matrix():
            matrix.append([[float(entry.real), float(entry.imag)] for entry in row])
        return {
            **header, "kind": "density",
            "outcomes": outcomes, "matrix": matrix,
        }

    outcomes = []
    for outcome in state.outcomes():
        outcomes.append({
            "basis": outcome.basis,
            "amplitude": [outcome.amplitude.real, outcome.amplitude.imag],
            "probability": outcome.probability,
        })
    return {**header, "kind": "state", "outcomes": outcomes}
