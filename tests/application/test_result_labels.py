"""Check the outcome labels used to display a circuit measurement."""

import unittest

from quantum_simulator import Circuit, PlacedGate, RunSettings, run
from quantum_simulator.gui.result_labels import (
    MIXED_STATE_TOOLTIP,
    PURE_STATE_TOOLTIP,
    describe_outcome,
    wire_result_labels,
)


class TestResultLabels(unittest.TestCase):
    """Check that labels show the selected wires, bits and measurement basis."""

    def test_wire_state_labels(self):
        """Reduced states distinguish plus, minus, other pure states and mixed wires with identical marginals. Every pure state shares one explanation and mixed wires get another."""
        for density in (False, True):
            settings = RunSettings(density=density)
            for initial, names, expected in (
                ("0", (), "State |0>"), ("1", (), "State |1>"),
                ("0", ("H",), "State |+>"), ("1", ("H",), "State |->"),
                ("0", ("H", "S"), "Pure"),
            ):
                with self.subTest(density=density, initial=initial, gates=names):
                    gates = tuple(PlacedGate(i, name, (0,)) for i, name in enumerate(names))
                    state = run(Circuit(1, initial, gates), settings)
                    wire = wire_result_labels(state)[0]
                    self.assertEqual((wire.state, wire.state_tooltip), (expected, PURE_STATE_TOOLTIP))
            bell = Circuit(2, "00", (PlacedGate(0, "H", (0,)), PlacedGate(1, "CNOT", (0, 1))))
            wires = wire_result_labels(run(bell, settings))
            self.assertEqual([(wire.state, wire.state_tooltip) for wire in wires], [("Mixed", MIXED_STATE_TOOLTIP)] * 2)

    def test_measurement_outcomes_are_described_briefly(self):
        """Every wire gives a ket. Up to four wires are named, and more become ranges. The +/- basis reads + and -."""
        self.assertEqual(describe_outcome((), "100000000000", "computational", 12), "|100000000000>")
        self.assertEqual(describe_outcome((0, 1, 2), "011", "hadamard", 3), "|+-->")
        self.assertEqual(describe_outcome((0, 2), "10", "computational", 3), "q0 = 1 | q2 = 0")
        self.assertEqual(describe_outcome((0, 2), "10", "hadamard", 3), "q0 = - | q2 = +")
        self.assertEqual(describe_outcome((0, 1, 2, 3, 5, 7), "100101", "computational", 8), "q0-q3, q5, q7 = 100101")
