"""Exercise gate placement, the desktop Run workflow, and cleanup after simulation."""

import gc
import os
import sys
import tempfile
import unittest
import weakref
from contextlib import contextmanager
from functools import partial
from math import pi
from pathlib import Path
from threading import Event
from time import perf_counter, sleep
from unittest.mock import patch

import keyring
import numpy as np
from keyring.backend import KeyringBackend
from keyring.errors import PasswordDeleteError
from numpy.testing import assert_allclose, assert_array_equal
from PySide6.QtCore import QEvent, QMimeData, QPointF, Qt, QTimer
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QHelpEvent
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QGraphicsSimpleTextItem,
    QInputDialog,
    QMessageBox,
    QTableWidget,
    QToolTip,
)
from qiskit import qasm3
from qiskit.primitives import BitArray, DataBin, PrimitiveResult, SamplerPubResult
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeBrisbane, FakeManilaV2
from qiskit_ibm_runtime.quantum_program import CircuitItem, QuantumProgram

from quantum_simulator import (
    Circuit,
    ControlledGate,
    MatrixGate,
    PlacedGate,
    QuantumState,
    RunSettings,
    run,
)
from quantum_simulator.application.circuit_run import run_circuit_file
from quantum_simulator.circuits.gate_library import (
    CircuitGate,
    ClashChoice,
    GateOperation,
)
from quantum_simulator.gui import result_tools
from quantum_simulator.gui.backend_comparison_dialog import BackendComparisonDialog
from quantum_simulator.gui.debug_dialog import DebugDialog
from quantum_simulator.gui.gate_button import GATE_MIME_TYPE
from quantum_simulator.gui.gate_dialogs import (
    CircuitGateDialog,
    ControlledGateDialog,
    MatrixGateDialog,
)
from quantum_simulator.gui.gate_manager import GateManagerDialog
from quantum_simulator.gui.ibm_dialog import IbmDialog
from quantum_simulator.gui.result_labels import MIXED_STATE_TOOLTIP, PURE_STATE_TOOLTIP
from quantum_simulator.gui.result_tools import CompareStatesDialog, MatrixViewer
from quantum_simulator.gui.shot_plots import ShotPlotsDialog
from quantum_simulator.gui.window import SimulatorWindow
from quantum_simulator.integrations.adapters.qiskit import to_qiskit
from quantum_simulator.integrations.hardware import ibm
from quantum_simulator.integrations.qasm_file import export_qasm
from quantum_simulator.serialization.circuit_file import (
    load_circuit,
    save_circuit,
    shared_circuits,
)
from quantum_simulator.serialization.gate_file import load_gates, save_gates

TEST_CIRCUITS = Path(__file__).parents[1] / "resources" / "circuits"


def _raise_first(errors):
    if errors:
        raise errors[0]


class WindowTestCase(unittest.TestCase):
    """Open an offscreen simulator window for each test."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        # PySide prints an exception from a slot, such as a failed check in a patched exec, and carries on.
        # Collecting them lets that check fail the test once it ends.
        slot_errors = []
        self.addCleanup(_raise_first, slot_errors)
        collect_errors = patch.object(sys, "excepthook", lambda kind, error, traceback: slot_errors.append(error))
        collect_errors.start()
        self.addCleanup(collect_errors.stop)

        # Answer "Don't save" to any question, so a prompt never blocks an offscreen test.
        # Tests about prompts patch the answer themselves.
        answer_discard = patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Discard)
        answer_discard.start()
        self.addCleanup(answer_discard.stop)

        # Saved circuits and custom gates go to a temporary folder, never to the repository's data folder.
        data_directory = tempfile.TemporaryDirectory()
        self.addCleanup(data_directory.cleanup)
        self.data_directory = Path(data_directory.name)
        self.window = SimulatorWindow(self.data_directory)
        self.window.show()
        self.addCleanup(self.dispose_window)

    def dispose_window(self):
        if self.window is not None:
            self.window.close()
            self.window.deleteLater()
            self.app.sendPostedEvents(self.window, QEvent.Type.DeferredDelete)
            self.window = None

    def wait_for_editor(self):
        switched = QSignalSpy(self.window.pages.currentChanged)
        self.assertTrue(switched.wait(5000))
        self.assertFalse(self.window.loading_screen.isVisible())

    def drop_gate(self, gate_id, step, wire):
        # Send the events a palette drag delivers, so the canvas's own drop handlers run.
        view = self.window.circuit_view
        mime = QMimeData()
        mime.setData(GATE_MIME_TYPE, gate_id.encode("utf-8"))
        position = QPointF(view.mapFromScene(view.cell_center(step, wire)))
        drag = (Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(view.viewport(), QDragEnterEvent(position, *drag))
        drop = QDropEvent(position, *drag)
        QApplication.sendEvent(view.viewport(), drop)
        self.assertTrue(drop.isAccepted())

    def right_click_cell(self, step, wire):
        view = self.window.circuit_view
        position = view.mapFromScene(view.cell_center(step, wire))
        QTest.mouseClick(view.viewport(), Qt.MouseButton.RightButton, Qt.KeyboardModifier.NoModifier, position)

    def wire_results(self):
        """The 0/1 probabilities shown at the end of each wire, or None for a wire without one."""
        view = self.window.circuit_view
        labels = {}
        for item in view.scene().items():
            if hasattr(item, "text") and item.sceneBoundingRect().center().x() > view.mapToScene(view.viewport().rect().topRight()).x() - 150:
                labels[item.sceneBoundingRect().center().y()] = item.text()
        return [labels.get(view.cell_center(0, wire).y()) for wire in range(self.window.qubit_count.value())]

    def click_wire_label(self, wire):
        view = self.window.circuit_view
        position = view.mapFromScene(view.label_center(wire))
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, position)

    def hover_tooltips(self, text):
        """Hover over each circuit label showing text and return the tooltips that appear."""
        view = self.window.circuit_view
        viewport = view.viewport()
        tooltips = []
        for item in view.scene().items():
            if isinstance(item, QGraphicsSimpleTextItem) and item.text() == text:
                position = view.mapFromScene(item.sceneBoundingRect().center())
                QApplication.sendEvent(viewport, QHelpEvent(QEvent.Type.ToolTip, position, viewport.mapToGlobal(position)))
                tooltips.append(QToolTip.text())
                QToolTip.hideText()
        return tooltips

    def wire_shots(self):
        """Return the single-shot labels actually drawn beside each wire."""
        view = self.window.circuit_view
        centers = [view.cell_center(0, wire).y() for wire in range(self.window.qubit_count.value())]
        shots = {}
        for item in view.scene().items():
            if isinstance(item, QGraphicsSimpleTextItem) and item.text().startswith("Measured "):
                y = item.sceneBoundingRect().center().y()
                wire = min(range(len(centers)), key=lambda index: abs(centers[index] - y))
                shots[wire] = item.text()
        return shots

    def wait_for_comparison(self, dialog):
        """Process events until the dialog's import or fidelity calculation on its worker thread finishes."""
        deadline = perf_counter() + 5
        while dialog.busy:
            self.assertLess(perf_counter(), deadline, "The comparison did not finish.")
            QTest.qWait(10)

    def import_circuit(self, dialog, side, path):
        """Choose Import circuit... on one side of a comparison and pick path, or cancel with an empty path."""
        with patch.object(QFileDialog, "getOpenFileName", return_value=(path, "")):
            side.picker.setCurrentIndex(side.picker.findText("Import circuit..."))
        self.wait_for_comparison(dialog)

    def compare_states(self, check):
        """Open Compare states..., let check inspect the dialog once its first comparison finishes, then close it."""
        def inspect_and_close(dialog):
            try:
                self.wait_for_comparison(dialog)
                check(dialog)
            finally:
                dialog.reject()

        # Replacing exec with a plain function makes it receive the real dialog the window opens.
        with patch.object(CompareStatesDialog, "exec", inspect_and_close):
            self.window.compare_button.click()

    def create_gate(self, dialog_class, action, name, save_to=None):
        """Name a gate in a creation dialog, then press Create, or Create and save... choosing save_to."""
        def fill_and_choose(dialog):
            dialog.name_edit.setText(name)
            if save_to is None:
                return QDialog.DialogCode.Accepted.value
            with patch.object(QFileDialog, "getSaveFileName", return_value=(str(save_to), "")):
                dialog.save_button.click()
            return dialog.result()

        # Replacing exec with a plain function makes it receive the real dialog the window opens.
        with patch.object(dialog_class, "exec", fill_and_choose):
            action.trigger()


class TestGatePlacement(WindowTestCase):
    """Check how wire selections become complete gates in the editor."""

    def test_drag_bell_pair_after_removing_a_gate(self):
        """Dragging H and CNOT after right-clicking away a stray X gives the Python Bell state."""
        window = self.window
        self.drop_gate("X", 0, 1)
        self.right_click_cell(0, 1)
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        window.run_button.click()
        self.wait_for_editor()

        table = window.results_table
        rows = [(table.item(row, 0).text(), table.item(row, 1).text()) for row in range(table.rowCount())]
        self.assertEqual(rows, [("00", "0.7071"), ("11", "0.7071")])

        bell = Circuit(2, "00", (PlacedGate(0, "H", (0,)), PlacedGate(1, "CNOT", (0, 1))))
        assert_array_equal(window.session.result.amplitudes, run(bell).amplitudes)

    def test_drag_cy_onto_reversed_nonadjacent_wires(self):
        """Dragging CY from q3 to q0 turns 0001 into +i on 1001. From q0 to q3, 0001 is unchanged."""
        window = self.window
        window.qubit_count.setValue(4)
        cases = (
            ((3, 0), "1001", "0.0000+1.0000i"),
            ((0, 3), "0001", "1.0000"),
        )
        for wires, basis, amplitude in cases:
            with self.subTest(wires=wires):
                window.clear_button.click()
                window.initial_state.setValue(0b0001)
                for wire in wires:
                    self.drop_gate("CY", 0, wire)
                window.run_button.click()
                self.wait_for_editor()

                table = window.results_table
                self.assertEqual(table.rowCount(), 1)
                self.assertEqual(table.item(0, 0).text(), basis)
                self.assertEqual(table.item(0, 1).text(), amplitude)

    def test_retry_cnot_target(self):
        """A CNOT keeps its control after a duplicate or blocked target."""
        window = self.window
        grid = window.circuit_view
        window.qubit_count.setValue(4)
        window.initial_state.setValue(0b1000)
        grid.gate_dropped.emit("X", 0, 2)
        grid.gate_dropped.emit("CNOT", 0, 0)

        grid.cell_clicked.emit(0, 0)
        self.assertIn("different wire", window.circuit_hint.text())
        grid.cell_clicked.emit(0, 3)
        self.assertIn("already crosses", window.circuit_hint.text())
        grid.cell_clicked.emit(0, 1)

        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.results_table.item(0, 0).text(), "1110")

    def test_restart_toffoli_in_another_step(self):
        """Choosing a new column restarts Toffoli at its first control."""
        window = self.window
        grid = window.circuit_view
        window.qubit_count.setValue(3)
        window.initial_state.setValue(0b011)
        grid.gate_dropped.emit("TOFFOLI", 0, 0)
        grid.cell_clicked.emit(0, 2)

        grid.cell_clicked.emit(1, 1)
        grid.cell_clicked.emit(1, 2)
        grid.cell_clicked.emit(1, 0)

        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.results_table.item(0, 0).text(), "111")


