"""Check the outcome labels used to display a circuit measurement."""

import unittest

from quantum_simulator import Circuit, PlacedGate, RunSettings, run
from quantum_simulator.gui.outcomes_table import probability_text
from quantum_simulator.gui.result_labels import (
    MIXED_STATE_TOOLTIP,
    PURE_STATE_TOOLTIP,
    describe_outcome,
    with_purity,
    wire_result_labels,
)


class TestResultLabels(unittest.TestCase):
    """Check that labels show the selected wires, bits and measurement basis."""

    def test_small_outcome_probabilities(self):
        """A uniform 20-qubit outcome and rarer outcomes retain visible nonzero percentages."""
        for probability, expected in (
            (2**-20, "0.00009537%"),
            (1e-14, "0.000000000001%"),
            (0.0001, "0.01%"),
            (0.5, "50.00%"),
            (0, "0.00%"),
        ):
            with self.subTest(probability=probability):
                self.assertEqual(probability_text(probability), expected)

    def test_wire_state_labels(self):
        """Each wire is labelled |+>, |->, pure or mixed, even when the 0/1 probabilities match, with one explanation for pure wires and another for mixed ones."""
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
                    self.assertEqual(
                        (wire.state, wire.state_tooltip), (expected, with_purity(PURE_STATE_TOOLTIP, 1.0))
                    )
            bell = Circuit(2, "00", (PlacedGate(0, "H", (0,)), PlacedGate(1, "CNOT", (0, 1))))
            wires = wire_result_labels(run(bell, settings))
            self.assertEqual(
                [(wire.state, wire.state_tooltip) for wire in wires],
                [("Mixed", with_purity(MIXED_STATE_TOOLTIP, 0.5))] * 2,
            )

    def test_measurement_outcomes_are_described_briefly(self):
        """A full measurement is shown as a ket, and a partial one names the measured wires and the basis."""
        self.assertEqual(describe_outcome((), "100000000000", "computational", 12), "|100000000000>")
        self.assertEqual(describe_outcome((0, 1, 2), "011", "hadamard", 3), "|+-->")
        self.assertEqual(describe_outcome((0, 2), "10", "computational", 3), "q0 = 1 | q2 = 0")
        self.assertEqual(describe_outcome((0, 2), "10", "hadamard", 3), "q0 = - | q2 = +")
        self.assertEqual(describe_outcome((0, 1, 2, 3, 5, 7), "100101", "computational", 8), "q0-q3, q5, q7 = 100101")
