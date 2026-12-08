"""Read OpenQASM 3 programs into editor circuits: the export round trip, column order and unsupported statements."""

import unittest
from math import pi
from pathlib import Path
from tempfile import TemporaryDirectory

from numpy.testing import assert_allclose

from quantum_simulator import Circuit, ControlledGate, MatrixGate, PlacedGate, run
from quantum_simulator.circuits.gate_library import CircuitGate, GateOperation
from quantum_simulator.integrations.qasm_file import export_qasm
from quantum_simulator.integrations.qasm_import import (
    QasmImportError,
    circuit_from_qasm,
    import_qasm,
)

SWAP_WITH_PHASES = MatrixGate(
    "W",
    [
        [1, 0, 0, 0],
        [0, 0, 1j, 0],
        [0, 1, 0, 0],
        [0, 0, 0, -1],
    ],
)


class TestQasmImport(unittest.TestCase):
    """An imported program keeps its wires, phases and gate definitions, and its gates keep their order in columns."""

    def test_exported_circuit_imports_with_the_same_state(self):
        """An exported circuit imports with the same state and custom gates, and its starting bits become X gates."""
        step = CircuitGate("Step", 2, (
            GateOperation("W", (1, 0)),
            GateOperation("T", (1,)),
            GateOperation("RY", (0,), 0.7),
        ))
        circuit = Circuit(4, "1001", (
            PlacedGate(0, "H", (1,)),
            PlacedGate(1, "RX", (2,), -3 * pi / 4),
            PlacedGate(2, "CStep", (3, 2, 0)),
            PlacedGate(3, "CT", (1, 2)),
        ), definitions=(SWAP_WITH_PHASES, step, ControlledGate("CStep", "Step", 3)))

        with TemporaryDirectory() as directory:
            path = Path(directory) / "circuit.qasm"
            export_qasm(path, circuit)
            imported = import_qasm(path)

        assert_allclose(run(imported).amplitudes, run(circuit).amplitudes, atol=1e-10)
        self.assertEqual(imported.initial_bits, "0000")
        self.assertEqual(imported.gates[:2], (PlacedGate(0, "X", (0,)), PlacedGate(0, "X", (3,))))
        kinds = {definition.gate_id: type(definition) for definition in imported.definitions}
        self.assertEqual(kinds, {"W": MatrixGate, "Step": CircuitGate, "CStep": ControlledGate})
        library = imported.gate_library()
        assert_allclose(library.matrix("W"), SWAP_WITH_PHASES.matrix, atol=1e-10)

    def test_gates_take_the_first_column_after_the_gates_crossing_their_wires(self):
        """Imported gates keep the register order and go in the first free column after earlier gates on their wires."""
        circuit = circuit_from_qasm("""OPENQASM 3.0;
include "stdgates.inc";
qubit[2] a;
qubit b;
x a[0];
h a[1];
cx a[0], b;
t a[1];
rz(pi / 4) b;
""")
        self.assertEqual(circuit.gates, (
            PlacedGate(0, "X", (0,)),
            PlacedGate(0, "H", (1,)),
            PlacedGate(1, "CNOT", (0, 2)),
            PlacedGate(2, "T", (1,)),
            PlacedGate(2, "RZ", (2,), pi / 4),
        ))

    def test_unsupported_statements_are_reported_with_their_lines(self):
        """Unsupported statements and syntax errors are reported with their line numbers."""
        program = """OPENQASM 3.0;
include "stdgates.inc";
qubit[2] q;
bit[2] c;
h q[0];
c[0] = measure q[0];
if (c[0]) x q[1];
reset q[1];
ctrl @ x q[0], q[1];
sdg q[0];
"""
        with self.assertRaises(QasmImportError) as raised:
            circuit_from_qasm(program)
        self.assertEqual(str(raised.exception), "The circuit cannot be imported:\nLine 4: A classical variable cannot be shown in the editor.\nLine 6: Measurement cannot be shown in the editor.\nLine 7: Classical control (if) cannot be shown in the editor.\nLine 8: Reset cannot be shown in the editor.\nLine 9: A gate modifier such as ctrl is only supported inside a gate definition.\nLine 10: The gate sdg is not supported.")

        with self.assertRaisesRegex(QasmImportError, "^Line 3: this is not valid OpenQASM 3.$"):
            circuit_from_qasm("OPENQASM 3.0;\nqubit q;\nh q q;\n")

    def test_invalid_registers_and_unsupported_barriers_are_located(self):
        """Oversized registers are rejected before using memory, and unsupported operations are reported where they appear."""
        for statement, reason in (
            ("qubit[2 ** 80] other;", "at most"),
            ("qubit q;", "already declared"),
            ("barrier q;", "barrier"),
            ("rx((-1) ** 0.5) q;", "cannot be evaluated"),
        ):
            with self.subTest(statement=statement), self.assertRaisesRegex(QasmImportError, f"Line 3: .*{reason}"):
                circuit_from_qasm("OPENQASM 3.0;\nqubit q;\n" + statement)