class TestRotations(WindowTestCase):
    """Place rotations with their own angles, change one, and keep the angles through saving and export."""

    def test_rotation_angles_are_edited_saved_and_exported(self):
        """Two Rx angles, one changed by double-click, with Ry, Rz and a controlled Ry(2pi), reopen from a file and run like the exported QASM and the Qiskit conversion. A cancelled angle places nothing."""
        window = self.window
        view = window.circuit_view
        answers = [("pi/2", True), ("2*pi", True), ("", False)]
        with patch.object(QInputDialog, "getText", side_effect=answers):
            self.drop_gate("RX", 0, 0)
            view.cell_clicked.emit(0, 1)
            view.cell_clicked.emit(1, 0)
        self.assertEqual(window.session.gates, [PlacedGate(0, "RX", (0,), pi / 2), PlacedGate(0, "RX", (1,), 2 * pi)])

        # The press before the double-click finds the cell taken, so only the angle editor asks.
        with (
            patch.object(QInputDialog, "getText", side_effect=[("2i", True), ("-0.00001", True)]) as ask,
            patch.object(QMessageBox, "warning") as warning,
        ):
            position = view.mapFromScene(view.cell_center(0, 1))
            QTest.mouseDClick(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, position)
        self.assertEqual(ask.call_args_list[0].args[4], "2*pi")
        warning.assert_called_once()
        self.assertEqual(window.session.gates[1], PlacedGate(0, "RX", (1,), -1e-5))

        with patch.object(QInputDialog, "getText", side_effect=[("pi/3", True), ("-1.25", True)]):
            self.drop_gate("RY", 1, 0)
            self.drop_gate("RZ", 1, 1)
        self.drop_gate("CNOT", 2, 1)
        self.drop_gate("CNOT", 2, 0)

        def control_ry(dialog):
            dialog.base_choice.setCurrentText("RY")
            dialog.angle_edit.setText("2*pi")
            return QDialog.DialogCode.Accepted.value

        with patch.object(ControlledGateDialog, "exec", control_ry):
            window.new_controlled_gate_action.trigger()
        self.drop_gate("CRY", 3, 0)
        self.drop_gate("CRY", 3, 1)
        texts = {item.text() for item in view.scene().items() if isinstance(item, QGraphicsSimpleTextItem)}
        self.assertLessEqual({"pi/2", "-1e-5", "Ry", "2pi"}, texts)

        placed = list(window.session.gates)
        path = self.data_directory / "circuits" / "turns.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            window.save_action.trigger()
        window.new_circuit_action.trigger()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            window.open_action.trigger()
        self.assertEqual(window.session.gates, placed)

        window.run_button.click()
        self.wait_for_editor()
        with patch.object(QFileDialog, "exec", return_value=QDialog.DialogCode.Accepted):
            window.export_qasm_action.trigger()
        exported = qasm3.load(self.data_directory / "integration" / "turns.qasm")
        converted = to_qiskit(window.session.circuit(window.initial_state.text()))
        # Reverse the basis axes to compare with the simulator's q0-left labels. The global phase must match too.
        expected = window.session.result.amplitudes.reshape(2, 2).T.ravel()
        for source, qiskit_circuit in (("QASM", exported), ("Qiskit", converted)):
            with self.subTest(source=source):
                assert_allclose(Statevector.from_instruction(qiskit_circuit).data, expected, atol=1e-10)


class TestCircuitFiles(WindowTestCase):
    """Save and open circuits through the File menu."""

    def test_export_qasm_keeps_unsaved_editor_state(self):
        """Export from Integration into the default folder without saving the project."""
        window = self.window
        window.qubit_count.setValue(4)
        window.initial_state.setValue(0b1000)
        self.drop_gate("CNOT", 2, 0)
        self.drop_gate("CNOT", 2, 2)
        path = self.data_directory / "integration" / "Untitled.qasm"
        menus = window.menuBar().actions()
        debug_index = next(index for index, menu in enumerate(menus) if menu.text() == "&Debug")
        integration = menus[debug_index + 1]
        self.assertEqual(integration.text(), "&Integration")
        self.assertIn(window.export_qasm_action, integration.menu().actions())

        self.assertFalse(path.parent.exists())
        with patch.object(QFileDialog, "exec", return_value=QDialog.DialogCode.Accepted):
            window.export_qasm_action.trigger()

        imported = qasm3.load(path)
        self.assertEqual(Statevector.from_instruction(imported).probabilities_dict(), {"0101": 1.0})
        self.assertTrue(window.session.modified)
        self.assertEqual(window.circuit_title.text(), "Circuit: Untitled")

    def test_save_new_open_and_run(self):
        """A saved circuit reopens after New circuit and runs the same, with its name in the heading. An invalid file leaves it open."""
        window = self.window
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        window.saved_circuits = Path(directory.name)

        window.qubit_count.setValue(3)
        window.initial_state.setValue(0b101)
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 2, 2)
        self.drop_gate("CNOT", 2, 0)
        expected = run(window.session.circuit("101")).amplitudes
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(window.saved_circuits / "demo.json"), "")):
            window.save_action.trigger()

        self.assertEqual(window.circuit_title.text(), "Circuit: demo")

        window.new_circuit_action.trigger()
        self.assertEqual(window.circuit_title.text(), "Circuit: Untitled")
        self.assertEqual(window.session.gates, [])
        window.qubit_count.setValue(2)
        saved_file = str(window.saved_circuits / "demo.json")
        with patch.object(QFileDialog, "getOpenFileName", return_value=(saved_file, "")):
            window.open_action.trigger()
        self.assertEqual(window.circuit_title.text(), "Circuit: demo")
        self.assertEqual(window.initial_state.text(), "101")
        window.run_button.click()
        self.wait_for_editor()
        assert_array_equal(window.session.result.amplitudes, expected)

        opened_gates = list(window.session.gates)
        invalid_file = str(TEST_CIRCUITS / "overlapping_gates.json")
        with (
            patch.object(QFileDialog, "getOpenFileName", return_value=(invalid_file, "")),
            patch.object(QMessageBox, "warning") as warning,
        ):
            window.open_action.trigger()
        warning.assert_called_once()
        self.assertIn("cross the same wires", warning.call_args.args[2])
        self.assertEqual(window.session.gates, opened_gates)

    def test_opened_circuit_shows_trailing_empty_columns(self):
        """An opened circuit shows all 30 of its empty columns, so a gate can be dropped in the last one."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "wide.json"
        save_circuit(path, Circuit(1, "0", column_count=30))

        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.window.open_action.trigger()
        self.window.run_button.click()
        self.wait_for_editor()
        view = self.window.circuit_view
        labels = {item.text(): item for item in view.scene().items() if isinstance(item, QGraphicsSimpleTextItem)}
        pinned = [labels[name] for name in ("q0", "|0>", "0/1 probabilities", "0")]
        positions = [view.mapFromScene(item.sceneBoundingRect().center()) for item in pinned]
        scrollbar = view.horizontalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
        self.assertGreater(scrollbar.value(), 0)
        self.assertEqual(positions, [view.mapFromScene(item.sceneBoundingRect().center()) for item in pinned])
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=positions[0])
        self.assertEqual(view.selected_wires, (0,))
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=positions[-1])
        self.assertEqual(self.window.session.gates, [])
        self.drop_gate("X", 29, 0)
        self.assertEqual(self.window.session.gates, [PlacedGate(29, "X", (0,))])


class TestIntegrationMenu(WindowTestCase):
    """Import OpenQASM 3, export Python scripts and compare backends from the Integration menu."""

    def test_import_qasm_replaces_the_circuit_only_once_read(self):
        """A program with measurement is refused with its line before any prompt, and the circuit stays. A readable program replaces it, named after its file and unsaved, and runs to the exported state."""
        window = self.window
        self.drop_gate("H", 0, 0)
        folder = self.data_directory / "integration"
        folder.mkdir()
        measured = folder / "measured.qasm"
        measured.write_text('OPENQASM 3.0;\ninclude "stdgates.inc";\nqubit q;\nbit c;\nc = measure q;\n')
        with (
            patch.object(QFileDialog, "getOpenFileName", return_value=(str(measured), "")),
            patch.object(QMessageBox, "warning") as warning,
            patch.object(QMessageBox, "question") as question,
        ):
            window.import_qasm_action.trigger()
        self.assertIn("Line 5: Measurement cannot be shown in the editor.", warning.call_args.args[2])
        question.assert_not_called()
        self.assertEqual([gate.name for gate in window.session.gates], ["H"])

        swap_with_phases = MatrixGate("W", [
            [1, 0, 0, 0],
            [0, 0, 1j, 0],
            [0, 1, 0, 0],
            [0, 0, 0, -1],
        ])
        circuit = Circuit(3, "100", (
            PlacedGate(0, "H", (1,)),
            PlacedGate(1, "CW", (2, 0, 1)),
        ), definitions=(swap_with_phases, ControlledGate("CW", "W", 3)))
        path = folder / "phases.qasm"
        export_qasm(path, circuit)
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            window.import_qasm_action.trigger()
        self.assertEqual(window.circuit_title.text(), "Circuit: phases")
        self.assertTrue(window.session.modified)
        self.assertEqual((window.qubit_count.value(), window.initial_state.value()), (3, 0))
        window.run_button.click()
        self.wait_for_editor()
        assert_allclose(window.session.result.amplitudes, run(circuit).amplitudes, atol=1e-10)

    def test_export_python_saves_a_script_for_each_simulator(self):
        """The Integration menu holds both imports and exports and Compare backends. Each simulator's export saves a named script in the exports folder, and the Qiskit script builds qc and runs it."""
        window = self.window
        integration = next(menu for menu in window.menuBar().actions() if menu.text() == "&Integration").menu()
        entries = [action.text() for action in integration.actions() if not action.isSeparator()]
        self.assertEqual(entries, ["&Import OpenQASM 3...", "Export &OpenQASM 3...", "Export &Python", "&Compare backends..."])
        self.drop_gate("X", 0, 0)
        with patch.object(QFileDialog, "exec", return_value=QDialog.DialogCode.Accepted):
            for action in window.export_python_actions.values():
                action.trigger()

        folder = self.data_directory / "integration"
        expected = ["qiskit", "tket", "cirq", "qsharp", "pennylane", "braket"]
        self.assertEqual(sorted(path.name for path in folder.iterdir()), sorted(f"Untitled_{name}.py" for name in expected))
        self.assertEqual((folder / "Untitled_qiskit.py").read_text(), '"""Untitled circuit in Qiskit.\n\nQiskit writes basis states with q0 on the right.\n"""\n\nfrom qiskit import QuantumCircuit\nfrom qiskit.quantum_info import Statevector\n\nqc = QuantumCircuit(2)\n\nqc.x(0)\n\nstate = Statevector.from_label("00").evolve(qc)\nprint(state)\n')

    def test_compare_backends_shows_every_simulators_state(self):
        """The simulator choice lists all eight simulators. Compare backends shows each one's Bell amplitudes beside QuikQuak's reference, and with noise in a state vector skips the others with the reason."""
        window = self.window
        choices = [window.simulator_choice.itemText(index) for index in range(window.simulator_choice.count())]
        self.assertEqual(
            choices, ["QuikQuak", "Qiskit", "Qiskit Aer", "TKET (WIP)", "Cirq", "Q# (WIP)", "PennyLane", "Amazon Braket"]
        )
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        shown = []

        def compare(dialog):
            try:
                deadline = perf_counter() + 120
                while dialog.busy:
                    self.assertLess(perf_counter(), deadline, "The comparison did not finish.")
                    # The worker thread imports and runs the SDKs. QTest.qWait slows it down, sleep does not.
                    sleep(0.02)
                    self.app.processEvents()
                table = dialog.table
                headers = [table.horizontalHeaderItem(column).text() for column in range(table.columnCount())]
                rows = [[table.item(row, column).text() for column in range(table.columnCount())] for row in range(table.rowCount())]
                shown.append((headers, rows, dialog.status.text()))
            finally:
                dialog.reject()

        with patch.object(BackendComparisonDialog, "exec", compare):
            window.compare_backends_action.trigger()
            window.noise_probability.setValue(0.1)
            window.compare_backends_action.trigger()

        (headers, ideal_rows, ideal_status), (_, noisy_rows, noisy_status) = shown
        self.assertEqual(headers, ["0/1 basis state", *choices])
        self.assertEqual(ideal_rows, [
            ["Result", "Reference", *["Matches"] * 7],
            ["00", *["0.7071"] * 8],
            ["11", *["0.7071"] * 8],
        ])
        self.assertEqual(ideal_status, "7 of 7 simulators match QuikQuak.")
        self.assertEqual(noisy_rows[0], ["Result", "Reference", *["Skipped"] * 7])
        self.assertEqual(noisy_status, (
            "No simulator could be compared.\n"
            "Skipped Qiskit, TKET (WIP), Cirq, Q# (WIP), PennyLane, Amazon Braket: No noise simulation. Set Noise p to 0 to compare.\n"
            "Skipped Qiskit Aer: A noisy state vector is one random run. Choose Density matrix to compare the exact average."
        ))


