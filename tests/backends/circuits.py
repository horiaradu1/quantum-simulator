"""Circuits that expose wire-order, phase and custom-gate mistakes when a simulator runs them, and a state check."""

import random
from math import pi

import numpy as np
from numpy.testing import assert_allclose

from quantum_simulator import Circuit, ControlledGate, MatrixGate, PlacedGate
from quantum_simulator.circuits.gate_catalog import GATE_CATALOG
from quantum_simulator.circuits.gate_library import CircuitGate, GateOperation
from quantum_simulator.simulation.simulators import QSHARP

# QDK 1.34's simulator returns -1 times the state when Y follows H on a qubit. See docs/known-issues.md.
_GLOBAL_PHASE_CHANGED_BY = {QSHARP.name}

SWAP_WITH_PHASES = MatrixGate(
    "W",
    [
        [1, 0, 0, 0],
        [0, 0, 1j, 0],
        [0, 1, 0, 0],
        [0, 0, 0, -1],
    ],
)

# Each wire starts and is changed differently, so reading the wires in reverse changes the result.
ASYMMETRIC_WIRES = Circuit(3, "100", (
    PlacedGate(0, "H", (1,)),
    PlacedGate(1, "CNOT", (0, 2)),
    PlacedGate(2, "T", (2,)),
))

# Rotations and controlled phases whose relative phases equal probabilities would not reveal.
RELATIVE_PHASE = Circuit(2, "01", (
    PlacedGate(0, "RY", (0,), pi / 3),
    PlacedGate(0, "RX", (1,), -3 * pi / 4),
    PlacedGate(1, "RZ", (0,), pi / 5),
    PlacedGate(2, "CS", (1, 0)),
    PlacedGate(3, "CT", (0, 1)),
))

# W under a control on q3, acting on q2 and q0 in that order, with q1 between them.
NON_ADJACENT_CONTROLLED_GATE = Circuit(4, "0001", (
    PlacedGate(0, "H", (0,)),
    PlacedGate(0, "H", (3,)),
    PlacedGate(1, "CW", (3, 2, 0)),
), definitions=(SWAP_WITH_PHASES, ControlledGate("CW", "W", 3)))

# A gate from a circuit that holds W, under two nested controls. q2 stays idle.
NESTED_CONTROLS = Circuit(5, "10010", (
    PlacedGate(0, "H", (0,)),
    PlacedGate(0, "H", (4,)),
    PlacedGate(1, "CCStep", (4, 0, 3, 1)),
), definitions=(
    SWAP_WITH_PHASES,
    CircuitGate("Step", 2, (
        GateOperation("W", (1, 0)),
        GateOperation("T", (1,)),
        GateOperation("RY", (0,), 0.7),
    )),
    ControlledGate("CStep", "Step", 3),
    ControlledGate("CCStep", "CStep", 4),
))

BUILT_IN_GATES = Circuit(3, "000", (
    PlacedGate(0, "H", (0,)),
    PlacedGate(0, "H", (1,)),
    PlacedGate(0, "H", (2,)),
    PlacedGate(1, "X", (0,)),
    PlacedGate(1, "Y", (1,)),
    PlacedGate(1, "Z", (2,)),
    PlacedGate(2, "S", (0,)),
    PlacedGate(2, "T", (1,)),
    PlacedGate(2, "RX", (2,), 0.4),
    PlacedGate(3, "CNOT", (2, 0)),
    PlacedGate(4, "CH", (0, 1)),
    PlacedGate(5, "CY", (1, 2)),
    PlacedGate(6, "CZ", (2, 1)),
    PlacedGate(7, "CS", (0, 2)),
    PlacedGate(8, "CT", (1, 0)),
    PlacedGate(9, "SWAP", (0, 2)),
    PlacedGate(10, "TOFFOLI", (2, 0, 1)),
    PlacedGate(11, "RY", (0,), -2.2),
    PlacedGate(11, "RZ", (1,), -1.1),
))

CIRCUITS = {
    "no gates": Circuit(2, "01"),
    "asymmetric wire pattern": ASYMMETRIC_WIRES,
    "rotations with relative phase": RELATIVE_PHASE,
    "non-adjacent controlled custom gate": NON_ADJACENT_CONTROLLED_GATE,
    "nested controls and an idle wire": NESTED_CONTROLS,
    "every built-in gate": BUILT_IN_GATES,
}


def uses_matrix_gate(circuit: Circuit) -> bool:
    used = circuit.gate_library().definitions_for(gate.name for gate in circuit.gates)
    return any(isinstance(definition, MatrixGate) for definition in used)


def assert_same_state(actual, expected, simulator_name: str) -> None:
    """Check the amplitudes, including the global phase for every simulator that keeps it."""
    actual = np.asarray(actual)
    if simulator_name in _GLOBAL_PHASE_CHANGED_BY:
        overlap = np.vdot(actual, expected)
        actual = actual * overlap / abs(overlap)
    assert_allclose(actual, expected, atol=1e-10)


def _random_unitary(size: int, rng: np.random.Generator) -> np.ndarray:
    matrix, _ = np.linalg.qr(rng.normal(size=(size, size)) + 1j * rng.normal(size=(size, size)))
    return matrix


def random_circuit(seed: int) -> Circuit:
    """Twelve gates on 3 to 5 qubits, picked from the built-in gates and nested custom gates, on random wires."""
    choose = random.Random(seed)
    matrices = np.random.default_rng(seed)
    definitions = (
        MatrixGate("U1", _random_unitary(2, matrices)),
        MatrixGate("U2", _random_unitary(4, matrices)),
        CircuitGate("Inner", 2, (
            GateOperation("H", (1,)),
            GateOperation("U2", (1, 0)),
            GateOperation("RY", (0,), 0.7),
        )),
        ControlledGate("CU1", "U1", 2),
        ControlledGate("CCU1", "CU1", 3),
        ControlledGate("CInner", "Inner", 3),
        ControlledGate("CCH", "CH", 3),
        ControlledGate("CRY", "RY", 2, -1.3),
        ControlledGate("CTOFFOLI", "TOFFOLI", 4),
    )
    qubits = choose.choice([3, 4, 5])
    library = Circuit(qubits, "0" * qubits, (), definitions=definitions).gate_library()
    gate_ids = [*GATE_CATALOG, *(definition.gate_id for definition in definitions)]
    gates = []
    while len(gates) < 12:
        gate_id = choose.choice(gate_ids)
        spec = library.spec(gate_id)
        if spec.wire_count > qubits:
            continue
        wires = tuple(choose.sample(range(qubits), spec.wire_count))
        angle = choose.uniform(-pi, pi) if spec.takes_angle else None
        gates.append(PlacedGate(len(gates), gate_id, wires, angle))
    initial_bits = "".join(choose.choice("01") for _ in range(qubits))
    return Circuit(qubits, initial_bits, tuple(gates), definitions=definitions)
