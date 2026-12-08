"""Verify that exported files reproduce the simulator's ideal circuits in Qiskit."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from qiskit import qasm3
from qiskit.quantum_info import Operator, Statevector

from quantum_simulator import Circuit, ControlledGate, MatrixGate, PlacedGate, run
from quantum_simulator.circuits.gate_library import CircuitGate, GateOperation
from quantum_simulator.integrations.qasm_file import export_qasm


class TestQasmFile(unittest.TestCase):
    """Round-trip exported circuits through Qiskit's OpenQASM 3 importer."""

    def test_dense_matrix_definitions(self):
        """One-, two- and three-wire matrix gates exported to OpenQASM keep every entry and phase."""
        rng = np.random.default_rng(42)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "matrix.qasm"
            for width in (1, 2, 3):
                with self.subTest(width=width):
                    shape = (2**width, 2**width)
                    matrix, _ = np.linalg.qr(rng.normal(size=shape) + 1j * rng.normal(size=shape))
                    gate = MatrixGate("Dense", matrix)
                    placement = PlacedGate(0, "Dense", tuple(range(width)))
                    export_qasm(path, Circuit(width, "0" * width, (placement,), definitions=(gate,)))
                    imported = qasm3.load(path).reverse_bits()
                    np.testing.assert_allclose(Operator(imported).data, matrix, atol=1e-10)

    def test_controlled_custom_matrix_preserves_wire_order_and_phase(self):
        """A controlled custom gate on reordered wires keeps its relative phase in OpenQASM."""
        matrix = MatrixGate("Matrix", 1j * np.array([
            [0, 0, 1, 0],
            [0, 0, 0, 1],
            [1, 0, 0, 0],
            [0, 1, 0, 0],
        ]))
        composite = CircuitGate("Sequence", 2, (
            GateOperation("Matrix", (0, 1)),
            GateOperation("T", (1,)),
        ))
        controlled = ControlledGate("Control", "Sequence", 3)
        circuit = Circuit(3, "001", (
            PlacedGate(0, "H", (1,)),
            PlacedGate(2, "Control", (1, 2, 0)),
        ), definitions=(matrix, composite, controlled))

        with TemporaryDirectory() as directory:
            path = Path(directory) / "custom.qasm"
            export_qasm(path, circuit)
            imported = qasm3.load(path)

        # Reverse the basis axes to compare with the simulator's q0-left labels.
        expected = run(circuit).amplitudes.reshape((2,) * circuit.qubits).T.ravel()
        self.assertTrue(Statevector.from_instruction(imported).equiv(expected))

    def test_controlled_phase_gates(self):
        """CS and CT keep their pi/2 and pi/4 phases in OpenQASM, also with an extra control."""
        controlled = ControlledGate("ControlT", "CT", 3)
        circuit = Circuit(3, "000", (
            PlacedGate(0, "H", (0,)),
            PlacedGate(0, "H", (1,)),
            PlacedGate(0, "H", (2,)),
            PlacedGate(1, "CS", (2, 0)),
            PlacedGate(2, "ControlT", (0, 2, 1)),
        ), definitions=(controlled,))

        with TemporaryDirectory() as directory:
            path = Path(directory) / "phases.qasm"
            export_qasm(path, circuit)
            imported = qasm3.load(path)

        expected = run(circuit).amplitudes.reshape((2,) * circuit.qubits).T.ravel()
        self.assertTrue(Statevector.from_instruction(imported).equiv(expected))