class TestUserGates(WindowTestCase):
    """Define gates through the Gates menu and use them in the circuit."""

    def test_define_open_edit_and_save_gate(self):
        """A saved gate from a circuit opens for editing and saves back to its own file, and an older circuit can use mine."""
        window = self.window
        window.qubit_count.setValue(1)
        self.drop_gate("H", 0, 0)
        # Outside the default gates folder, so saving must remember where the gate came from.
        gate_file = self.data_directory / "shared" / "Inner.json"
        self.create_gate(CircuitGateDialog, window.define_circuit_gate_action, "Inner", save_to=gate_file)
        self.assertTrue(gate_file.exists())

        window.new_circuit_action.trigger()
        window.qubit_count.setValue(2)
        self.drop_gate("Inner", 0, 0)
        self.drop_gate("Inner", 0, 1)
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(window.saved_circuits / "test.json"), "")):
            window.save_button.click()

        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(gate_file), "")):
            window.open_gate_action.trigger()
        self.assertEqual(window.circuit_title.text(), "Gate: Inner")
        self.assertFalse(window.qubit_count.isEnabled())
        # Placing Inner inside itself would make a cycle.
        self.assertFalse(window.gate_buttons["Inner"].isEnabled())

        self.right_click_cell(0, 0)
        self.drop_gate("X", 0, 0)
        # A failed write keeps the edits pending, so the user can save again.
        with (
            patch.object(Path, "replace", side_effect=OSError("disk full")),
            patch.object(QMessageBox, "warning") as warning,
        ):
            window.save_button.click()
        warning.assert_called_once()
        self.assertTrue(window.session.modified)
        self.assertEqual(window.session.library.circuit_gate("Inner").operations, (GateOperation("H", (0,)),))

        window.save_button.click()
        self.assertEqual(window.circuit_title.text(), "Gate: Inner")
        self.assertFalse(window.session.modified)
        self.assertEqual(load_gates(gate_file)[0].operations, (GateOperation("X", (0,)),))

        copy = self.data_directory / "copy.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(copy), "")):
            window.save_as_action.trigger()
        self.drop_gate("Z", 1, 0)
        window.save_button.click()
        self.assertEqual(len(load_gates(copy)[0].operations), 2)
        self.assertEqual(len(load_gates(gate_file)[0].operations), 1)

        # test.json still holds the old Inner. Using mine runs the edited gate on both wires.
        test_file = str(window.saved_circuits / "test.json")
        with (
            patch.object(QFileDialog, "getOpenFileName", return_value=(test_file, "")),
            patch.object(SimulatorWindow, "_resolve_name_clash", return_value=ClashChoice.USE_LOCAL),
        ):
            window.open_action.trigger()
        self.assertEqual(window.circuit_title.text(), "Circuit: test")
        self.assertTrue(window.session.modified)
        assert_array_equal(run(window.session.circuit("00")).amplitudes, [0, 0, 0, 1])

    def test_define_matrix_gate_place_and_run(self):
        """A typed matrix becomes a palette gate that runs like its matrix. A nonunitary one cannot be added."""
        window = self.window

        def fill_cells(dialog, rows):
            for cells, texts in zip(dialog.cells, rows):
                for cell, text in zip(cells, texts):
                    cell.setText(text)

        def fill_and_accept(dialog):
            ok_button = dialog.buttons.button(QDialogButtonBox.StandardButton.Ok)
            dialog.name_edit.setText("Rot")
            fill_cells(dialog, [["1", "0"], ["0", "1.001"]])
            self.assertFalse(ok_button.isEnabled())
            self.assertIn("not unitary", dialog.checks.details["Unitary"].text())

            # An expression shows its value under the cell.
            fill_cells(dialog, [["1", "0"], ["0", "exp(i*pi)"]])
            self.assertEqual(dialog.cell_values[1][1].text(), "= -1")
            self.assertTrue(dialog.cells[1][1].font().bold())
            dialog.cells[1][1].setText("1-1")
            self.assertFalse(dialog.cells[1][1].font().bold())

            fill_cells(dialog, [["0.6", "-0.8"], ["0.8", "0.6"]])
            self.assertTrue(ok_button.isEnabled())
            return QDialog.DialogCode.Accepted.value

        # Replacing exec with a plain function makes it receive the real dialog the window opens.
        with patch.object(MatrixGateDialog, "exec", fill_and_accept):
            window.new_matrix_gate_action.trigger()
        self.assertTrue(window.gate_buttons["Rot"].isChecked())

        self.drop_gate("Rot", 0, 0)
        window.run_button.click()
        self.wait_for_editor()
        assert_allclose(window.session.result.amplitudes, [0.6, 0, 0.8, 0], atol=1e-12)

    def test_create_or_create_and_save(self):
        """Create adds an unsaved gate. Create and save... stays open after a cancel or failed write, then saves the gate with its base."""
        window = self.window
        self.create_gate(MatrixGateDialog, window.new_matrix_gate_action, "Rot")
        self.assertEqual(window.session.unsaved_gates, {"Rot"})
        self.assertEqual(list(self.data_directory.rglob("*.json")), [])

        saved = self.data_directory / "gates" / "CRot.json"

        def try_saving(dialog):
            dialog.base_choice.setCurrentText("Rot")
            # A cancelled file picker and a failed write both keep the dialog and its input.
            with patch.object(QFileDialog, "getSaveFileName", return_value=("", "")):
                dialog.save_button.click()
            with (
                patch.object(QFileDialog, "getSaveFileName", return_value=(str(saved), "")),
                patch.object(Path, "replace", side_effect=OSError("disk full")),
                patch.object(QMessageBox, "warning"),
            ):
                dialog.save_button.click()
            self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected.value)
            self.assertEqual(dialog.name_edit.text(), "CRot")

            with patch.object(QFileDialog, "getSaveFileName", return_value=(str(saved), "")):
                dialog.save_button.click()
            return dialog.result()

        with patch.object(ControlledGateDialog, "exec", try_saving):
            window.new_controlled_gate_action.trigger()
        self.assertEqual([definition.gate_id for definition in load_gates(saved)], ["Rot", "CRot"])
        self.assertEqual(window.session.unsaved_gates, set())

        # Opening the controlled gate's file elsewhere brings its base along. Neither can be edited.
        fresh = SimulatorWindow(self.data_directory / "other session")
        self.addCleanup(fresh.deleteLater)
        with (
            patch.object(QFileDialog, "getOpenFileName", return_value=(str(saved), "")),
            patch.object(QMessageBox, "information") as information,
        ):
            fresh.open_gate_action.trigger()
        information.assert_called_once()
        self.assertEqual([definition.gate_id for definition in fresh.session.library.user_definitions], ["Rot", "CRot"])
        self.assertEqual(fresh.circuit_title.text(), "Circuit: Untitled")


class TestGateFiles(WindowTestCase):
    """Open and save gate files through the File menu, resolve name clashes, and warn about unsaved gates."""

    def test_name_conflicts_and_bad_gate_files(self):
        """A clashing gate in an opened circuit is renamed or replaced by mine. A cancel or a bad gate file changes nothing."""
        window = self.window
        window._add_definition(MatrixGate("Rot", [[0.6, -0.8], [0.8, 0.6]]))
        broken = self.data_directory / "broken.json"
        broken.write_text(
            '{"kind": "gate_file", "definitions": '
            '[{"id": "CFoo", "kind": "controlled", "base": "Foo", "wire_count": 2}]}',
            encoding="utf-8",
        )
        with (
            patch.object(QFileDialog, "getOpenFileName", return_value=(str(broken), "")),
            patch.object(QMessageBox, "warning") as warning,
        ):
            window.open_gate_action.trigger()
        warning.assert_called_once()

        # This circuit's Rot is a different gate, so opening it asks what to do.
        self.drop_gate("H", 0, 0)
        other = self.data_directory / "other.json"
        other_rot = MatrixGate("Rot", [[0, 1], [1, 0]])
        save_circuit(other, Circuit(1, "0", (PlacedGate(0, "Rot", (0,)),), definitions=(other_rot,)))
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(other), "")):
            with patch.object(SimulatorWindow, "_resolve_name_clash", return_value=None):
                window.open_action.trigger()
            self.assertEqual(window.session.gates, [PlacedGate(0, "H", (0,))])
            self.assertEqual([definition.gate_id for definition in window.session.library.user_definitions], ["Rot"])

            with patch.object(SimulatorWindow, "_resolve_name_clash", return_value="Flip"):
                window.open_action.trigger()
            self.assertEqual(window.session.gates, [PlacedGate(0, "Flip", (0,))])
            self.assertEqual(
                [definition.gate_id for definition in window.session.library.user_definitions], ["Rot", "Flip"]
            )
            self.assertIn("Flip", window.gate_buttons)

            # Flip came in from a circuit. Manage gates can save it on its own.
            flip_file = self.data_directory / "gates" / "Flip.json"

            def save_flip(dialog):
                dialog.select_gate("Flip")
                with patch.object(QFileDialog, "getSaveFileName", return_value=(str(flip_file), "")):
                    dialog.save_button.click()

            with patch.object(GateManagerDialog, "exec", save_flip):
                window.manage_gates_action.trigger()
            self.assertEqual([definition.gate_id for definition in load_gates(flip_file)], ["Flip"])
            self.assertNotIn("Flip", window.session.unsaved_gates)

            # Use mine: the circuit's Rot becomes the local one, so the circuit differs from its file.
            with patch.object(SimulatorWindow, "_resolve_name_clash", return_value=ClashChoice.USE_LOCAL):
                window.open_action.trigger()
        self.assertEqual(window.session.gates, [PlacedGate(0, "Rot", (0,))])
        self.assertEqual(window.session.library.matrix("Rot")[1, 0], 0.8)
        self.assertTrue(window.session.modified)

    def test_opening_a_gate_follows_the_gate_chosen(self):
        """Use mine with a local matrix gate keeps the open circuit and edits nothing. Cancel leaves the palette alone."""
        window = self.window
        window._add_definition(MatrixGate("Inner", [[0, 1], [1, 0]]))
        self.drop_gate("H", 0, 0)
        gate_file = self.data_directory / "Inner.json"
        save_gates(gate_file, [CircuitGate("Inner", 1, (GateOperation("H", (0,)),))])
        palette = list(window.gate_buttons)

        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(gate_file), "")):
            with patch.object(SimulatorWindow, "_resolve_name_clash", return_value=None):
                window.open_gate_action.trigger()
            self.assertEqual(list(window.gate_buttons), palette)

            with (
                patch.object(SimulatorWindow, "_resolve_name_clash", return_value=ClashChoice.USE_LOCAL),
                patch.object(QMessageBox, "information") as information,
                patch.object(QMessageBox, "question") as question,
            ):
                window.open_gate_action.trigger()
        information.assert_called_once()
        # Nothing replaces the circuit, so it is not even asked about.
        question.assert_not_called()
        self.assertEqual(window.circuit_title.text(), "Circuit: Untitled")
        self.assertEqual(window.session.gates, [PlacedGate(0, "H", (0,))])

    def test_saving_a_gate_keeps_the_other_gates_in_its_file(self):
        """Editing one of two independent gates in a file and saving it rewrites only that gate."""
        window = self.window
        first = CircuitGate("First", 1, (GateOperation("H", (0,)),))
        second = CircuitGate("Second", 1, (GateOperation("X", (0,)),))
        gate_file = self.data_directory / "pair.json"
        save_gates(gate_file, [first, second])

        with (
            patch.object(QFileDialog, "getOpenFileName", return_value=(str(gate_file), "")),
            patch.object(QInputDialog, "getItem", return_value=("First", True)),
        ):
            window.open_gate_action.trigger()
        self.assertEqual(window.circuit_title.text(), "Gate: First")
        window.session.delete_gate("Second")
        window._remove_gate_button("Second")
        self.drop_gate("Z", 1, 0)
        window.save_button.click()

        saved = {definition.gate_id: definition for definition in load_gates(gate_file)}
        self.assertEqual(saved["Second"], second)
        self.assertEqual(saved["First"].operations, (GateOperation("H", (0,)), GateOperation("Z", (0,))))

    def test_overwriting_last_saved_copy_restores_close_warning(self):
        """A gate survives overwriting one copy, but losing its last file triggers the close warning."""
        window = self.window
        window._add_definition(MatrixGate("Flip", [[0, 1], [1, 0]]))
        window._add_definition(MatrixGate("Phase", [[1, 0], [0, -1]]))
        self.drop_gate("Flip", 0, 0)
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(window.saved_circuits / "demo.json"), "")):
            window.save_button.click()
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(self.data_directory / "gate.json"), "")):
            window._save_gate_as("Flip")
            window._save_gate_as("Phase")
        self.assertFalse(window.session.unsaved_gates)
        self.right_click_cell(0, 0)
        with (
            patch.object(QInputDialog, "getText", return_value=("demo", True)),
            patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes),
        ):
            window.save_button.click()
        self.assertEqual(window.session.unsaved_gates, {"Flip"})
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Cancel) as question:
            window.close()
        question.assert_called_once()
        self.assertTrue(window.isVisible())

    def test_closing_asks_about_gates_saved_nowhere(self):
        """Closing asks before losing a custom gate that no saved file holds. Saving a circuit that uses it settles it."""
        window = self.window
        window._add_definition(MatrixGate("Rot", [[0.6, -0.8], [0.8, 0.6]]))
        window._add_definition(MatrixGate("Flip", [[0, 1], [1, 0]]))
        self.drop_gate("Rot", 0, 0)
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(window.saved_circuits / "demo.json"), "")):
            window.save_action.trigger()
        self.assertEqual(window.session.unsaved_gates, {"Flip"})

        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Cancel) as question:
            window.close()
        question.assert_called_once()
        self.assertTrue(window.isVisible())

        self.drop_gate("Flip", 1, 0)
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(window.saved_circuits / "with flip.json"), "")):
            window.save_as_action.trigger()
        with patch.object(QMessageBox, "question") as question:
            window.close()
        question.assert_not_called()
        self.assertFalse(window.isVisible())


