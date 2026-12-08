"""Check that the built-in gate matrices are unitary."""

import unittest
from math import pi

import numpy as np
from numpy.testing import assert_allclose

from quantum_simulator.quantum.gates import gate_matrix

_WIRES_PER_GATE = {
    "H": 1, "X": 1, "Y": 1, "Z": 1, "S": 1, "T": 1,
    "CNOT": 2, "CNOT10": 2, "CH": 2, "CY": 2, "CZ": 2, "CS": 2, "CT": 2, "SWAP": 2,
    "TOFFOLI": 3,
}


class TestGateProperties(unittest.TestCase):
    """Check U^dagger U = I for each built-in gate."""

    def assert_unitary(self, matrix):
        adjoint = matrix.conj().T
        assert_allclose(adjoint @ matrix, np.eye(len(matrix)), rtol=0, atol=1e-12)

    def test_all_builtin_gates_are_unitary(self):
        """Every built-in gate, and Rx, Ry and Rz at several angles, are unitary."""
        for gate, wire_count in _WIRES_PER_GATE.items():
            with self.subTest(gate=gate):
                self.assert_unitary(gate_matrix(gate, wire_count))
        for gate in ("RX", "RY", "RZ"):
            for angle in (pi / 3, pi, 2 * pi):
                with self.subTest(gate=gate, angle=angle):
                    self.assert_unitary(gate_matrix(gate, 1, angle))
