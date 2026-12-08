"""Test density matrices: gates, the state of one qubit, measuring part of a register, and fidelity."""

import unittest
from math import sqrt

import numpy as np
from numpy.testing import assert_allclose

from quantum_simulator import DensityMatrixState, QuantumState, fidelity


def bell_pair(seed=None):
    state = DensityMatrixState(2, rng=np.random.default_rng(seed))
    state.apply_gate("H", 0)
    state.apply_gate("CNOT", 0, 1)
    return state


class TestDensityState(unittest.TestCase):
    """Check density matrices against the state vectors they describe."""

    def test_controlled_gate_matches_kronecker_product(self):
        """Y on q0 controlled by q2 matches the matrix built with Kronecker products, for a state vector and a mixed state."""
        identity = np.eye(2)
        pauli_y = np.array([
            [0, -1j],
            [1j, 0],
        ])
        control_zero = np.kron(np.kron(identity, identity), np.diag([1, 0]))
        control_one = np.kron(np.kron(pauli_y, identity), np.diag([0, 1]))
        full_gate = control_zero + control_one

        amplitudes = np.arange(1, 9) + 1j * np.arange(8, 0, -1)
        amplitudes /= np.linalg.norm(amplitudes)
        vector = QuantumState.from_amplitudes(amplitudes)
        vector.apply_gate("Y", 0, controls=(2,))
        assert_allclose(vector.amplitudes, full_gate @ amplitudes)

        rho = 0.6 * np.outer(amplitudes, amplitudes.conj()) + 0.4 * np.eye(8) / 8
        density = DensityMatrixState.from_matrix(rho)
        density.apply_gate("Y", 0, controls=(2,))
        assert_allclose(density.density_matrix(), full_gate @ rho @ full_gate.conj().T)

    def test_partial_trace_with_reordered_wires(self):
        """The density matrix of q2 and q0, in that order, is the full matrix with q1 traced out."""
        amplitudes = np.array([1, 2j, 3j, 4, 5j, 6, 7, 8j])
        amplitudes /= np.linalg.norm(amplitudes)
        rho = np.outer(amplitudes, amplitudes.conj())
        # In q2,q0 order (00, 01, 10, 11), these are the register indices for each q1.
        q1_zero = [0, 4, 1, 5]
        q1_one = [2, 6, 3, 7]
        expected = rho[np.ix_(q1_zero, q1_zero)] + rho[np.ix_(q1_one, q1_one)]
        density = DensityMatrixState.from_matrix(rho)
        assert_allclose(density.density_matrix(2, 0), expected)
        assert_allclose(density.probabilities_of(2, 0), expected.diagonal().real)

    def test_kraus_channel_on_one_bell_wire(self):
        """Amplitude damping on one Bell qubit moves probability from |11> to |10> and shrinks the off-diagonal terms."""
        p = 0.36
        no_decay = np.diag([1, sqrt(1 - p)])
        decay = np.array([
            [0, sqrt(p)],
            [0,       0],
        ])
        state = bell_pair()
        state.apply_channel([no_decay, decay], 1)
        expected = np.array([
            [1,           0, 0, sqrt(1 - p)],
            [0,           0, 0,           0],
            [0,           0, p,           0],
            [sqrt(1 - p), 0, 0,       1 - p],
        ]) / 2
        assert_allclose(state.density_matrix(), expected, atol=1e-12)

    def test_gates_match_the_state_vector(self):
        """Gates on a density matrix give |psi><psi| of the same gates on a state vector."""
        operations = (
            ("H", (0,), ()),
            ("T", (2,), (0,)),
            ("CY", (3, 1), ()),
            ("SWAP", (0, 3), ()),
            ("H", (2,), ()),
        )
        vector = QuantumState(4)
        density = DensityMatrixState(4)
        for gate, wires, controls in operations:
            vector.apply_gate(gate, *wires, controls=controls)
            density.apply_gate(gate, *wires, controls=controls)

        amplitudes = vector.amplitudes
        assert_allclose(density.density_matrix(), np.outer(amplitudes, amplitudes.conj()), atol=1e-12)

    def test_measuring_one_qubit_of_a_bell_pair(self):
        """Each qubit of a Bell pair alone is fully mixed, and measuring q0 leaves q1 with the same bit."""
        for seed in range(4):
            with self.subTest(seed=seed):
                state = bell_pair(seed)
                assert_allclose(state.density_matrix(1), np.eye(2) / 2, atol=1e-12)

                bit = state.measure(0)
                expected = np.zeros((2, 2))
                expected[int(bit), int(bit)] = 1
                assert_allclose(state.density_matrix(1), expected, atol=1e-12)
                self.assertEqual(state.measure(1), bit)

    def test_matrix_inspection_and_fidelity_validation(self):
        """Reading the density matrix gives a copy, and fidelity rejects an invalid matrix or a different qubit count."""
        state = DensityMatrixState(1)
        state.apply_gate("H", 0)
        state.apply_gate("S", 0)
        matrix = state.density_matrix(0)
        assert_allclose(matrix, np.array([[1, -1j], [1j, 1]]) / 2)
        assert_allclose(matrix, matrix.conj().T)
        matrix[:] = 0
        self.assertAlmostEqual(state.trace, 1)
        with self.assertRaises(ValueError):
            state.fidelity(np.diag([2, -1]))
        self.assertAlmostEqual(state.fidelity(np.diag([1, 0])), 0.5)
        vector = QuantumState(11)
        self.assertAlmostEqual(fidelity(vector, vector), 1)
        with self.assertRaises(ValueError):
            fidelity(vector, state)

    def test_fidelity(self):
        """Fidelity is 1 after a global phase, 0 between |0> and |1>, and 1/2 between |0> and |+> or a fully mixed qubit."""
        vector = QuantumState(2)
        vector.apply_gate("H", 0)
        vector.apply_gate("CNOT", 0, 1)
        vector.apply_gate("T", 1)
        density = DensityMatrixState.from_state(vector)
        self.assertAlmostEqual(density.fidelity(np.exp(0.7j) * vector.amplitudes), 1)

        zero = DensityMatrixState(1)
        self.assertAlmostEqual(zero.fidelity([0, 1]), 0)
        self.assertAlmostEqual(zero.fidelity(np.array([1, 1]) / sqrt(2)), 0.5)
        self.assertAlmostEqual(zero.fidelity(np.eye(2) / 2), 0.5)

    def test_fidelity_of_noncommuting_mixed_states(self):
        """Fidelity of two mixed one-qubit states matches the value worked out by hand, 0.82."""
        rho = np.array([
            [0.5, 0.3],
            [0.3, 0.5],
        ])
        sigma = np.array([
            [0.5, -0.3j],
            [0.3j,  0.5],
        ])
        # Tr(rho sigma) = 0.5 and both determinants are 0.16.
        self.assertAlmostEqual(DensityMatrixState.from_matrix(rho).fidelity(sigma), 0.82)
