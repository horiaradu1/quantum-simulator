"""Prepare a quantum register and execute a circuit gate by gate."""

from collections.abc import Iterator

import numpy as np

from ..circuits.circuit import Circuit, PlacedGate
from ..quantum import SimulatedState
from ..quantum.density_state import DensityMatrixState
from ..quantum.state import QuantumState
from .settings import RunSettings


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
    """Yield each placed gate and its drawn flips. Noise follows the complete placement,
    including all operations inside a custom gate. Density evolution reports no drawn flips.
    """
    library = circuit.gate_library()
    for gate in circuit.execution_order():
        for operation in library.matrix_operations(gate.name, gate.wires, gate.angle):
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
