"""Check individual gates against their matrices and basis-state truth tables."""

import unittest
from math import sqrt

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from quantum_simulator import QuantumState


class TestGates(unittest.TestCase):
    """Apply gates to basis states and superpositions, including on reordered wires."""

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
        """H maps |0> to |+> and |1> to |->."""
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
        """T adds a phase of pi/4 to |1>."""
        self.assert_gate_matrix("T", 1, [
            [1, 0],
            [0, (1 + 1j) / sqrt(2)],
        ])

    def test_1_qubit_x(self):
        """X exchanges |0> and |1>."""
        self.assert_gate_matrix("X", 1, [
            [0, 1],
            [1, 0],
        ])

    def test_1_qubit_y(self):
        """Y maps |0> to i|1> and |1> to -i|0>."""
        self.assert_gate_matrix("Y", 1, [
            [ 0, -1j],
            [1j,   0],
        ])

    def test_1_qubit_z(self):
        """Z leaves |0> fixed and negates |1>."""
        self.assert_gate_matrix("Z", 1, [
            [1,  0],
            [0, -1],
        ])

    def test_1_qubit_x_and_y_on_superposition(self):
        """X exchanges the amplitudes, and Y also gives them opposite imaginary phases."""
        # The first column prepares amplitudes [0.6, 0.8] from |0>.
        preparation = [
            [0.6, -0.8],
            [0.8,  0.6],
        ]
        for gate, expected in (("X", [0.8, 0.6]), ("Y", [-0.8j, 0.6j])):
            with self.subTest(gate=gate):
                state = QuantumState(1)
                state.apply_gate(preparation, 0)
                state.apply_gate(gate, 0)
                assert_allclose(state.amplitudes, expected)

    def test_2_qubit_ch(self):
        """CH applies H to the second wire only when the first bit is 1."""
        matrix = [
            [1, 0,           0,            0],
            [0, 1,           0,            0],
            [0, 0, 1 / sqrt(2),  1 / sqrt(2)],
            [0, 0, 1 / sqrt(2), -1 / sqrt(2)],
        ]
        self.assert_gate_matrix("CH", 2, matrix)

    def test_2_qubit_cy(self):
        """CY applies Y to the target only when the control is 1."""
        self.assert_gate_matrix("CY", 2, [
            [1, 0,  0,   0],
            [0, 1,  0,   0],
            [0, 0,  0, -1j],
            [0, 0, 1j,   0],
        ])

    def test_2_qubit_cz(self):
        """CZ negates the amplitude of 11 and leaves the other inputs unchanged."""
        self.assert_gate_matrix("CZ", 2, [
            [1, 0, 0,  0],
            [0, 1, 0,  0],
            [0, 0, 1,  0],
            [0, 0, 0, -1],
        ])

    def test_2_qubit_cs(self):
        """CS multiplies the amplitude of 11 by i."""
        self.assert_gate_matrix("CS", 2, [
            [1, 0, 0,  0],
            [0, 1, 0,  0],
            [0, 0, 1,  0],
            [0, 0, 0, 1j],
        ])

    def test_2_qubit_ct(self):
        """CT multiplies the amplitude of 11 by e^(i*pi/4)."""
        self.assert_gate_matrix("CT", 2, [
            [1, 0, 0,                  0],
            [0, 1, 0,                  0],
            [0, 0, 1,                  0],
            [0, 0, 0, (1 + 1j) / sqrt(2)],
        ])

    def test_2_qubit_controlled_gates_on_superposed_control(self):
        """With the control in |+> and the target in |1>, only the control-1 branch changes."""
        cases = (
            ("CY", np.array([0, 1, -1j, 0]) / sqrt(2)),
            ("CZ", np.array([0, 1, 0, -1]) / sqrt(2)),
            ("CS", np.array([0, 1, 0, 1j]) / sqrt(2)),
            ("CT", np.array([0, 1, 0, (1 + 1j) / sqrt(2)]) / sqrt(2)),
        )
        for gate, expected in cases:
            with self.subTest(gate=gate):
                state = QuantumState(2)
                state.initialize("01")
                state.apply_gate("H", 0)
                state.apply_gate(gate, 0, 1)
                assert_allclose(state.amplitudes, expected, atol=1e-12)

    def test_2_qubit_cnot(self):
        """CNOT flips the second bit when the first bit is 1."""
        self.assert_gate_permutation("CNOT", 2, (0, 1, 3, 2))

    def test_2_qubit_cnot10(self):
        """CNOT10 flips the first bit when the second bit is 1."""
        self.assert_gate_permutation("CNOT10", 2, (0, 3, 2, 1))

    def test_2_qubit_swap(self):
        """SWAP exchanges |01> and |10> and preserves |00> and |11>."""
        self.assert_gate_permutation("SWAP", 2, (0, 2, 1, 3))

    def test_3_qubit_toffoli(self):
        """Toffoli flips the third bit only when both controls are 1."""
        self.assert_gate_permutation("TOFFOLI", 3, (0, 1, 2, 3, 4, 5, 7, 6))

    def test_control_wires(self):
        """X with control wires, as a tuple or a NumPy array, flips the target only when every control is 1."""
        cases = (
            ((0,), "000", "000"),
            (np.array([0]), "000", "000"),
            (np.array([0]), "100", "110"),
            (np.array([2, 0]), "100", "100"),
            (np.array([2, 0]), "101", "111"),
        )
        for controls, input_bits, output_bits in cases:
            with self.subTest(controls=controls, input=input_bits):
                state = QuantumState(3)
                state.initialize(input_bits)
                state.apply_gate("X", 1, controls=controls)

                expected = np.zeros(8)
                expected[int(output_bits, 2)] = 1
                assert_array_equal(state.amplitudes, expected)

    def test_wire_order(self):
        """Gates on separated wires use the supplied wire order for controls and targets."""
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