class TestUnsavedChanges(WindowTestCase):
    """Ask before unsaved edits or placed gates are lost."""

    def test_prompt_before_replacing_unsaved_changes(self):
        """Opening, starting a new circuit or closing asks first. Cancel keeps the circuit, and Don't save goes ahead."""
        window = self.window
        self.drop_gate("H", 0, 0)
        cancel = QMessageBox.StandardButton.Cancel
        with patch.object(QMessageBox, "question", return_value=cancel) as question:
            window.examples_menu.actions()[0].trigger()
            window.new_circuit_action.trigger()
            window.close()
        self.assertEqual(question.call_count, 3)
        self.assertEqual(window.session.gates, [PlacedGate(0, "H", (0,))])
        self.assertTrue(window.isVisible())

        # The test setup answers Don't save, so the example replaces the circuit.
        window.examples_menu.actions()[0].trigger()
        self.assertEqual([gate.name for gate in window.session.gates], ["H", "CNOT"])
        self.assertFalse(window.session.modified)

    def test_lowering_qubits_asks_before_removing_gates(self):
        """Lowering the qubit count asks before removing gates. Cancel keeps them, and OK removes them."""
        window = self.window
        window.qubit_count.setValue(3)
        self.drop_gate("H", 0, 0)
        self.drop_gate("X", 0, 2)

        cancel = QMessageBox.StandardButton.Cancel
        with patch.object(QMessageBox, "question", return_value=cancel) as question:
            window.qubit_count.setValue(2)
        question.assert_called_once()
        self.assertEqual(window.qubit_count.value(), 3)
        self.assertEqual(len(window.session.gates), 2)

        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Ok):
            window.qubit_count.setValue(2)
        self.assertEqual(window.session.gates, [PlacedGate(0, "H", (0,))])


class TestGateManager(WindowTestCase):
    """Inspect gates and delete custom ones through Gates -> Manage gates."""

    def test_custom_gate_can_be_deleted_only_after_removing_it(self):
        """A placed custom gate shows its matrix but cannot be deleted until it is removed from the circuit."""
        window = self.window
        window._add_definition(MatrixGate("Rot", [[0.6, -0.8], [0.8, 0.6]]))
        self.drop_gate("Rot", 0, 0)

        def check_blocked(dialog):
            dialog.select_gate("Rot")
            self.assertEqual(dialog.matrix.item(1, 0).text(), "0.8")
            self.assertFalse(dialog.delete_button.isEnabled())
            self.assertIn("Remove Rot from the circuit", dialog.delete_reason.text())

        def delete(dialog):
            dialog.select_gate("Rot")
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
                dialog.delete_button.click()

        # Replacing exec with a plain function makes it receive the real dialog the window opens.
        with patch.object(GateManagerDialog, "exec", check_blocked):
            window.manage_gates_action.trigger()
        self.right_click_cell(0, 0)
        with patch.object(GateManagerDialog, "exec", delete):
            window.manage_gates_action.trigger()
        self.assertNotIn("Rot", window.gate_buttons)
        self.assertNotIn("Rot", window.session.library)

    def test_large_gate_shows_a_note_instead_of_its_matrix(self):
        """A six-wire gate shows a note instead of building its 64x64 matrix table."""
        session = self.window.session
        session.library.add(
            MatrixGate("U3", np.eye(8)),
            ControlledGate("C4", "U3", 4),
            ControlledGate("C5", "C4", 5),
            ControlledGate("C6", "C5", 6),
        )
        dialog = GateManagerDialog(session, self.window)
        self.addCleanup(dialog.deleteLater)

        dialog.select_gate("C6")
        self.assertTrue(dialog.matrix.isHidden())
        self.assertEqual(dialog.matrix.rowCount(), 0)
        self.assertIn("64x64", dialog.matrix_note.text())


class TestRunSettings(WindowTestCase):
    """Choose the simulation, noise and measurement basis, and keep them with the circuit."""

    def test_density_run_measured_in_plus_minus_basis_and_reopened(self):
        """A density-matrix run shows probabilities only and measures in the +/- basis. Both choices reopen with the file."""
        window = self.window
        window.simulation_mode.setCurrentIndex(window.simulation_mode.findData(True))
        window.measure_basis.setCurrentIndex(window.measure_basis.findData("hadamard"))
        window.circuit_view.gate_dropped.emit("H", 0, 0)
        window.circuit_view.gate_dropped.emit("CNOT", 1, 0)
        window.circuit_view.gate_dropped.emit("CNOT", 1, 1)
        window.run_button.click()
        self.wait_for_editor()

        table = window.results_table
        self.assertTrue(table.isColumnHidden(1))
        rows = [(table.item(row, 0).text(), table.item(row, 2).text()) for row in range(table.rowCount())]
        self.assertEqual(rows, [("00", "50.00%"), ("11", "50.00%")])
        # H on both qubits leaves this Bell pair unchanged, so its +/- outcomes agree too.
        window.measure_button.click()
        self.assertIn(table.item(0, 0).text(), ("00", "11"))
        self.assertRegex(window.result_summary.text(), r"^Measured \|(\+\+|--)> in the \+/- basis")

        path = self.data_directory / "density.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            window.save_action.trigger()
        window.new_circuit_action.trigger()
        self.assertFalse(window.simulation_mode.currentData())
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            window.open_action.trigger()
        self.assertTrue(window.simulation_mode.currentData())
        self.assertEqual(window.measure_basis.currentData(), "hadamard")

    def test_inspect_matrix_and_wire_probabilities(self):
        """Inspect the matrix and marginals, which follow a measurement of q1 and then of every wire, and clear after an edit."""
        window = self.window
        window.circuit_view.gate_dropped.emit("H", 0, 0)
        window.circuit_view.gate_dropped.emit("S", 1, 0)
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(self.wire_results(), ["50% 0 | 50% 1", "0"])

        def inspect(dialog):
            table = dialog.findChild(QTableWidget)
            self.assertEqual(table.rowCount(), 4)
            self.assertEqual((table.verticalHeaderItem(0).text(), table.horizontalHeaderItem(2).text()), ("<00|", "|10>"))
            self.assertEqual(table.item(0, 2).text(), "-0.5i")
            self.assertEqual(table.item(0, 2).toolTip(), "<00|rho|10>")
            # The product 1 * 0 leaves this entry at -0, which is shown as 0.
            self.assertEqual(table.item(0, 1).text(), "0")
            return QDialog.DialogCode.Accepted

        with patch.object(MatrixViewer, "exec", inspect):
            window.matrix_button.click()
        self.click_wire_label(1)
        window.measure_button.click()
        self.assertIn("Measured q1 = 0", window.result_summary.text())
        self.assertEqual(window.results_table.rowCount(), 2)
        self.click_wire_label(1)
        window.measure_button.click()
        measured = window.results_table.item(0, 0).text()
        self.assertEqual(self.wire_results(), list(measured))
        window.clear_button.click()
        self.assertEqual(self.wire_results(), [None, None])
        window.qubit_count.setValue(6)
        window.run_button.click()
        self.wait_for_editor()
        window.matrix_button.click()
        self.assertIn("up to 5", window.result_summary.text())

    def test_run_shows_each_wire_starting_state(self):
        """Run settings retain the displayed output, while wire and gate edits clear it."""
        window = self.window
        window.initial_state.setValue(0b10)
        window.circuit_view.gate_dropped.emit("X", 0, 1)
        window.run_button.click()
        self.wait_for_editor()

        def starting_states():
            view = window.circuit_view
            texts = {}
            for item in view.scene().items():
                if isinstance(item, QGraphicsSimpleTextItem) and item.text() in ("|0>", "|1>"):
                    texts[round(item.sceneBoundingRect().center().y())] = item.text()
            return [texts.get(round(view.label_center(wire).y())) for wire in range(2)]

        self.assertEqual(starting_states(), ["|1>", "|0>"])
        window.initial_state.setValue(0)
        window.simulation_mode.setCurrentIndex(1)
        window.noise_probability.setValue(0.1)
        self.assertEqual(starting_states(), ["|1>", "|0>"])
        self.assertEqual(self.wire_results(), ["1", "1"])
        self.assertEqual(window.results_table.item(0, 0).text(), "11")
        self.assertTrue(window.result_summary.text().startswith("Last run"))
        self.assertFalse(window.measure_button.isEnabled())
        self.assertTrue(window.matrix_button.isEnabled())

        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(starting_states(), ["|0>", "|0>"])
        self.assertEqual(len(window.results_table.item(0, 0).text()), 2)
        self.assertFalse(window.result_summary.text().startswith("Last run"))

        for edit in (
            lambda: window.qubit_count.setValue(3),
            lambda: window.qubit_count.setValue(2),
            lambda: self.drop_gate("H", 1, 0),
            lambda: self.right_click_cell(1, 0),
        ):
            edit()
            self.assertEqual(starting_states(), [None, None])
            self.assertEqual(self.wire_results(), [None] * window.qubit_count.value())
            self.assertEqual(window.results_table.rowCount(), 0)
            self.assertFalse(window.matrix_button.isEnabled())
            window.run_button.click()
            self.wait_for_editor()

    def test_wire_returned_to_zero_reads_zero(self):
        """A second H returns q0 to 0. Rounding leaves 1 a chance of about 1e-33, and the wire still reads 0."""
        window = self.window
        for step, wire in ((0, 0), (0, 1), (1, 0)):
            window.circuit_view.gate_dropped.emit("H", step, wire)
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(self.wire_results(), ["0", "50% 0 | 50% 1"])

    def test_mode_switch_preserves_loaded_noise(self):
        """A mode-only edit preserves a small noise probability through save, reopen and run."""
        circuit = Circuit(1, "0", (PlacedGate(0, "X", (0,)),))
        path = self.data_directory / "small-noise.json"
        save_circuit(path, circuit, RunSettings(p=0.0004))
        window = self.window
        window._open_circuit(path)
        window.simulation_mode.setCurrentIndex(1)
        window.save_action.trigger()
        self.assertEqual(load_circuit(path)[1], RunSettings(p=0.0004, density=True))
        window.new_circuit_action.trigger()
        window._open_circuit(path)
        window.run_button.click()
        self.wait_for_editor()
        assert_allclose(window.session.result.probabilities, [0.0004, 0.9996])

    def test_noisy_state_vector_run_is_labelled(self):
        """With p = 1, X then Z follow the gate on every qubit, or on its wires only with idle noise off.

        The circuit keeps the last run's flip marks after a settings edit and updates them on the next run.
        A gate edit clears the marks, and the idle-noise choice reopens with the file.
        """
        window = self.window
        window.qubit_count.setValue(2)
        self.assertFalse(window.idle_noise.isEnabled())
        self.assertFalse(window.idle_noise.isChecked())
        window.noise_probability.setValue(1)
        window.idle_noise.click()
        window.circuit_view.gate_dropped.emit("X", 0, 0)

        def noise_marks():
            items = window.circuit_view.scene().items()
            return [item.text() for item in items if isinstance(item, QGraphicsSimpleTextItem) and item.text() == "XZ"]

        # X makes |10>. The certain bit flips give |01>, which a phase flip on q1 negates.
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.results_table.item(0, 0).text(), "01")
        self.assertIn("4 flips", window.result_summary.text())
        self.assertEqual(noise_marks(), ["XZ", "XZ"])

        # With idle noise off, q1 is left alone and the bit flip on q0 returns |00>.
        window.idle_noise.click()
        self.assertEqual(noise_marks(), ["XZ", "XZ"])
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.results_table.item(0, 0).text(), "00")
        self.assertIn("2 flips", window.result_summary.text())
        self.assertEqual(noise_marks(), ["XZ"])

        window.circuit_view.gate_dropped.emit("H", 1, 0)
        self.assertEqual(noise_marks(), [])

        window.idle_noise.click()
        path = self.data_directory / "noisy.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            window.save_action.trigger()
        window.new_circuit_action.trigger()
        self.assertFalse(window.idle_noise.isChecked())
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            window.open_action.trigger()
        self.assertTrue(window.idle_noise.isChecked())
        self.assertTrue(window.idle_noise.isEnabled())

    def test_seed_replays_a_noisy_run(self):
        """A random run shows its seed beside the empty input. Typing it replays the run and saves it with the circuit."""
        window = self.window
        window.noise_probability.setValue(0.5)
        window.circuit_view.gate_dropped.emit("H", 0, 0)
        window.circuit_view.gate_dropped.emit("X", 1, 1)
        run_position = window.run_button.pos()
        window.run_button.click()
        self.wait_for_editor()
        seed = str(window.session.results.current.settings.seed)
        self.assertEqual(window.seed.text(), "")
        self.assertEqual(window.last_seed_label.text(), seed)
        self.assertGreater(window.last_seed_label.x(), window.seed.geometry().right())
        self.assertGreater(window.run_button.x(), window.last_seed_label.geometry().right())
        self.assertGreater(window.measure_basis.x(), window.run_button.geometry().right())
        self.assertEqual(window.run_button.geometry().center().y(), window.seed.geometry().center().y())
        self.assertEqual(window.qubit_count.geometry().center().y(), window.run_button.geometry().center().y())
        self.assertLess(window.initial_state.geometry().right(), window.seed.x())
        self.assertLess(window.run_button.y(), window.simulation_mode.y())
        self.assertEqual(window.run_button.pos(), run_position)
        self.assertNotIn("seed", window.result_summary.text())
        flips = window.session.noise_flips
        amplitudes = window.session.result.amplitudes

        QTest.keyClicks(window.seed, seed)
        self.assertEqual(window.last_seed_label.text(), seed)
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.last_seed_label.text(), "")
        self.assertEqual(window.session.noise_flips, flips)
        assert_array_equal(window.session.result.amplitudes, amplitudes)

        path = self.data_directory / "seeded.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            window.save_action.trigger()
        window.new_circuit_action.trigger()
        self.assertEqual(window.seed.text(), "")
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            window.open_action.trigger()
        self.assertEqual(window.seed.text(), seed)


