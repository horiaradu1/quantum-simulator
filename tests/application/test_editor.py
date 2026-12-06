"""Check the editor session's rules for changing a circuit, without Qt."""

import unittest
from threading import Event
from unittest.mock import patch

from numpy.testing import assert_array_equal
from qiskit.quantum_info import Statevector

from quantum_simulator.application.editor import EditorSession, Placement
from quantum_simulator.application.result_history import RecordedMeasurement
from quantum_simulator.circuits.circuit import PlacedGate
from quantum_simulator.circuits.gate_library import (
    CircuitGate,
    ControlledGate,
    GateOperation,
    MatrixGate,
)
from quantum_simulator.quantum.state import QuantumState
from quantum_simulator.simulation.simulators import QISKIT


def _run(session, initial_bits, name="Untitled"):
    for _ in session.run_steps(initial_bits, name):
        pass


class TestEditorSession(unittest.TestCase):
    """Edit a circuit through the session and check its gates and last result."""

    def test_obsolete_runs_cannot_publish_results(self):
        """Editing or starting a newer run cancels an iterator even before its first step."""
        session = EditorSession(qubits=1)
        session.select_gate("X")
        session.place(0, 0)
        active = session.run_steps("0")
        next(active)
        session.clear()
        self.assertEqual(list(active), [])
        self.assertIsNone(session.result)

        session.place(0, 0)
        unstarted = session.run_steps("0")
        older = session.run_steps("0")
        next(older)
        _run(session, "1")
        latest = session.result
        self.assertEqual(latest.sample(), "0")
        self.assertEqual(list(unstarted), [])
        self.assertEqual(list(older), [])
        self.assertIs(session.result, latest)

    def test_older_qiskit_run_cannot_replace_a_newer_one(self):
        """A Qiskit step returns while its worker holds the SDK call. After an edit and newer runs, the older run's result is discarded, and an abandoned run still waiting for the worker never starts."""
        held = Event()
        release = Event()
        run_statevector = Statevector.from_instruction

        def hold_first_run(circuit):
            if not held.is_set():
                held.set()
                release.wait(5)
            return run_statevector(circuit)

        session = EditorSession(qubits=1)
        session.simulator = QISKIT
        session.select_gate("X")
        session.place(0, 0)
        with patch.object(Statevector, "from_instruction", side_effect=hold_first_run) as statevector:
            older = session.run_steps("0")
            next(older)
            self.assertTrue(held.wait(5))
            session.remove_at(0, 0)
            abandoned = session.run_steps("0")
            next(abandoned)
            abandoned.close()
            newer = session.run_steps("0")
            release.set()
            self.assertEqual(list(older), [])
            for _ in newer:
                pass
        self.assertEqual(statevector.call_count, 2)
        self.assertEqual(session.results.current.run_number, 1)
        self.assertIsNone(session.results.previous)
        assert_array_equal(session.result.amplitudes, [1, 0])

    def test_invalid_cell_preserves_pending_control(self):
        """An invalid cell leaves a pending CNOT ready for its original target."""
        session = EditorSession(qubits=2)
        session.select_gate("CNOT")
        self.assertIs(session.place(0, 0), Placement.WAITING)
        for step, wire in ((1, 2), (1, -1), (1, True), (-1, 1), (0.5, 1)):
            with self.subTest(step=step, wire=wire), self.assertRaises(ValueError):
                session.place(step, wire)
        self.assertIs(session.place(0, 1), Placement.PLACED)
        self.assertEqual(session.gates, [PlacedGate(0, "CNOT", (0, 1))])

    def test_edits_discard_last_result(self):
        """Placing, removing or clearing gates discards the last run's result."""
        session = EditorSession(qubits=2)
        session.place(0, 0)
        for edit in ("place", "remove", "clear"):
            with self.subTest(edit=edit):
                _run(session, "00")
                self.assertIsNotNone(session.result)

                if edit == "place":
                    session.place(1, 1)
                elif edit == "remove":
                    session.remove_at(1, 1)
                else:
                    session.clear()
                self.assertIsNone(session.result)

    def test_history_keeps_the_result_before_each_run_or_measurement(self):
        """After an edit and a rerun, the earlier run is previous. Measuring keeps the unmeasured state as previous. Failed and cancelled runs change neither."""
        session = EditorSession(qubits=2)
        session.place(0, 0)
        _run(session, "00", "Plus")
        plus = session.result

        session.select_gate("X")
        session.place(1, 1)
        self.assertIsNone(session.result)
        self.assertIs(session.results.current.state, plus)
        _run(session, "00", "Plus and X")
        self.assertIs(session.results.previous.state, plus)

        unmeasured = session.result
        amplitudes = unmeasured.amplitudes
        bits = session.measure((0,), "computational")
        self.assertIs(session.results.previous.state, unmeasured)
        assert_array_equal(unmeasured.amplitudes, amplitudes)
        measured = session.results.current
        self.assertIs(measured.state, session.result)
        self.assertEqual(measured.name, "Plus and X")
        self.assertEqual(measured.run_number, 2)
        self.assertEqual(measured.measurements, (RecordedMeasurement((0,), bits, "computational"),))

        cancelled = session.run_steps("00", "Cancelled")
        next(cancelled)
        session.invalidate_result()
        self.assertEqual(list(cancelled), [])
        with patch.object(QuantumState, "apply_gate", side_effect=ValueError("invalid gate")), self.assertRaises(ValueError):
            _run(session, "00", "Failed")
        self.assertIs(session.results.current, measured)
        self.assertIs(session.results.previous.state, unmeasured)

    def test_fewer_qubits_remove_gates_on_missing_wires(self):
        """Lowering the qubit count removes gates on missing wires and reselects H if needed."""
        session = EditorSession(qubits=3)
        session.place(0, 0)
        session.select_gate("TOFFOLI")
        for wire in (0, 1, 2):
            session.place(1, wire)

        session.set_qubit_count(2)

        self.assertEqual(session.gates, [PlacedGate(0, "H", (0,))])
        self.assertEqual(session.selected_gate, "H")

    def test_gates_in_use_cannot_be_deleted(self):
        """A custom gate can be deleted only when no placed gate, controlled gate or gate from a circuit uses it."""
        session = EditorSession(qubits=2)
        rotation = MatrixGate("Rot", [[0.6, -0.8], [0.8, 0.6]])
        pair = CircuitGate("Pair", 2, (GateOperation("Rot", (1,)), GateOperation("CNOT", (0, 1))))
        session.library.add(rotation, ControlledGate("CRot", "Rot", 2), pair)
        session.select_gate("CRot")
        session.place(0, 0)
        session.place(0, 1)

        # H is built in, CRot is placed, and CRot and Pair are built from Rot.
        for gate_id in ("H", "CRot", "Rot"):
            with self.subTest(gate=gate_id), self.assertRaises(ValueError):
                session.delete_gate(gate_id)

        session.remove_at(0, 0)
        session.delete_gate("CRot")
        with self.assertRaisesRegex(ValueError, "Pair is built from Rot"):
            session.delete_gate("Rot")
        session.delete_gate("Pair")
        session.delete_gate("Rot")
        self.assertEqual(session.library.user_definitions, ())

    def test_gate_is_opened_and_saved_like_a_circuit(self):
        """Opening a gate replaces the circuit. Saving it changes the gate for every use, and a new circuit replaces it."""
        session = EditorSession(qubits=2)
        session.library.add(CircuitGate("Inner", 1, (GateOperation("H", (0,)),)))

        session.edit_gate("Inner")
        self.assertEqual((session.qubits, session.gates), (1, [PlacedGate(0, "H", (0,))]))
        # The open gate cannot be placed inside itself or deleted.
        self.assertFalse(session.can_place("Inner"))
        self.assertIsNotNone(session.deletion_blocker("Inner"))

        session.remove_at(0, 0)
        session.select_gate("X")
        session.place(0, 0)
        session.save_gate()
        self.assertEqual(session.library.circuit_gate("Inner").operations, (GateOperation("X", (0,)),))
        self.assertFalse(session.modified)

        session.new_circuit()
        self.assertEqual((session.open_gate, session.gates), (None, []))

