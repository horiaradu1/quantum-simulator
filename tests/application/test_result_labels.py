"""Check the outcome labels used to display a circuit measurement."""

import unittest

from quantum_simulator.gui.result_labels import describe_outcome


class TestResultLabels(unittest.TestCase):
    """Check that labels show the selected wires, bits and measurement basis."""

    def test_measurement_outcomes_are_described_briefly(self):
        """Every wire gives a ket. Up to four wires are named, and more become ranges. The +/- basis reads + and -."""
        self.assertEqual(describe_outcome((), "100000000000", "computational", 12), "|100000000000>")
        self.assertEqual(describe_outcome((0, 1, 2), "011", "hadamard", 3), "|+-->")
        self.assertEqual(describe_outcome((0, 2), "10", "computational", 3), "q0 = 1 | q2 = 0")
        self.assertEqual(describe_outcome((0, 2), "10", "hadamard", 3), "q0 = - | q2 = +")
        self.assertEqual(describe_outcome((0, 1, 2, 3, 5, 7), "100101", "computational", 8), "q0-q3, q5, q7 = 100101")