class TestResultPlots(WindowTestCase):
    """Inspect Bloch states and run shot batches through the desktop controls."""

    def test_select_qubit_and_measure_with_bloch_sphere_open(self):
        """Switch between an entangled wire and a pure wire, then see the measured state."""
        window = self.window
        window.seed.setText("7")
        window.qubit_count.setValue(3)
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        window.run_button.click()
        self.wait_for_editor()

        sphere = window.bloch_sphere
        window.result_tabs.setCurrentWidget(sphere)
        self.assertTrue(sphere.canvas.isVisible())
        self.assertEqual(sphere.coordinates.text(), "X 0.000   Y 0.000   Z 0.000")
        sphere.wire.setCurrentText("q2")
        self.assertEqual(sphere.coordinates.text(), "X 0.000   Y 0.000   Z 1.000")
        sphere.wire.setCurrentText("q0")
        self.click_wire_label(0)
        window.measure_button.click()
        bit = window.result_summary.text().removeprefix("Measured q0 = ")[0]
        self.assertEqual(sphere.coordinates.text(), f"X 0.000   Y 0.000   Z {1 - 2 * int(bit):.3f}")

        self.right_click_cell(0, 0)
        self.assertFalse(sphere.canvas.isVisible())
        self.assertFalse(sphere.wire.isEnabled())

    def test_shot_plot_compares_bell_outcomes(self):
        """The shot window plots exact and sampled Bell probabilities, repeats the same counts for a seed typed in it, and preserves the editor result."""
        window = self.window
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        window.run_button.click()
        self.wait_for_editor()
        original = window.session.result

        def run_shots(dialog):
            dialog.run_button.click()
            deadline = perf_counter() + 5
            while not dialog.run_button.isEnabled() and perf_counter() < deadline:
                QTest.qWait(10)
            self.assertTrue(dialog.run_button.isEnabled())
            axes, = dialog.canvas.figure.axes
            return axes

        def run_and_inspect(dialog):
            dialog.show()
            self.assertEqual(dialog.seed.text(), "")
            dialog.shots.setValue(40)
            dialog.seed.setText("7")
            axes = run_shots(dialog)
            self.assertEqual(dialog.summary.text(), "40 shots | Seed 7")
            exact, observed = axes.containers
            assert_allclose([bar.get_height() for bar in exact], [0.5, 0.5])
            self.assertAlmostEqual(sum(bar.get_height() for bar in observed), 1)
            labels = [label.get_text() for label in axes.get_xticklabels()]
            for label, bits, bar in zip(labels, ("00", "11"), observed):
                self.assertEqual(label, f"{bits} ({round(40 * bar.get_height())})")
            self.assertEqual([label.get_text() for label in run_shots(dialog).get_xticklabels()], labels)
            dialog.reject()

        with patch.object(ShotPlotsDialog, "exec", run_and_inspect):
            window.shot_plots_button.click()
        self.assertIs(window.session.result, original)
        self.assertTrue(window.measure_button.isEnabled())


class TestMeasureAndCompare(WindowTestCase):
    """Choose wires to measure on the circuit, and compare current, previous and imported results by fidelity."""

    def run_bell_pair_and_plus(self):
        """Prepare a Bell pair on q0 and q1, with q2 independently in |+>."""
        self.window.qubit_count.setValue(3)
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        self.drop_gate("H", 0, 2)
        self.window.run_button.click()
        self.wait_for_editor()

    def test_measure_one_bell_wire_chosen_on_the_circuit(self):
        """Clicked wires are named top to bottom. Measuring q0 alone settles both Bell wires and leaves q2 at 50%."""
        window = self.window
        self.run_bell_pair_and_plus()
        result = window.session.result
        self.assertEqual(window.measure_button.text(), "&Measure all")
        self.click_wire_label(2)
        self.assertEqual(window.measure_button.text(), "&Measure q2")
        self.click_wire_label(0)
        self.assertEqual(window.measure_button.text(), "&Measure q0, q2")
        self.click_wire_label(2)
        self.assertEqual(window.measure_button.text(), "&Measure q0")
        # Choosing wires leaves the result alone.
        self.assertIs(window.session.result, result)
        self.assertEqual(window.results_table.rowCount(), 4)

        window.measure_button.click()
        summary = window.result_summary.text()
        self.assertRegex(summary, r"^Measured q0 = [01] in the 0/1 basis$")
        bit = summary.removeprefix("Measured q0 = ")[0]
        self.assertEqual(self.wire_results(), [bit, bit, "50% 0 | 50% 1"])
        self.assertEqual(self.wire_shots(), {0: f"Measured {bit} (0/1)"})

        self.click_wire_label(0)
        self.assertEqual(window.measure_button.text(), "&Measure all")

        window.measure_button.click()
        self.assertEqual(set(self.wire_shots()), {0, 1, 2})
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(self.wire_shots(), {})

    def test_wire_choice_lasts_until_a_new_circuit(self):
        """Wires chosen with the keyboard stay chosen through Run and repeated measurements, lose a removed wire, and reset on New."""
        window = self.window
        self.run_bell_pair_and_plus()
        for key in (Qt.Key.Key_Down, Qt.Key.Key_Space, Qt.Key.Key_Down, Qt.Key.Key_Space):
            QTest.keyClick(window.circuit_view, key)
        self.assertEqual(window.measure_button.text(), "&Measure q1, q2")

        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.measure_button.text(), "&Measure q1, q2")
        window.measure_button.click()
        first = window.result_summary.text()
        window.measure_button.click()
        self.assertEqual(window.result_summary.text(), first)

        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Ok):
            window.qubit_count.setValue(2)
        self.assertEqual(window.measure_button.text(), "&Measure q1")
        window.new_circuit_action.trigger()
        self.assertEqual(window.measure_button.text(), "&Measure all")

    def test_measure_counts_wires_whose_names_do_not_fit(self):
        """Measure names four wires when it has room and counts them when squeezed. The tooltip always names them."""
        window = self.window
        window.qubit_count.setValue(20)
        for wire in (16, 17, 18, 19):
            window.circuit_view.toggle_wire(wire)
        button = window.measure_button
        self.assertIn("Measures q16, q17, q18, q19.", button.toolTip())

        room_for_names = button.sizeHint().width()
        button.resize(room_for_names, button.height())
        self.assertEqual(button.text(), "&Measure q16, q17, q18, q19")
        button.resize(room_for_names - 1, button.height())
        self.assertEqual(button.text(), "&Measure 4 wires")

    def test_changing_sources_during_a_comparison_computes_only_the_last_choice(self):
        """Choices made while a fidelity calculation runs replace each other, so only the last one runs next."""
        window = self.window
        self.drop_gate("H", 0, 0)
        for _ in range(2):
            window.run_button.click()
            self.wait_for_editor()

        started, release = Event(), Event()
        compared = []

        def slow_fidelity(first, second):
            started.set()
            release.wait(5)
            compared.append((first, second))
            return 1.0

        def switch_sources(dialog):
            first, second = dialog.sides
            try:
                self.assertTrue(started.wait(5))
                for source in ("Current result", "Previous result", "Current result"):
                    first.picker.setCurrentIndex(first.picker.findText(source))
                release.set()
                self.wait_for_comparison(dialog)
                current = dialog.snapshot(second).state
                # The opening comparison was already running. Of the three choices, only the last ran.
                self.assertEqual(len(compared), 2)
                self.assertIs(compared[-1][0], current)
                self.assertEqual(dialog.fidelity_value.text(), "1.0000")
            finally:
                release.set()
                dialog.reject()

        with (
            patch("quantum_simulator.gui.result_tools.fidelity", slow_fidelity),
            patch.object(CompareStatesDialog, "exec", switch_sources),
        ):
            window.compare_button.click()

    def test_compare_previous_and_current_results(self):
        """Previous is the last run once the edited circuit runs, then the state just before a measurement. A measured Bell pair has fidelity 0.5 with the pair."""
        window = self.window
        self.drop_gate("H", 0, 0)
        window.run_button.click()
        self.wait_for_editor()

        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)

        def last_run_only(dialog):
            first, second = dialog.sides
            self.assertEqual(first.picker.currentIndex(), -1)
            self.assertEqual(second.picker.currentText(), "Last run")
            self.assertEqual(second.description.text(), "Untitled | Run 1 | QuikQuak | 2 qubits")
            self.assertEqual(dialog.fidelity_value.text(), "-")

        self.compare_states(last_run_only)
        window.run_button.click()
        self.wait_for_editor()

        def runs(dialog):
            first, second = dialog.sides
            self.assertEqual((first.picker.currentText(), second.picker.currentText()), ("Previous result", "Current result"))
            self.assertEqual(first.description.text(), "Untitled | Run 1 | QuikQuak | 2 qubits")
            # |+0> and the Bell pair overlap by 1/2, so the fidelity is 1/4.
            self.assertEqual(dialog.fidelity_value.text(), "0.2500")

        self.compare_states(runs)
        self.click_wire_label(0)
        window.measure_button.click()
        bit = window.result_summary.text().removeprefix("Measured q0 = ")[0]

        def measurement(dialog):
            first, second = dialog.sides
            self.assertEqual(first.description.text(), "Untitled | Run 2 | QuikQuak | 2 qubits")
            self.assertEqual(second.description.text(), f"Untitled | Run 2 | QuikQuak | 2 qubits | after measuring q0 = {bit}")
            self.assertEqual(dialog.fidelity_value.text(), "0.5000")

        self.compare_states(measurement)

    def test_compare_with_imported_circuits(self):
        """An imported Bell circuit matches the current Bell pair. A one-qubit import runs once with its own gate and settings, shows the width mismatch, and leaves the editor alone."""
        window = self.window
        window._add_definition(MatrixGate("Rot", [[0, 1], [1, 0]]))
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        window.run_button.click()
        self.wait_for_editor()
        current, gates = window.session.results.current, list(window.session.gates)

        # This file's Rot is H, not the editor's X.
        noisy_rotation = Circuit(1, "1", (PlacedGate(0, "Rot", (0,)),), definitions=(MatrixGate("Rot", np.array([
            [1, 1],
            [1, -1],
        ]) / np.sqrt(2)),))
        settings = RunSettings(seed=3, p=0.5)
        rotation_file = self.data_directory / "noisy rotation.json"
        save_circuit(rotation_file, noisy_rotation, settings)
        imported = []

        def compare_imports(dialog):
            first, second = dialog.sides
            self.assertEqual(first.picker.currentIndex(), -1)
            self.assertEqual(second.picker.currentText(), "Current result")
            self.import_circuit(dialog, first, "")
            self.assertEqual(first.picker.currentIndex(), -1)

            self.import_circuit(dialog, first, str(shared_circuits()["bell"]))
            self.assertEqual(first.picker.currentText(), "Imported bell")
            self.assertEqual(dialog.fidelity_value.text(), "1.0000")

            self.import_circuit(dialog, first, str(rotation_file))
            self.assertEqual(first.description.text(), "noisy rotation | imported | QuikQuak | 1 qubit | noisy state vector, seed 3")
            assert_array_equal(dialog.snapshot(first).state.amplitudes, run(noisy_rotation, settings).amplitudes)
            self.assertEqual(dialog.fidelity_value.text(), "-")
            self.assertIn("A has 1 qubit and B has 2 qubits", dialog.status.text())

            for label in ("Imported bell", "Imported noisy rotation"):
                first.picker.setCurrentIndex(first.picker.findText(label))
                self.wait_for_comparison(dialog)
            self.assertEqual(runs.call_count, 2)

            self.import_circuit(dialog, first, str(TEST_CIRCUITS / "overlapping_gates.json"))
            self.assertIn("Could not import overlapping_gates.json", dialog.status.text())
            self.assertEqual(first.picker.currentText(), "Imported noisy rotation")
            imported.append(weakref.ref(dialog.snapshot(first).state))

        with patch.object(result_tools, "run_circuit_file", wraps=run_circuit_file) as runs:
            self.compare_states(compare_imports)

        gc.collect()
        self.assertIsNone(imported[0]())
        self.assertEqual(window.session.gates, gates)
        self.assertEqual(window.session.library.matrix("Rot")[0, 1], 1)
        self.assertIs(window.session.results.current, current)
        self.assertIsNotNone(window.session.result)


