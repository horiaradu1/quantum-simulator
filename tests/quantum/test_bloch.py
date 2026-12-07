"""Verify qubit Bloch coordinates for basis states, phase and entanglement."""

import unittest

from numpy.testing import assert_allclose

from quantum_simulator import DensityMatrixState, QuantumState


class TestBlochVector(unittest.TestCase):
    """Check selected-wire reductions in both state representations."""

    def test_pure_states_and_bell_pair(self):
        """The Bloch vector of |0> points up, |+> along x and S|+> along y, and each Bell qubit sits at the center."""
        for state_class in (QuantumState, DensityMatrixState):
            with self.subTest(state=state_class.__name__):
                state = state_class(3)
                assert_allclose(state.bloch_vector(2), (0, 0, 1))
                state.apply_gate("H", 2)
                assert_allclose(state.bloch_vector(2), (1, 0, 0), atol=1e-12)
                state.apply_gate("S", 2)
                assert_allclose(state.bloch_vector(2), (0, 1, 0), atol=1e-12)
                state.apply_gate("CNOT", 2, 0)
                assert_allclose(state.bloch_vector(0), (0, 0, 0), atol=1e-12)
                assert_allclose(state.bloch_vector(2), (0, 0, 0), atol=1e-12)
                assert_allclose(state.bloch_vector(1), (0, 0, 1))
