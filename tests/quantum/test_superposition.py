"""Test wires that start in a superposition alpha|0> + beta|1> instead of their bit."""

import unittest
from math import sqrt

from numpy.testing import assert_allclose

from quantum_simulator import Circuit, Superposition, run


class TestSuperposition(unittest.TestCase):
    """Check wires that start in alpha|0> + beta|1>."""

    def test_superposed_wire_starts_in_its_amplitudes(self):
        """q0 starts in (|0> + i|1>)/sqrt(2) while q1 keeps its bit 1."""
        superposition = Superposition(0, 1 / sqrt(2), 1j / sqrt(2))
        state = run(Circuit(2, "01", initial_superpositions=(superposition,)))
        assert_allclose(state.amplitudes, [0, 1 / sqrt(2), 0, 1j / sqrt(2)], atol=1e-12)

    def test_amplitudes_must_be_normalized(self):
        """|alpha|^2 + |beta|^2 must equal 1."""
        with self.assertRaisesRegex(ValueError, "must satisfy"):
            Superposition(0, 1, 1)


if __name__ == "__main__":
    unittest.main()