class TestSimulatorChoice(WindowTestCase):
    """Choose the simulator beside Run, see what it supports, and keep each result's simulator with it."""

    @contextmanager
    def held_qiskit(self):
        """Hold every Qiskit SDK call until release is set. Yield the calls made, release, and an event set once a call returns."""
        calls = []
        release = Event()
        returned = Event()
        run_statevector = Statevector.from_instruction

        def hold(circuit):
            calls.append(circuit)
            release.wait(5)
            state = run_statevector(circuit)
            returned.set()
            return state

        with patch.object(Statevector, "from_instruction", side_effect=hold):
            try:
                yield calls, release, returned
            finally:
                release.set()

    def process_events_until(self, condition):
        deadline = perf_counter() + 5
        while not condition():
            self.assertLess(perf_counter(), deadline, "The condition was not met.")
            QTest.qWait(10)

    def test_held_qiskit_run_keeps_the_window_responsive(self):
        """While a Qiskit call is held, the loading screen says Running Qiskit..., Qt handles other events, Run by button or Alt+R starts no second call, and the menus are off so Ctrl+N keeps the circuit. Releasing it shows the result and turns the menus back on."""
        window = self.window
        window.activateWindow()
        self.assertTrue(QTest.qWaitForWindowActive(window))
        self.drop_gate("X", 0, 0)
        window.simulator_choice.setCurrentText("Qiskit")
        with self.held_qiskit() as (calls, release, _):
            window.run_button.click()
            self.process_events_until(lambda: calls)
            self.assertTrue(window.loading_screen.isVisible())
            self.assertEqual(window.loading_message.text(), "Running Qiskit...")

            handled = []
            QTimer.singleShot(0, lambda: handled.append(window.loading_screen.isVisible()))
            QTest.qWait(50)
            self.assertEqual(handled, [True])
            window.run_button.click()
            QTest.keyClick(window, Qt.Key.Key_R, Qt.KeyboardModifier.AltModifier)
            QTest.qWait(50)
            self.assertEqual(len(calls), 1)
            self.assertFalse(window.menuBar().isEnabled())
            QTest.keyClick(window, Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier)
            self.assertEqual(len(window.session.gates), 1)
            self.assertTrue(window.loading_screen.isVisible())

            release.set()
            self.wait_for_editor()
        self.assertTrue(window.menuBar().isEnabled())
        self.assertEqual(len(calls), 1)
        self.assertEqual(window.result_source.text(), "from Qiskit")
        self.assertEqual(window.results_table.item(0, 0).text(), "10")

    def test_closing_during_a_qiskit_run_drops_its_result(self):
        """Closing while a Qiskit call is held stops the run at once. The call returns later without publishing a result or touching the deleted window."""
        window = self.window
        session = window.session
        self.drop_gate("X", 0, 0)
        window.simulator_choice.setCurrentText("Qiskit")
        with self.held_qiskit() as (calls, release, returned):
            window.run_button.click()
            self.process_events_until(lambda: calls)
            self.assertTrue(window.close())
            self.assertFalse(window._run_timer.isActive())
            self.dispose_window()

            release.set()
            self.assertTrue(returned.wait(5))
            QTest.qWait(50)
        self.assertIsNone(session.result)
        self.assertIsNone(session.results.current)

    def test_qiskit_explains_each_conflict_then_runs(self):
        """Qiskit names both changes that noise and a density matrix need and keeps Run off until both are made. Its result fills the table, wire labels, Bloch sphere and density matrix, and actions it lacks say why."""
        window = self.window
        self.drop_gate("H", 0, 0)
        self.drop_gate("X", 0, 1)
        window.noise_probability.setValue(0.1)
        window.simulation_mode.setCurrentIndex(window.simulation_mode.findData(True))
        self.assertEqual(window.simulator_choice.currentText(), "QuikQuak")

        window.simulator_choice.setCurrentText("Qiskit")
        message = window.simulator_message
        self.assertEqual(
            message.text(), "To run with Qiskit, set Noise p to 0 and choose State vector, or select QuikQuak."
        )
        self.assertFalse(window.run_button.isEnabled())
        self.assertTrue(window.noise_probability.isEnabled() and window.simulation_mode.isEnabled())
        window.noise_probability.setValue(0)
        self.assertEqual(message.text(), "To run with Qiskit, choose State vector, or select QuikQuak.")
        self.assertFalse(window.run_button.isEnabled())
        window.simulation_mode.setCurrentIndex(window.simulation_mode.findData(False))
        self.assertEqual(message.text(), "Qiskit only supports state vector runs.")
        window.debug_mode.setChecked(True)
        self.assertEqual(message.text(), "To run with Qiskit, turn off Debug Mode, or select QuikQuak.")
        window.debug_mode.setChecked(False)
        self.assertFalse(window.shot_plots_button.isEnabled())
        self.assertEqual(window.shot_plots_button.toolTip(), "Qiskit cannot run shots yet. Select QuikQuak to plot shots.")
        self.assertFalse(window.start_debug_action.isEnabled())

        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.result_source.text(), "from Qiskit")
        table = window.results_table
        self.assertEqual([table.item(row, 0).text() for row in range(table.rowCount())], ["01", "11"])
        self.assertEqual(table.item(0, 1).text(), "0.7071")
        self.assertEqual(self.wire_results(), ["50% 0 | 50% 1", "1"])
        sphere = window.bloch_sphere
        window.result_tabs.setCurrentWidget(sphere)
        sphere.wire.setCurrentText("q1")
        self.assertEqual(sphere.coordinates.text(), "X 0.000   Y 0.000   Z -1.000")

        def inspect(dialog):
            self.assertEqual(dialog.findChild(QTableWidget).item(1, 3).text(), "0.5")
            return QDialog.DialogCode.Accepted

        with patch.object(MatrixViewer, "exec", inspect):
            window.matrix_button.click()
        self.assertFalse(window.measure_button.isEnabled())
        self.assertEqual(
            window.measure_button.toolTip(),
            "Qiskit results cannot be measured yet. Select QuikQuak and run again to measure.",
        )

    def test_qiskit_aer_runs_noise_as_a_density_matrix_and_plots_noisy_shots(self):
        """With noise, Qiskit Aer asks for a density matrix before Run. Its result gives the bit flip on X's wire 10% and leaves the gate-free q1 at 0. Back in State vector, Run is off but Simulation plots draws Aer's noisy shots beside the exact probabilities."""
        window = self.window
        self.drop_gate("X", 0, 0)
        window.noise_probability.setValue(0.1)
        window.simulator_choice.setCurrentText("Qiskit Aer")
        self.assertEqual(
            window.simulator_message.text(),
            "To run with Qiskit Aer, choose Density matrix or set Noise p to 0, or select QuikQuak.",
        )
        self.assertFalse(window.run_button.isEnabled())

        window.simulation_mode.setCurrentIndex(window.simulation_mode.findData(True))
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.result_source.text(), "from Qiskit Aer")
        self.assertEqual(self.wire_results(), ["10% 0 | 90% 1", "0"])

        def run_shots(dialog):
            dialog.show()
            dialog.shots.setValue(2000)
            dialog.seed.setText("3")
            dialog.run_button.click()
            self.process_events_until(dialog.run_button.isEnabled)
            self.assertEqual(dialog.summary.text(), "2,000 shots | Seed 3")
            axes, = dialog.canvas.figure.axes
            exact, observed = axes.containers
            assert_allclose([bar.get_height() for bar in exact], [0.1, 0.9])
            assert_allclose([bar.get_height() for bar in observed], [0.1, 0.9], atol=0.03)
            dialog.reject()

        window.simulation_mode.setCurrentIndex(window.simulation_mode.findData(False))
        self.assertFalse(window.run_button.isEnabled())
        with patch.object(ShotPlotsDialog, "exec", run_shots):
            window.shot_plots_button.click()

    def test_result_keeps_its_simulator_until_another_run_succeeds(self):
        """A QuikQuak result still says QuikQuak after choosing Qiskit and after a Qiskit run fails. A successful Qiskit run takes over, and Compare states names both simulators."""
        window = self.window
        window.initial_state.lineEdit().selectAll()
        QTest.keyClicks(window.initial_state, "01")
        self.drop_gate("X", 0, 0)
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.result_source.text(), "from QuikQuak")

        window.simulator_choice.setCurrentText("Qiskit")
        self.assertEqual(window.result_source.text(), "from QuikQuak")
        self.assertTrue(window.result_summary.text().startswith("Last run"))
        with patch.object(Statevector, "from_instruction", side_effect=RuntimeError("Qiskit stopped")):
            window.run_button.click()
            self.wait_for_editor()
        self.assertEqual(
            window.result_summary.text(), "Last run shown. Qiskit run failed: Qiskit stopped. Run again, or select QuikQuak."
        )
        self.assertEqual(window.result_source.text(), "from QuikQuak")
        self.assertEqual(window.results_table.item(0, 0).text(), "11")

        def last_quikquak_run(dialog):
            _, second = dialog.sides
            self.assertEqual(second.picker.currentText(), "Last run")
            self.assertEqual(second.description.text(), "Untitled | Run 1 | QuikQuak | 2 qubits")

        self.compare_states(last_quikquak_run)
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.result_source.text(), "from Qiskit")
        self.assertEqual(window.results_table.item(0, 0).text(), "11")

        def both_simulators(dialog):
            first, second = dialog.sides
            self.assertEqual(first.description.text(), "Untitled | Run 1 | QuikQuak | 2 qubits")
            self.assertEqual(second.description.text(), "Untitled | Run 2 | Qiskit | 2 qubits")
            self.assertEqual(dialog.fidelity_value.text(), "1.0000")

        self.compare_states(both_simulators)

    def test_without_qiskit_the_app_explains_how_to_install_it(self):
        """Without the qiskit package the app opens with QuikQuak selected and still lists Qiskit. Choosing it shows how to install the dependencies and disables Run, and QuikQuak still runs."""
        # Every qiskit import now fails, as if the package were not installed.
        missing = {name: None for name in [*sys.modules, "qiskit"] if name.partition(".")[0] == "qiskit"}
        with patch.dict(sys.modules, missing):
            sys.modules.pop("quantum_simulator.integrations.adapters.qiskit", None)
            self.dispose_window()
            self.window = window = SimulatorWindow(self.data_directory)
            window.show()
            self.assertEqual(window.simulator_choice.currentText(), "QuikQuak")

            window.simulator_choice.setCurrentText("Qiskit")
            self.assertEqual(
                window.simulator_message.text(),
                "Qiskit needs the qiskit package. To install the project's dependencies, run uv sync --locked"
                " and restart the app, or select QuikQuak.",
            )
            self.assertFalse(window.run_button.isEnabled())
            window.simulator_choice.setCurrentText("QuikQuak")
            self.drop_gate("X", 0, 0)
            window.run_button.click()
            self.wait_for_editor()
            self.assertEqual(window.results_table.item(0, 0).text(), "10")


