"""Check individual gates against their matrices and basis-state truth tables."""

import unittest
from math import sqrt

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from quantum_simulator import QuantumState


class TestGates(unittest.TestCase):
    """Apply each gate to every basis state, including on reordered wires."""

    def assert_gate_matrix(self, gate, qubit_count, matrix):
        # The columns give the gate's output for each basis input.
        for index, expected in enumerate(np.asarray(matrix).T):
            bits = format(index, f"0{qubit_count}b")
            with self.subTest(input=bits):
                state = QuantumState(qubit_count)
                state.initialize(bits)
                state.apply_gate(gate, *range(qubit_count))
                assert_allclose(state.amplitudes, expected, atol=1e-12)
                self.assertAlmostEqual(state.probabilities.sum(), 1)

    def assert_gate_permutation(self, gate, qubit_count, output_indices):
        matrix = np.eye(len(output_indices))[:, output_indices]
        self.assert_gate_matrix(gate, qubit_count, matrix)

    def test_1_qubit_h(self):
        """H turns |0> into |+> and |1> into |->."""
        matrix = np.array([
            [1,  1],
            [1, -1],
        ]) / sqrt(2)
        self.assert_gate_matrix("H", 1, matrix)

    def test_1_qubit_s(self):
        """S multiplies the |1> amplitude by i."""
        self.assert_gate_matrix("S", 1, [
            [1,  0],
            [0, 1j],
        ])

    def test_1_qubit_t(self):
        """T multiplies the |1> amplitude by e^(i*pi/4)."""
        self.assert_gate_matrix("T", 1, [
            [1, 0],
            [0, (1 + 1j) / sqrt(2)],
        ])

    def test_1_qubit_x(self):
        """X swaps |0> and |1>."""
        self.assert_gate_matrix("X", 1, [
            [0, 1],
            [1, 0],
        ])

    def test_1_qubit_y(self):
        """Y turns |0> into i|1> and |1> into -i|0>."""
        self.assert_gate_matrix("Y", 1, [
            [ 0, -1j],
            [1j,   0],
        ])

    def test_1_qubit_z(self):
        """Z keeps |0> and negates |1>."""
        self.assert_gate_matrix("Z", 1, [
            [1,  0],
            [0, -1],
        ])

    def test_2_qubit_ch(self):
        """CH applies H to the second qubit only when the first is 1."""
        matrix = [
            [1, 0,           0,            0],
            [0, 1,           0,            0],
            [0, 0, 1 / sqrt(2),  1 / sqrt(2)],
            [0, 0, 1 / sqrt(2), -1 / sqrt(2)],
        ]
        self.assert_gate_matrix("CH", 2, matrix)

    def test_2_qubit_cy(self):
        """CY applies Y to the second qubit only when the first is 1."""
        self.assert_gate_matrix("CY", 2, [
            [1, 0,  0,   0],
            [0, 1,  0,   0],
            [0, 0,  0, -1j],
            [0, 0, 1j,   0],
        ])

    def test_2_qubit_cz(self):
        """CZ negates only the |11> amplitude."""
        self.assert_gate_matrix("CZ", 2, [
            [1, 0, 0,  0],
            [0, 1, 0,  0],
            [0, 0, 1,  0],
            [0, 0, 0, -1],
        ])

    def test_2_qubit_cs(self):
        """CS multiplies only the |11> amplitude by i."""
        self.assert_gate_matrix("CS", 2, [
            [1, 0, 0,  0],
            [0, 1, 0,  0],
            [0, 0, 1,  0],
            [0, 0, 0, 1j],
        ])

    def test_2_qubit_ct(self):
        """CT multiplies only the |11> amplitude by e^(i*pi/4)."""
        self.assert_gate_matrix("CT", 2, [
            [1, 0, 0,                  0],
            [0, 1, 0,                  0],
            [0, 0, 1,                  0],
            [0, 0, 0, (1 + 1j) / sqrt(2)],
        ])

    def test_2_qubit_cnot(self):
        """CNOT flips the second bit when the first bit is 1."""
        self.assert_gate_permutation("CNOT", 2, (0, 1, 3, 2))

    def test_2_qubit_cnot10(self):
        """CNOT10 flips the first bit when the second bit is 1."""
        self.assert_gate_permutation("CNOT10", 2, (0, 3, 2, 1))

    def test_2_qubit_swap(self):
        """SWAP exchanges |01> and |10> and leaves |00> and |11> alone."""
        self.assert_gate_permutation("SWAP", 2, (0, 2, 1, 3))

    def test_3_qubit_toffoli(self):
        """Toffoli flips the third bit only when both controls are 1."""
        self.assert_gate_permutation("TOFFOLI", 3, (0, 1, 2, 3, 4, 5, 7, 6))

    def test_wire_order(self):
        """CNOT, CNOT10, SWAP and Toffoli act on the wires given, in that order, even when they are not adjacent."""
        cases = (
            ("CNOT", (3, 0), "0001", "1001"),
            ("CNOT", (3, 0), "1000", "1000"),
            ("CNOT10", (0, 2), "0010", "1010"),
            ("SWAP", (2, 0), "0011", "1001"),
            ("TOFFOLI", (3, 0, 2), "1101", "1111"),
            ("TOFFOLI", (3, 0, 2), "1100", "1100"),
            ("TOFFOLI", (3, 0, 2), "0101", "0101"),
        )
        for gate, wires, input_bits, output_bits in cases:
            with self.subTest(gate=gate, wires=wires, input=input_bits):
                state = QuantumState(4)
                state.initialize(input_bits)
                state.apply_gate(gate, *wires)

                expected = np.zeros(16)
                expected[int(output_bits, 2)] = 1
                assert_array_equal(state.amplitudes, expected)
