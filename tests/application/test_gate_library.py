"""Define custom gates and check how they are validated, imported and applied, without Qt."""

import unittest
from math import sqrt

import numpy as np
from numpy.testing import assert_allclose

from quantum_simulator import Circuit, PlacedGate, QuantumState, run
from quantum_simulator.application.gate_expressions import parse_complex
from quantum_simulator.circuits.gate_library import (
    ClashChoice,
    CircuitGate,
    ControlledGate,
    GateLibrary,
    GateOperation,
    MatrixGate,
)
from quantum_simulator.serialization.gate_document import definition_from_dict


def _hadamard(entry):
    return [
        [entry,  entry],
        [entry, -entry],
    ]


class TestMatrixGates(unittest.TestCase):
    """Check which matrices become gates and that a named matrix acts like the matrix itself."""

    def test_rounded_unitaries_are_accepted_and_others_rejected(self):
        """A rounded H matrix is accepted, while non-unitary matrices and duplicate names are rejected."""
        # Both the eight-digit and four-digit Hadamard coefficients meet the tolerance.
        for entry in (0.70710678, 0.7071):
            with self.subTest(entry=entry):
                matrix = MatrixGate("H2", _hadamard(entry)).matrix
                assert_allclose(matrix.conj().T @ matrix, np.eye(2), rtol=0, atol=1e-12)

        library = GateLibrary([MatrixGate("Rot", np.eye(2))])
        rejected = {
            "3 digits": lambda: MatrixGate("H3", _hadamard(0.707)),
            "diag(1, 1.001)": lambda: MatrixGate("Near", [[1, 0], [0, 1.001]]),
            "3x3 matrix": lambda: MatrixGate("Odd", np.eye(3)),
            "NaN entry": lambda: MatrixGate("Nan", [[np.nan, 0], [0, 1]]),
            "infinite entry": lambda: MatrixGate("Inf", [[np.inf, 0], [0, 1]]),
            # U^dagger U overflows, and the NaN error once passed every tolerance check.
            "huge entry": lambda: MatrixGate("Huge", [[1e200 + 1e200j, 0], [0, 1]]),
            "built-in name": lambda: library.check(MatrixGate("cy", np.eye(4))),
            "name of another gate": lambda: library.check(MatrixGate("ROT", [[0, 1], [1, 0]])),
        }
        for case, define in rejected.items():
            with self.subTest(case=case), self.assertRaises(ValueError):
                define()

    def test_cells_accept_numbers_and_simple_expressions(self):
        """Matrix cells accept numbers and expressions like 1/sqrt(2) and exp(i*pi/4), and reject unknown names, division by zero and code."""
        values = {
            "0.5-0.5i": 0.5 - 0.5j,
            "-i": -1j,
            "1/sqrt(2)": 1 / sqrt(2),
            "exp(i*pi/4)": (1 + 1j) / sqrt(2),
            "e^(i*pi)": -1,
            # ^ is a power, so it binds tighter than minus and times.
            "-1^2": -1,
            "2*3^2": 18,
            # A negative zero from -1 would put this on the other side of the branch cut, giving -i.
            "sqrt(-1)": 1j,
            "cos(pi)": -1,
            "-i*sin(pi/2)": -1j,
        }
        for text, expected in values.items():
            with self.subTest(text=text):
                self.assertAlmostEqual(parse_complex(text), expected)
        for text in ("", "abc", "1/0", "__import__('os')"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_complex(text)

    def test_two_wire_matrix_gate_on_reversed_wires(self):
        """A two-wire matrix gate on q3 and q0 gives the same state as applying the matrix to those wires directly."""
        # CY written out, so swapping its wires changes the result.
        matrix = [
            [1, 0,  0,   0],
            [0, 1,  0,   0],
            [0, 0,  0, -1j],
            [0, 0, 1j,   0],
        ]
        gates = (PlacedGate(0, "H", (3,)), PlacedGate(1, "U2", (3, 0)))
        circuit = Circuit(4, "0010", gates, definitions=(MatrixGate("U2", matrix),))

        expected = QuantumState(4)
        expected.initialize("0010")
        expected.apply_gate("H", 3)
        expected.apply_gate(matrix, 3, 0)
        assert_allclose(run(circuit).amplitudes, expected.amplitudes, atol=1e-12)


class TestCircuitGatesAndImports(unittest.TestCase):
    """Check how gates from circuits are validated, and how imported gates are reused or renamed."""

    def test_malformed_circuit_gates_are_rejected(self):
        """A gate built from a circuit is rejected if it has unknown gates, measurements, bad wires, no gates or contains itself."""
        def circuit_gate(gate_id, *operations, wire_count=2):
            return CircuitGate(gate_id, wire_count, tuple(GateOperation(gate, wires) for gate, wires in operations))

        library = GateLibrary()
        rejected = {
            "unknown gate": lambda: library.check(circuit_gate("Bad", ("FOO", (0,)))),
            "measurement": lambda: library.check(circuit_gate("Bad", ("MEASURE", (0,)))),
            "too few wires": lambda: library.check(circuit_gate("Bad", ("CNOT", (0,)))),
            "wire outside the gate": lambda: circuit_gate("Bad", ("H", (2,))),
            "repeated wire": lambda: circuit_gate("Bad", ("CNOT", (1, 1))),
            "no operations": lambda: circuit_gate("Bad"),
            "uses itself": lambda: GateLibrary([circuit_gate("Loop", ("Loop", (0, 1)))]),
            "cycle": lambda: GateLibrary([circuit_gate("A", ("B", (0, 1))), circuit_gate("B", ("A", (1, 0)))]),
            "operation without wires": lambda: definition_from_dict(
                {"id": "Bad", "kind": "circuit_gate", "wire_count": 1, "operations": [{"gate": "H"}]}
            ),
        }
        for case, define in rejected.items():
            with self.subTest(case=case), self.assertRaises(ValueError):
                define()

    def test_import_reuses_identical_gates_and_renames_conflicts(self):
        """Importing an identical gate reuses it. On a name clash the incoming gate is renamed, with the gates built on it, or the local gate is kept."""
        flip = MatrixGate("Flip", [[0, 1], [1, 0]])
        local = GateLibrary([flip, MatrixGate("Rot", [[0.6, -0.8], [0.8, 0.6]]), ControlledGate("CRot", "Rot", 2)])
        incoming = (
            flip,
            MatrixGate("Rot", [[0.8, -0.6], [0.6, 0.8]]),
            ControlledGate("CRot", "Rot", 2),
        )
        prompts = []

        def accept_suggestion(clash):
            prompts.append((clash.incoming.gate_id, clash.suggestion))
            return clash.suggestion

        # CRot looks identical, but its base Rot is renamed, so it needs a new name too.
        gate_import = local.plan_import(incoming, accept_suggestion)
        self.assertEqual(prompts, [("Rot", "Rot2"), ("CRot", "CRot2")])
        self.assertEqual(gate_import.renames, {"Rot": "Rot2", "CRot": "CRot2"})
        self.assertEqual(gate_import.definitions[1], ControlledGate("CRot2", "Rot2", 2))

        # Using the local Rot keeps CRot pointing at it, so CRot is reused and nothing is added.
        gate_import = local.plan_import(incoming, lambda clash: ClashChoice.USE_LOCAL)
        self.assertEqual(gate_import.definitions, ())
        self.assertEqual(gate_import.new_name("Rot"), "Rot")

        # Cancelling leaves nothing to add, and planning never changes the library.
        self.assertIsNone(local.plan_import(incoming, lambda clash: None))
        self.assertEqual([definition.gate_id for definition in local.user_definitions], ["Flip", "Rot", "CRot"])