class MemoryKeyring(KeyringBackend):
    """Keep passwords in a dictionary, so tests never read or change the user's credential store."""

    priority = 1

    def __init__(self):
        super().__init__()
        self.passwords = {}

    def get_password(self, service, username):
        return self.passwords.get((service, username))

    def set_password(self, service, username, password):
        self.passwords[(service, username)] = password

    def delete_password(self, service, username):
        if self.passwords.pop((service, username), None) is None:
            raise PasswordDeleteError(username)


class FakeIbmJob:
    """A job that stays QUEUED until a test sets its state. Its counts come from running the compiled circuit on Aer."""

    def __init__(self, job_id, device, circuit, shots):
        self.id = job_id
        self.device = device
        self.circuit = circuit
        self.shots = shots
        self.state = "QUEUED"
        self.primitive_id = "executor"
        self.inputs = {"quantum_program": QuantumProgram(shots=shots, items=[CircuitItem(circuit=circuit)])}
        self.creation_date = None

    def job_id(self):
        return self.id

    def status(self):
        return self.state

    def backend(self):
        return self.device

    def result(self):
        counts = AerSimulator().run(self.circuit, shots=self.shots, seed_simulator=1).result().get_counts()
        bits = BitArray.from_counts(counts, num_bits=self.circuit.num_clbits)
        return PrimitiveResult([SamplerPubResult(DataBin(meas=bits))])


class FakeIbmService:
    """Stand in for QiskitRuntimeService: two real device snapshots, and the jobs the fake sampler queued."""

    def __init__(self, jobs, *, channel, token, instance):
        self.saved_jobs = jobs
        self.devices = {device.name: device for device in (FakeManilaV2(), FakeBrisbane())}

    def backends(self, operational):
        return list(self.devices.values())

    def backend(self, name):
        return self.devices[name]

    def least_busy(self, *, min_num_qubits, operational):
        return next(device for device in reversed(self.devices.values()) if device.num_qubits >= min_num_qubits)

    def jobs(self, limit):
        return list(reversed(self.saved_jobs.values()))[:limit]

    def job(self, job_id):
        return self.saved_jobs[job_id]


class FakeSampler:
    """Stand in for SamplerV2: queue each submitted circuit as a job of the fake service."""

    def __init__(self, jobs, *, mode):
        self.jobs = jobs
        self.device = mode

    def run(self, pubs, *, shots):
        (circuit,) = pubs
        job = FakeIbmJob(f"job-{len(self.jobs) + 1}", self.device, circuit, shots)
        self.jobs[job.id] = job
        return job


class TestIbmQuantum(WindowTestCase):
    """Submit the circuit to an IBM device and reopen jobs by ID, through Run on Real Quantum Devices > IBM Quantum and a fake IBM service."""

    def setUp(self):
        super().setUp()
        self.keyring = MemoryKeyring()
        previous_keyring = keyring.get_keyring()
        keyring.set_keyring(self.keyring)
        self.addCleanup(keyring.set_keyring, previous_keyring)
        self.jobs = {}
        for name, fake in (("QiskitRuntimeService", FakeIbmService), ("SamplerV2", FakeSampler)):
            patcher = patch.object(ibm, name, partial(fake, self.jobs))
            patcher.start()
            self.addCleanup(patcher.stop)

    def use_ibm_dialog(self, steps):
        """Open Run on Real Quantum Devices > IBM Quantum..., let steps drive the dialog, then close it."""
        def drive(dialog):
            try:
                steps(dialog)
            finally:
                dialog.reject()

        with patch.object(IbmDialog, "exec", drive):
            self.window.ibm_action.trigger()

    def click_and_wait(self, dialog, button):
        """Click a button that sends a request, and process events until its result is shown."""
        button.click()
        deadline = perf_counter() + 30
        while dialog.busy:
            self.assertLess(perf_counter(), deadline, "The IBM request did not finish.")
            QTest.qWait(10)

    def test_submit_to_a_chosen_device_then_reopen_the_job_by_id(self):
        """Connect lists the devices. Submit compiles Y on q0 into the chosen device's qubits and gates, which lack Y, measures both wires and shows a copyable job ID. A new dialog connects with the saved key and opens the job by ID: queued at first, then done with counts 10, q0 on the left."""
        self.drop_gate("Y", 0, 0)

        def submit(dialog):
            dialog.api_key.setText("fake-key")
            self.click_and_wait(dialog, dialog.connect_button)
            devices = [dialog.device.itemText(index) for index in range(dialog.device.count())]
            self.assertEqual(devices, ["Least busy", "fake_brisbane (127 qubits)", "fake_manila (5 qubits)"])
            dialog.device.setCurrentText("fake_manila (5 qubits)")
            self.click_and_wait(dialog, dialog.refresh_button)
            self.assertEqual(dialog.device.currentData(), "fake_manila")
            dialog.shots.setValue(500)
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Cancel) as prompt:
                self.click_and_wait(dialog, dialog.submit_button)
            self.assertIn("500 shots on fake_manila", prompt.call_args.args[2])
            self.assertEqual(prompt.call_args.args[-1], QMessageBox.StandardButton.Cancel)
            self.assertFalse(self.jobs)
            with (
                patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes),
                patch.object(FakeIbmJob, "status", side_effect=TimeoutError),
            ):
                self.click_and_wait(dialog, dialog.submit_button)
            self.assertEqual(dialog.job_id.text(), "job-1")
            self.assertIn("SUBMITTED", dialog.status.text())
            dialog.copy_button.click()
            self.assertEqual(QApplication.clipboard().text(), "job-1")

        self.use_ibm_dialog(submit)
        job = self.jobs["job-1"]
        self.assertEqual((job.device.name, job.circuit.num_qubits, job.shots), ("fake_manila", 5, 500))
        device_operations = set(job.device.target.operation_names) | {"barrier"}
        self.assertLessEqual(set(job.circuit.count_ops()), device_operations)
        self.assertEqual(job.circuit.count_ops()["measure"], 2)

        def reopen(dialog):
            self.assertEqual(dialog.api_key.text(), "fake-key")
            self.click_and_wait(dialog, dialog.connect_button)
            self.click_and_wait(dialog, dialog.jobs_button)
            self.assertEqual(dialog.history.itemData(0), "job-1")
            dialog.history.activated.emit(0)
            self.assertIn("meas", dialog._connection.job_circuits("job-1"))
            self.click_and_wait(dialog, dialog.open_job_button)
            self.assertEqual(dialog.status.text(), "Job on fake_manila: QUEUED. Open the job again later for its counts.")
            self.assertEqual(dialog.counts.rowCount(), 0)

            job.state = "DONE"
            self.click_and_wait(dialog, dialog.open_job_button)
            self.assertEqual(dialog.status.text(), "Job on fake_manila: DONE.")
            counts = dialog.counts
            rows = [[counts.item(row, column).text() for column in range(3)] for row in range(counts.rowCount())]
            self.assertEqual(rows, [["10", "500", "100.00%"]])
            job.primitive_id = "sampler"
            job.inputs = {"pubs": [(job.circuit, None, job.shots)]}
            self.assertIn("meas", dialog._connection.job_circuits(job.id))
            self.assertEqual(dialog._connection.job(job.id).counts, {"10": 500})
            job.primitive_id = "estimator"
            self.click_and_wait(dialog, dialog.open_job_button)
            self.assertIn("DONE", dialog.status.text())
            self.assertEqual(counts.rowCount(), 0)

        self.use_ibm_dialog(reopen)

    def test_api_key_stays_in_the_credential_store(self):
        """Connect keeps the key in the credential store only: no log line, saved circuit or export contains it. Forget key removes it."""
        window = self.window
        self.drop_gate("H", 0, 0)
        key = "fake-key-7f3a9c"

        def submit(dialog):
            dialog.api_key.setText(key)
            dialog.instance.setText("fake-instance")
            self.click_and_wait(dialog, dialog.connect_button)
            path = self.data_directory / "hardware" / "ibm_circuit.py"
            with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")) as choose_path:
                dialog.export_button.click()
            self.assertEqual(Path(choose_path.call_args.args[2]), path)
            source = path.read_text(encoding="utf-8")
            self.assertNotIn(key, source)
            self.assertNotIn("Statevector", source)
            self.assertNotIn("fake-instance", source)
            with patch("builtins.print") as output:
                exec(compile(source, str(path), "exec"), {})
            self.assertEqual(sum(output.call_args.args[0].values()), dialog.shots.value())
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
                self.click_and_wait(dialog, dialog.submit_button)
            self.assertEqual(dialog.job_id.text(), "job-1")

        # Compiling logs each transpiler pass, so the capture is never empty.
        with self.assertLogs(level="DEBUG") as logs:
            self.use_ibm_dialog(submit)
        service = "QuikQuak IBM Quantum"
        self.assertEqual(self.keyring.passwords, {(service, "api_key"): key, (service, "instance"): "fake-instance"})
        self.assertFalse([line for line in logs.output if key in line])

        circuit_path = self.data_directory / "circuits" / "Plus.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(circuit_path), "")):
            window.save_as_action.trigger()
        with patch.object(QFileDialog, "exec", return_value=QDialog.DialogCode.Accepted):
            window.export_qasm_action.trigger()
            window.export_python_actions["Qiskit"].trigger()
            window.export_ibm_python_action.trigger()
        saved = [path for path in self.data_directory.rglob("*") if path.is_file()]
        self.assertEqual(len(saved), 5)
        self.assertIn(self.data_directory / "hardware" / "Plus_ibm.py", saved)
        for path in saved:
            self.assertNotIn(key, path.read_text())

        def forget(dialog):
            self.assertEqual(dialog.api_key.text(), key)
            dialog.forget_button.click()
            self.assertEqual(dialog.api_key.text(), "")

        self.use_ibm_dialog(forget)
        self.assertEqual(self.keyring.passwords, {})


class TechnicalTests(WindowTestCase):
    """Check Run, Measure, error recovery, the qubit limits, and closing a busy window."""

    def test_wide_registers_can_be_edited_but_run_reports_the_limit(self):
        """101 qubits is refused. 40 qubits takes a typed 40-bit initial state, and Run reports the state-vector limit."""
        window = self.window
        window.qubit_count.lineEdit().selectAll()
        with patch.object(QMessageBox, "warning") as warning:
            QTest.keyClicks(window.qubit_count, "101")
            QTest.keyClick(window.qubit_count, Qt.Key.Key_Return)
        warning.assert_called_once()
        self.assertEqual(window.session.qubits, 2)

        window.qubit_count.setValue(40)
        window.initial_state.lineEdit().selectAll()
        QTest.keyClicks(window.initial_state, "1" + "0" * 38 + "1")
        self.assertEqual(window.initial_state.value(), 2**39 + 1)

        with patch.object(QMessageBox, "warning") as warning, patch.object(window, "_choose_export_path") as choose:
            window.export_python_actions["Qiskit"].trigger()
        self.assertIn("at most 20 qubits", warning.call_args.args[2])
        choose.assert_not_called()
        source = ibm.run_script(window.session.circuit(window.initial_state.text()), None, 1)
        with self.assertRaisesRegex(ValueError, "at most 20 qubits"):
            exec(source, {})

        window.run_button.click()
        self.wait_for_editor()
        self.assertIn("at most 20 qubits", window.result_summary.text())
        self.assertFalse(window.measure_button.isEnabled())

    def test_run_then_measure(self):
        """Run shows loading, then the Bell pair can be measured."""
        window = self.window
        window.circuit_view.gate_dropped.emit("H", 0, 0)
        window.circuit_view.gate_dropped.emit("CNOT", 1, 0)
        window.circuit_view.gate_dropped.emit("CNOT", 1, 1)
        window.run_button.click()
        self.assertTrue(window.loading_screen.isVisible())
        self.assertFalse(window.measure_button.isEnabled())
        self.wait_for_editor()

        table = window.results_table
        self.assertEqual(table.rowCount(), 2)
        for row, basis in enumerate(("00", "11")):
            self.assertEqual(table.item(row, 0).text(), basis)
            self.assertEqual(table.item(row, 1).text(), "0.7071")
            self.assertEqual(table.item(row, 2).text(), "50.00%")
        window.measure_button.click()
        self.assertEqual(table.rowCount(), 1)
        self.assertIn(table.item(0, 0).text(), ("00", "11"))
        self.assertEqual(table.item(0, 2).text(), "100.00%")

    def test_retry_after_error(self):
        """A failed run returns to the editor and can be retried."""
        window = self.window
        window.circuit_view.gate_dropped.emit("X", 0, 0)
        with patch.object(QuantumState, "apply_gate", side_effect=ValueError("invalid gate")):
            window.run_button.click()
            self.wait_for_editor()
        self.assertIn("invalid gate", window.result_summary.text())
        self.assertFalse(window.measure_button.isEnabled())
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.results_table.item(0, 0).text(), "10")

    def test_close_during_run(self):
        """Closing during a run discards unfinished results."""
        window = self.window
        window.run_button.click()
        window.close()
        window.show()
        self.assertFalse(window.loading_screen.isVisible())
        self.assertFalse(window._run_timer.isActive())
        self.assertFalse(window.measure_button.isEnabled())
        self.assertEqual(window.results_table.rowCount(), 0)


