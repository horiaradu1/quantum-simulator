"""Shared test case that keeps the circuits quantum tests run, so the test report can show them."""

import unittest
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace

from quantum_simulator import Circuit, PlacedGate, QuantumState


@dataclass(frozen=True)
class ReportedCircuit:
    """A circuit a test ran and, when the test compares results, what it expected and received."""

    circuit: Circuit
    expected: str | None = None
    received: str | None = None


def format_complex(value: complex) -> str:
    """Write a number to 4 significant digits, such as "0.5", "0.25i" or "0.3536-0.25i"."""
    # Adding 0.0 turns -0.0 into 0.0, so rounding noise does not print as "-0".
    real = round(value.real, 4) + 0.0
    imaginary = round(value.imag, 4) + 0.0
    if imaginary == 0:
        return f"{real:.4g}"
    if real == 0:
        return f"{imaginary:.4g}i"
    return f"{real:.4g}{imaginary:+.4g}i"


def format_amplitudes(amplitudes: Sequence[complex]) -> str:
    """List the basis states with nonzero amplitude, such as "00: 0.7071, 11: 0.7071"."""
    width = len(amplitudes).bit_length() - 1
    entries = []
    for index, amplitude in enumerate(amplitudes):
        if abs(amplitude) > 1e-9:
            entries.append(f"{index:0{width}b}: {format_complex(amplitude)}")
    return ", ".join(entries)


def format_probabilities(probabilities: Sequence[float]) -> str:
    """List the outcomes with nonzero probability, such as "01: 0.5, 10: 0.5"."""
    width = len(probabilities).bit_length() - 1
    entries = []
    for index, probability in enumerate(probabilities):
        if probability > 1e-9:
            entries.append(f"{index:0{width}b}: {probability:.4g}")
    return ", ".join(entries)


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
        self.report_circuits: list[ReportedCircuit] = []

    def report_circuit(self, circuit: Circuit, expected: str | None = None, received: str | None = None) -> None:
        """Show the circuit under this test in the report, with the expected and received results if given."""
        self.report_circuits.append(ReportedCircuit(circuit, expected, received))

    def report_result(self, expected: str, received: str) -> None:
        """Show the expected and received results under the circuit reported last."""
        self.report_circuits[-1] = replace(self.report_circuits[-1], expected=expected, received=received)

    def run_operations(self, initial_bits: str, operations: Iterable[tuple]) -> QuantumState:
        """Apply the operations as apply_operations does, and show them in the report one per column."""
        operations = tuple(operations)
        gates = tuple(_placed_gate(step, gate, tuple(wires)) for step, (gate, *wires) in enumerate(operations))
        self.report_circuit(Circuit(len(initial_bits), initial_bits, gates))
        return apply_operations(initial_bits, operations)
