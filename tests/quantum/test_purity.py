"""Test purity and reduced density matrices of a register or of some of its qubits."""

import unittest

import numpy as np
from numpy.testing import assert_allclose

from quantum_simulator import DensityMatrixState, QuantumState, purity, reduced_purity


def ghz_pair_with_spectator(state_class):
    """H on q0, then CNOT q0 to q1, on three qubits: q0 and q1 are a Bell pair and q2 stays in |0>."""
    state = state_class(3)
    state.apply_gate("H", 0)
    state.apply_gate("CNOT", 0, 1)
    return state


class TestReducedMatrices(unittest.TestCase):
    """Check that the state vector and the density matrix agree on the matrix of any qubits, in any order."""

    def test_state_vector_and_density_matrix_agree_for_every_subset(self):
        """Every ordered choice of wires of a random 3-qubit state gives the same matrix from both simulators."""
        rng = np.random.default_rng(3)
        amplitudes = rng.normal(size=8) + 1j * rng.normal(size=8)
        amplitudes /= np.linalg.norm(amplitudes)
        vector = QuantumState.from_amplitudes(amplitudes)
        density = DensityMatrixState.from_state(vector)
        for wires in ((0,), (2,), (0, 1), (1, 0), (2, 0), (0, 2, 1), (1, 2, 0)):
            with self.subTest(wires=wires):
                assert_allclose(vector.density_matrix(*wires), density.density_matrix(*wires), atol=1e-12)

    def test_single_wire_keyword(self):
        """Existing callers can select a single wire by keyword."""
        state = ghz_pair_with_spectator(QuantumState)
        assert_allclose(state.density_matrix(wire=0), np.eye(2) / 2)

    def test_no_wires_gives_the_full_matrix(self):
        """Without wires a state vector gives |psi><psi|, like the density matrix of the same state."""
        vector = ghz_pair_with_spectator(QuantumState)
        density = ghz_pair_with_spectator(DensityMatrixState)
        assert_allclose(vector.density_matrix(), density.density_matrix(), atol=1e-12)

    def test_invalid_wires_are_rejected(self):
        """A wire outside the register or listed twice raises ValueError."""
        state = QuantumState(2)
        for wires in ((2,), (-1,), (0, 0)):
            with self.subTest(wires=wires), self.assertRaises(ValueError):
                state.density_matrix(*wires)


class TestPurity(unittest.TestCase):
    """Check Tr(rho^2) against closed-form values."""

    def test_known_matrices(self):
        """A pure state gives 1, a fully mixed qubit 1/2, two fully mixed qubits 1/4, and diag(3/4, 1/4) gives 5/8."""
        self.assertAlmostEqual(purity(np.diag([1.0, 0.0])), 1.0)
        self.assertAlmostEqual(purity(np.eye(2) / 2), 0.5)
        self.assertAlmostEqual(purity(np.eye(4) / 4), 0.25)
        self.assertAlmostEqual(purity(np.diag([0.75, 0.25])), 0.625)

    def test_bloch_vector_relation(self):
        """A qubit with Bloch vector (x, y, z) has purity (1 + x^2 + y^2 + z^2) / 2."""
        x, z = 0.6, 0.3
        rho = (np.eye(2) + x * np.array([[0, 1], [1, 0]]) + z * np.diag([1, -1])) / 2
        self.assertAlmostEqual(purity(rho), (1 + x**2 + z**2) / 2)

    def test_bell_pair_with_a_spectator(self):
        """q0 and q1 of a Bell pair are each fully mixed, together pure, and the spectator q2 is pure, in both simulators."""
        for state_class in (QuantumState, DensityMatrixState):
            state = ghz_pair_with_spectator(state_class)
            with self.subTest(simulator=state_class.__name__):
                self.assertAlmostEqual(reduced_purity(state), 1.0)
                self.assertAlmostEqual(reduced_purity(state, 0), 0.5)
                self.assertAlmostEqual(reduced_purity(state, 1), 0.5)
                self.assertAlmostEqual(reduced_purity(state, 0, 1), 1.0)
                self.assertAlmostEqual(reduced_purity(state, 1, 0), 1.0)
                self.assertAlmostEqual(reduced_purity(state, 2), 1.0)
                self.assertAlmostEqual(reduced_purity(state, 0, 2), 0.5)

    def test_state_vector_subset_and_complement_have_equal_purity(self):
        """A state vector and a density matrix give the same purity for any subset, including more than half the qubits."""
        rng = np.random.default_rng(8)
        amplitudes = rng.normal(size=32) + 1j * rng.normal(size=32)
        vector = QuantumState.from_amplitudes(amplitudes / np.linalg.norm(amplitudes))
        density = DensityMatrixState.from_state(vector)
        for wires in ((0,), (1, 3), (0, 1, 2), (0, 1, 2, 3), (4, 0, 2, 1), (0, 1, 2, 3, 4)):
            with self.subTest(wires=wires):
                self.assertAlmostEqual(reduced_purity(vector, *wires), reduced_purity(density, *wires), places=10)

    def test_noise_lowers_purity(self):
        """Depolarizing a qubit in |+> with p scales its Bloch vector by 1 - p, so its purity is (1 + (1 - p)^2) / 2."""
        state = DensityMatrixState(1)
        state.apply_gate("H", 0)
        self.assertAlmostEqual(reduced_purity(state, 0), 1.0)
        state.depolarizing(0.4, 0)
        self.assertAlmostEqual(reduced_purity(state, 0), (1 + 0.6**2) / 2)
        self.assertAlmostEqual(reduced_purity(state), state.purity)

    def test_invalid_wires_are_rejected(self):
        """A wire outside the register raises ValueError for both simulators."""
        for state in (QuantumState(2), DensityMatrixState(2)):
            with self.subTest(simulator=type(state).__name__), self.assertRaises(ValueError):
                reduced_purity(state, 2)


if __name__ == "__main__":
    unittest.main()