class TestWindowLayout(WindowTestCase):
    """Check the fixed parts of the editor layout."""

    def test_logo_below_results(self):
        """QuikQuak shows its duck icon and shares a footer with the course logo."""
        window = self.window
        self.assertEqual(window.windowTitle(), "QuikQuak")
        self.assertFalse(window.windowIcon().pixmap(32, 32).isNull())
        self.assertFalse(window.duck_logo.pixmap().isNull())
        self.assertEqual(round(window.duck_logo.pixmap().deviceIndependentSize().height()), 52)
        duck_center = window.duck_logo.mapTo(window, window.duck_logo.rect().center())
        course_left = window.logo.mapTo(window, window.logo.rect().topLeft())
        self.assertLess(duck_center.x(), course_left.x())
        self.assertIn(duck_center.y(), range(course_left.y(), course_left.y() + window.logo.height()))
        logo = window.logo.icon().pixmap(window.logo.iconSize(), window.logo.devicePixelRatioF())
        self.assertFalse(logo.isNull())
        self.assertEqual(round(logo.deviceIndependentSize().height()), 52)

        table = window.results_table
        table_bottom = table.mapTo(window, table.rect().bottomLeft()).y()
        self.assertGreater(window.logo.mapTo(window, window.logo.rect().topLeft()).y(), table_bottom)


class TestMemoryLifetime(WindowTestCase):
    """Check that discarded simulation states and native Qt timers are released."""

    def test_replacing_and_clearing_results(self):
        """Rerunning keeps only the current and previous results to compare, and clearing the circuit keeps both."""
        window = self.window
        window.circuit_view.gate_dropped.emit("H", 0, 0)
        results = []
        for _ in range(3):
            window.run_button.click()
            self.wait_for_editor()
            # A weak reference lets the test observe a state without keeping it alive.
            results.append(weakref.ref(window.session.result))

        gc.collect()
        self.assertIsNone(results[0]())
        self.assertTrue(window.measure_button.isEnabled())

        window.clear_button.click()
        gc.collect()
        self.assertIsNone(window.session.result)
        self.assertEqual([result() is None for result in results], [True, False, False])

    def test_disposing_window_destroys_run_timer(self):
        """Disposing of a busy window destroys its timer."""
        window = self.window
        window_destroyed = QSignalSpy(window.destroyed)
        timer_destroyed = QSignalSpy(window._run_timer.destroyed)
        window.run_button.click()
        self.assertTrue(window._run_timer.isActive())

        self.dispose_window()

        self.assertEqual(window_destroyed.count(), 1)
        self.assertEqual(timer_destroyed.count(), 1)


class TestDebugMode(WindowTestCase):
    """Navigate the main circuit and inspect its paused results."""

    def step(self, button):
        button.click()
        if self.window._run_steps is not None:
            self.wait_for_editor()

    def test_debug_phase_and_matrix(self):
        """Run and debug share amplitude and phase formatting, and an open matrix follows Back and Next."""
        window = self.window
        self.assertFalse(window.debug_mode.isChecked())
        window.qubit_count.setValue(1)
        self.drop_gate("H", 0, 0)
        self.drop_gate("Z", 1, 0)
        self.step(window.run_button)
        table = window.results_table
        final_row = [table.item(1, i).text() for i in range(4)]
        self.assertEqual(final_row[:3], ["1", "-0.7071", "50.00%"])
        self.assertEqual(abs(float(final_row[3])), 180)

        window.debug_mode.click()
        self.assertTrue(window.measure_basis.isVisible())
        self.assertTrue(window.measure_button.isVisible())
        self.step(window.run_button)
        window.measure_basis.setCurrentIndex(1)
        self.assertEqual(window.session.run_settings.basis, "hadamard")
        self.assertFalse(window.back_button.isEnabled())
        self.assertEqual(table.rowCount(), 1)
        window.matrix_button.click()
        matrix = window._debug_matrix.table
        for button, expected in ((window.next_button, "0.5"), (window.next_button, "-0.5"), (window.back_button, "0.5")):
            self.step(button)
            self.assertEqual(matrix.item(0, 1).text(), expected)
            self.assertEqual(matrix.item(0, 0).text(), "0.5")
        self.step(window.next_button)
        self.assertFalse(window.next_button.isEnabled())
        self.assertEqual([table.item(1, i).text() for i in range(4)], final_row)
        window.debug_mode.click()
        self.assertTrue(window.measure_basis.isVisible())
        self.assertEqual(window.measure_basis.currentData(), "hadamard")
        self.assertTrue(window.measure_button.isVisible())

    def test_debug_seed_and_bell_wires(self):
        """Bell wire readouts and their hover explanations track each gate, and a seeded noisy run reproduces its state after Back."""
        window = self.window
        self.drop_gate("H", 0, 0)
        self.drop_gate("Z", 0, 1)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        window.debug_mode.click()
        self.step(window.run_button)
        self.assertTrue(window.last_seed_label.text().isdigit())
        self.step(window.next_button)
        self.assertEqual(self.wire_results(), ["50% 0 | 50% 1", "0"])
        self.assertEqual(self.hover_tooltips("State |+>"), [PURE_STATE_TOOLTIP])
        self.step(window.next_button)
        self.assertEqual(self.wire_results(), ["50% 0 | 50% 1"] * 2)
        self.assertEqual(self.hover_tooltips("Mixed"), [MIXED_STATE_TOOLTIP] * 2)
        self.assertEqual(window.results_table.horizontalHeaderItem(0).text(), "0/1 basis state")
        window.seed.setText("123")
        self.assertFalse(window.next_button.isEnabled())
        self.assertIsNone(window.circuit_view._debug_column)
        window.noise_probability.setValue(0.35)
        window.idle_noise.click()
        self.step(window.run_button)
        expected = run(window.session.circuit("00"), window.session.run_settings)
        for button in (window.next_button, window.next_button, window.back_button, window.next_button):
            self.step(button)
        assert_array_equal(window.debug_session.state.amplitudes, expected.amplitudes)

    def test_measure_paused_editor_state(self):
        """A paused measurement respects wire and basis selection and survives backward and forward stepping."""
        window = self.window
        self.drop_gate("X", 0, 1)
        self.drop_gate("H", 1, 0)
        window.seed.setText("23")
        window.debug_mode.click()
        self.click_wire_label(0)
        self.step(window.run_button)
        self.step(window.next_button)
        window.measure_basis.setCurrentIndex(1)
        self.step(window.measure_button)
        summary = window.result_summary.text()
        self.assertIn("Measured q0", summary)
        self.assertIn("+/- basis", summary)
        symbol = "+" if "q0 = +" in summary else "-"
        self.assertEqual(self.wire_shots(), {0: f"Measured {symbol} (+/-)"})
        self.assertEqual(window.results_table.rowCount(), 2)
        self.step(window.next_button)
        final = window.debug_session.state.amplitudes.copy()
        self.assertEqual(self.wire_shots(), {})
        self.assertEqual(window.results_table.rowCount(), 1)
        self.step(window.back_button)
        self.step(window.back_button)
        self.step(window.next_button)
        self.assertEqual(window.result_summary.text(), summary)
        self.assertEqual(self.wire_shots(), {0: f"Measured {symbol} (+/-)"})
        self.step(window.next_button)
        assert_array_equal(window.debug_session.state.amplitudes, final)

    def test_change_basis_after_measurement(self):
        """Switching basis measures the collapsed Bell pair and preserves its spectator wire in both run modes."""
        window = self.window
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        self.click_wire_label(0)
        window.seed.setText("23")
        for density in (False, True):
            for inline in (False, True):
                with self.subTest(density=density, inline=inline):
                    window.simulation_mode.setCurrentIndex(int(density))
                    window.debug_mode.setChecked(inline)
                    window.measure_basis.setCurrentIndex(0)
                    self.step(window.run_button)
                    if inline:
                        self.step(window.next_button)
                        self.step(window.next_button)
                    self.step(window.measure_button)
                    state = window.debug_session.state if inline else window.session.result
                    spectator = state.probabilities_of(1)
                    self.assertAlmostEqual(max(spectator), 1)
                    window.measure_basis.setCurrentIndex(1)
                    assert_allclose(state.probabilities_of(0, basis="hadamard"), [0.5, 0.5])
                    self.step(window.measure_button)
                    state = window.debug_session.state if inline else window.session.result
                    assert_allclose(state.probabilities_of(1), spectator, atol=1e-12)
                    assert_allclose(state.probabilities_of(0), [0.5, 0.5])
                    self.assertAlmostEqual(max(state.probabilities_of(0, basis="hadamard")), 1)
                    summary = window.result_summary.text()
                    self.step(window.measure_button)
                    self.assertEqual(window.result_summary.text(), summary)

    def test_debug_menu_opens_independent_window(self):
        """Both debuggers group gates in occupied columns and navigate their results independently."""
        window = self.window
        self.drop_gate("H", 0, 0)
        self.drop_gate("X", 0, 1)
        self.drop_gate("Z", 2, 0)
        window.seed.setText("23")

        def wait_for_step(dialog):
            deadline = perf_counter() + 5
            while not dialog.timeline.isEnabled():
                self.assertLess(perf_counter(), deadline)
                QTest.qWait(5)

        def inspect(dialog):
            dialog.show()
            wait_for_step(dialog)
            self.assertEqual(dialog.session.settings.seed, 23)
            self.assertEqual(dialog.session.step, 0)
            self.assertEqual(dialog.timeline.count(), 3)
            self.assertEqual(dialog.timeline.item(1).text(), "Column 1 - H (q0), X (q1)")
            self.assertIn("Column 3", dialog.timeline.item(2).text())
            dialog.matrix_button.click()
            dialog.timeline.setCurrentRow(2)
            wait_for_step(dialog)
            self.assertEqual(dialog.table.item(1, 1).text(), "-0.7071")
            self.assertEqual(dialog.view._debug_column, 2)
            self.assertEqual(dialog.matrix.table.item(1, 3).text(), "-0.5")
            dialog.back.click()
            wait_for_step(dialog)
            self.assertEqual(dialog.matrix.table.item(1, 3).text(), "0.5")
            dialog.replay.click()
            wait_for_step(dialog)
            self.assertEqual(dialog.table.rowCount(), 1)
            dialog.reject()

        with patch.object(DebugDialog, "exec", inspect):
            window.start_debug_action.trigger()
            self.assertFalse(window.debug_mode.isChecked())
            self.assertEqual(window.results_table.rowCount(), 0)
            window.debug_mode.click()
            self.step(window.run_button)
            self.step(window.next_button)
            window.start_debug_action.trigger()
            self.assertEqual(window.debug_session.step, 1)
            self.assertEqual(window.results_table.item(1, 0).text(), "11")
            self.assertEqual(window.results_table.item(1, 1).text(), "0.7071")
