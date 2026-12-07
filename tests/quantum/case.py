"""Shared test case that keeps the circuits quantum tests run, so the test report can show them."""

import unittest
from collections.abc import Iterable

from quantum_simulator import Circuit, PlacedGate, QuantumState


def apply_operations(initial_bits: str, operations: Iterable[tuple]) -> QuantumState:
    """Apply each (gate, *wires) in order to a new state that starts in initial_bits."""
    state = QuantumState(len(initial_bits))
    state.initialize(initial_bits)
    for gate, *wires in operations:
        state.apply_gate(gate, *wires)
    return state


def _placed_gate(step: int, gate: str, wires: tuple[int, ...]) -> PlacedGate:
    if gate == "CNOT10":
        # The editor has no CNOT10. CNOT with the control on the second wire draws the same gate.
        return PlacedGate(step, "CNOT", (wires[1], wires[0]))
    return PlacedGate(step, gate, wires)


class CircuitTestCase(unittest.TestCase):
    """Collect the circuits a test runs for the images in tests/test_results.md."""

    def setUp(self):
        super().setUp()
        self.report_circuits: list[Circuit] = []

    def report_circuit(self, circuit: Circuit) -> None:
        """Show the circuit under this test in the report."""
        self.report_circuits.append(circuit)

    def run_operations(self, initial_bits: str, operations: Iterable[tuple]) -> QuantumState:
        """Apply the operations as apply_operations does, and show them in the report one per column."""
        operations = tuple(operations)
        gates = tuple(_placed_gate(step, gate, tuple(wires)) for step, (gate, *wires) in enumerate(operations))
        self.report_circuit(Circuit(len(initial_bits), initial_bits, gates))
        return apply_operations(initial_bits, operations)
