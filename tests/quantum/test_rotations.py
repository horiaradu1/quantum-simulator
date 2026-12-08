"""Check Rx, Ry and Rz on known states, with each placement's own angle."""

import unittest
from math import pi, sqrt

import numpy as np
from numpy.testing import assert_allclose

from quantum_simulator import Circuit, ControlledGate, PlacedGate, run


class TestRotations(unittest.TestCase):
    """Run rotations through circuits and compare amplitudes, including their phases."""

    def test_ry_third_turn_gives_one_a_quarter_of_the_time(self):
        """Ry(pi/3) on |0> gives 1 a quarter of the time."""
        circuit = Circuit(1, "0", (PlacedGate(0, "RY", (0,), pi / 3),))
        assert_allclose(run(circuit).probabilities, [0.75, 0.25], atol=1e-12)

    def test_rx_half_turn_gives_minus_i_one(self):
        """Rx(pi) turns |0> into -i|1>."""
        circuit = Circuit(1, "0", (PlacedGate(0, "RX", (0,), pi),))
        assert_allclose(run(circuit).amplitudes, [0, -1j], atol=1e-12)

    def test_rz_changes_relative_phase_only(self):
        """Rz(pi) turns |+> into |-> up to a global phase, without changing the 0/1 probabilities."""
        circuit = Circuit(1, "0", (PlacedGate(0, "H", (0,)), PlacedGate(1, "RZ", (0,), pi)))
        state = run(circuit)
        assert_allclose(state.amplitudes, np.array([-1j, 1j]) / sqrt(2), atol=1e-12)
        assert_allclose(state.probabilities, [0.5, 0.5], atol=1e-12)
        assert_allclose(state.probabilities_of(basis="hadamard"), [0, 1], atol=1e-12)

    def test_controlled_full_turn_keeps_its_sign(self):
        """Controlled Rx(2*pi) is a -1 phase, so it turns a |+> control into |->."""
        full_turn = ControlledGate("CRX", "RX", 2, 2 * pi)
        circuit = Circuit(2, "00", (PlacedGate(0, "H", (0,)), PlacedGate(1, "CRX", (0, 1))), definitions=(full_turn,))
        assert_allclose(run(circuit).amplitudes, np.array([1, 0, -1, 0]) / sqrt(2), atol=1e-12)
