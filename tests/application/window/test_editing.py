"""Place, edit and save circuits through the desktop editor."""

import tempfile
from math import pi
from pathlib import Path
from unittest.mock import patch

from numpy.testing import assert_allclose, assert_array_equal
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QFileDialog, QGraphicsSimpleTextItem, QInputDialog, QMessageBox
from qiskit import qasm3
from qiskit.quantum_info import Statevector

from quantum_simulator import Circuit, PlacedGate, run
from quantum_simulator.gui.gate_dialogs import ControlledGateDialog
from quantum_simulator.integrations.adapters.qiskit import to_qiskit
from quantum_simulator.serialization.circuit_file import save_circuit

from .case import TEST_CIRCUITS, WindowTestCase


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
        """Edited rotation angles survive save, reopen and QASM export. Cancelling an angle discards the placement."""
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
