"""Save, reopen and validate circuit files without Qt."""

import tempfile
import unittest
from math import inf, pi
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from quantum_simulator import (
    ChannelNoise,
    Circuit,
    CircuitGate,
    GateOperation,
    PlacedGate,
    RunSettings,
    Superposition,
    run,
)
from quantum_simulator.application.editor import EditorSession
from quantum_simulator.circuits.gate_library import (
    ControlledGate,
    GateLibrary,
    MatrixGate,
)
from quantum_simulator.serialization.circuit_file import (
    load_circuit,
    save_circuit,
    shared_circuits,
)
from quantum_simulator.serialization.gate_file import export_gates, load_gates


class TestCircuitFiles(unittest.TestCase):
    """Write circuits and gate libraries to a temporary folder and read them back."""

    def test_saved_circuit_reopens_unchanged(self):
        """A saved circuit with nested custom gates reopens with the same gates, settings and amplitudes."""
        # A 4-digit rotation is stored as its nearest unitary, which must survive the round trip.
        rotation = MatrixGate("Rot", [[0.7071, -0.7071], [0.7071, 0.7071]])
        pair = CircuitGate("Pair", 2, (GateOperation("Rot", (1,)), GateOperation("CNOT", (1, 0))))
        definitions = (rotation, ControlledGate("CRot", "Rot", 2), pair, ControlledGate("CPair", "Pair", 3))
        # Nonzero initial bits, an empty column, reversed wires, a controlled gate from a circuit and a trailing empty column.
        gates = (
            PlacedGate(0, "H", (0,)),
            PlacedGate(2, "CNOT", (2, 0)),
            PlacedGate(3, "CRot", (2, 1)),
            PlacedGate(4, "CPair", (0, 2, 1)),
        )
        circuit = Circuit(3, "101", gates, column_count=6, definitions=definitions)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "demo.json"
            for settings in (RunSettings(seed=5), None):
                with self.subTest(settings=settings):
                    save_circuit(path, circuit, settings)
                    reopened, reopened_settings = load_circuit(path)

                    self.assertEqual(reopened, circuit)
                    self.assertEqual(reopened_settings, settings)
                    assert_array_equal(run(reopened, reopened_settings).amplitudes, run(circuit).amplitudes)

                    # A new session starts with no custom gates, so everything must come from the file.
                    session = EditorSession(qubits=1)
                    session.load(reopened, reopened_settings)
                    self.assertEqual(session.circuit(reopened.initial_bits), circuit)

    def test_superpositions_and_channels_reopen_and_follow_the_qubit_count(self):
        """Superposed wires and noise channels survive save and reopen, and removing their wire drops them."""
        circuit = Circuit(2, "01", (PlacedGate(0, "CNOT", (0, 1)),), initial_superpositions=(Superposition(1, 0.6, 0.8j),))
        damping = ChannelNoise("amplitude_damping", (pi / 4,), wire=1, gate="CNOT")
        settings = RunSettings(density=True, channels=(ChannelNoise("depolarizing", (0.1,)), damping))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "noisy.json"
            save_circuit(path, circuit, settings)
            reopened, reopened_settings = load_circuit(path)
        self.assertEqual(reopened, circuit)
        self.assertEqual(reopened_settings, settings)

        session = EditorSession(qubits=1)
        session.load(reopened, reopened_settings)
        session.set_qubit_count(1)
        self.assertEqual(session.superpositions, ())
        self.assertEqual(session.settings.channels, (ChannelNoise("depolarizing", (0.1,)),))

    def test_exported_gate_imports_into_empty_library(self):
        """An exported gate file holds each custom gate it needs once, and the imported gate gives the same output for every input."""
        quarter_turn = MatrixGate("QTurn", [[1, 0], [0, 1j]])
        inner = CircuitGate("Inner", 2, (GateOperation("QTurn", (1,)), GateOperation("H", (0,))))
        outer = CircuitGate("Outer", 3, (GateOperation("Inner", (2, 0)), GateOperation("Inner", (0, 1))))
        unused = MatrixGate("Unused", np.eye(2))
        library = GateLibrary([quarter_turn, inner, outer, ControlledGate("COuter", "Outer", 4), unused])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "COuter.json"
            export_gates(path, library, ["COuter"])
            definitions = load_gates(path)
        self.assertEqual([definition.gate_id for definition in definitions], ["QTurn", "Inner", "Outer", "COuter"])

        session = EditorSession(qubits=4)
        session.import_gates(definitions)
        # Column j of a gate's matrix is the state it makes from basis input j.
        assert_allclose(session.library.matrix("COuter"), library.matrix("COuter"), atol=1e-12)

    def test_rotation_angles_follow_custom_gates_through_gate_files(self):
        """Rotation angles inside a custom gate survive editing the gate and importing it under a new name."""
        angles = [pi / 2, -pi / 4, 2 * pi]
        session = EditorSession(qubits=2)
        for (gate_id, step, wire), angle in zip((("RX", 0, 0), ("RX", 0, 1), ("RZ", 1, 1)), angles):
            session.select_gate(gate_id)
            session.place(step, wire, angle)
        session.add_gate(session.gate_from_circuit("Turns"))
        session.add_gate(ControlledGate("CTurns", "Turns", 3))
        session.add_gate(ControlledGate("CRY", "RY", 2, -pi / 3))
        session.edit_gate("Turns")
        self.assertEqual([gate.angle for gate in session.gates], angles)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "turns.json"
            export_gates(path, session.library, ["CTurns", "CRY"])
            definitions = load_gates(path)

        # Another session already has a different Turns, so the incoming one is renamed and CTurns follows it.
        other = EditorSession(qubits=3)
        other.add_gate(MatrixGate("Turns", np.eye(2)))
        gate_import = other.import_gates(definitions, choose_name=lambda clash: clash.suggestion)
        self.assertEqual(gate_import.new_name("Turns"), "Turns2")
        for gate_id in ("CTurns", "CRY"):
            with self.subTest(gate=gate_id):
                assert_allclose(other.library.matrix(gate_id), session.library.matrix(gate_id), atol=1e-12)

    def test_circuits_a_file_would_reject_cannot_be_built(self):
        """Building a circuit with an invalid wire, unknown gate or bad angle fails before it can be saved."""
        invalid = {
            "unknown gate": lambda: Circuit(1, "0", (PlacedGate(0, "FOO", (0,)),)),
            "CNOT on one wire": lambda: Circuit(2, "00", (PlacedGate(0, "CNOT", (0,)),)),
            "bad initial bits": lambda: Circuit(2, "2x"),
            "too many qubits": lambda: Circuit(201, "0" * 201),
            "undefined base gate": lambda: Circuit(2, "00", definitions=(ControlledGate("CFoo", "Foo", 2),)),
            "rotation without an angle": lambda: Circuit(1, "0", (PlacedGate(0, "RX", (0,)),)),
            "angle on a fixed gate": lambda: Circuit(1, "0", (PlacedGate(0, "H", (0,), pi),)),
            "infinite angle": lambda: Circuit(1, "0", (PlacedGate(0, "RY", (0,), inf),)),
            "controlled rotation without an angle": lambda: Circuit(2, "00", definitions=(ControlledGate("CRZ", "RZ", 2),)),
            # Rotation IDs are reserved, so a file whose own Rx gate would now mean something else does not open.
            "custom gate named Rx": lambda: Circuit(
                1, "0", (PlacedGate(0, "Rx", (0,)),), definitions=(MatrixGate("Rx", np.eye(2)),)
            ),
        }
        for case, build in invalid.items():
            with self.subTest(case=case), self.assertRaises(ValueError):
                build()

    def test_shared_bell_circuit_still_opens(self):
        """The shared Bell circuit file still opens and gives 50% for 00 and 11."""
        circuit, settings = load_circuit(shared_circuits()["bell"])
        assert_allclose(run(circuit, settings).probabilities, [0.5, 0, 0, 0.5])
