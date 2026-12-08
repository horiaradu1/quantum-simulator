"""Create, manage and reopen custom gates in the editor."""

from pathlib import Path
from unittest.mock import patch

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFileDialog, QInputDialog, QMessageBox, QTableWidget

from quantum_simulator import Circuit, ControlledGate, MatrixGate, PlacedGate, run
from quantum_simulator.circuits.gate_library import (
    CircuitGate,
    ClashChoice,
    GateOperation,
)
from quantum_simulator.gui.gate_dialogs import (
    CircuitGateDialog,
    ControlledGateDialog,
    MatrixGateDialog,
)
from quantum_simulator.gui.gate_manager import GateManagerDialog
from quantum_simulator.gui.circuit_view import CircuitView
from quantum_simulator.gui.window import SimulatorWindow
from quantum_simulator.serialization.circuit_file import save_circuit
from quantum_simulator.serialization.gate_file import load_gates, save_gates

from .case import WindowTestCase


class TestUserGates(WindowTestCase):
    """Define gates through the Gates menu and use them in the circuit."""

    def test_define_open_edit_and_save_gate(self):
        """A saved gate can be opened, edited and saved back to its own file, and a circuit with the old version can use the edited one."""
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
        """A typed matrix becomes a palette gate that runs like its matrix, and a non-unitary matrix is refused."""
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

            fill_cells(dialog, [["1", "0"], ["0", "exp(i*pi)"]])
            self.assertEqual(dialog.cell_values[1][1].text(), "= -1")
            self.assertTrue(dialog.cells[1][1].font().bold())
            dialog.cells[1][1].setText("1-1")
            self.assertFalse(dialog.cells[1][1].font().bold())

            fill_cells(dialog, [["0.6", "-0.8"], ["0.8", "0.6"]])
            self.assertTrue(ok_button.isEnabled())
            return QDialog.DialogCode.Accepted.value

        with patch.object(MatrixGateDialog, "exec", fill_and_accept):
            window.new_matrix_gate_action.trigger()
        self.assertTrue(window.gate_buttons["Rot"].isChecked())

        self.drop_gate("Rot", 0, 0)
        window.run_button.click()
        self.wait_for_editor()
        assert_allclose(window.session.result.amplitudes, [0.6, 0, 0.8, 0], atol=1e-12)

    def test_create_or_create_and_save(self):
        """Create adds the gate to the palette, and Create and save also writes it to a file, retrying after a cancel or failed write."""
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
        """A gate in an opened circuit with the same name as mine is renamed or replaced, and Cancel or a bad file changes nothing."""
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
        """Opening a gate whose name is taken does nothing on Cancel, and Use mine keeps the open circuit unchanged."""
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
        """Saving one gate from a file of two rewrites only that gate."""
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
        """If the only saved copy of a gate is overwritten, closing warns about losing the gate again."""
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
        """Closing asks before losing a custom gate that no file holds, and saving a circuit that uses it is enough."""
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


class TestGateManager(WindowTestCase):
    """Inspect gates and delete custom ones through Gates -> Manage gates."""

    def test_visualize_nested_controlled_gate(self):
        """The diagram expands a nested circuit on mapped wires with its controls, angle and matrix block."""
        session = self.window.session
        session.library.add(
            MatrixGate("Flip", [[0, 1], [1, 0]]),
            CircuitGate("Inner", 2, (GateOperation("RY", (1,), 0.5), GateOperation("CNOT", (1, 0)))),
            CircuitGate("Outer", 2, (GateOperation("Inner", (1, 0)), GateOperation("Flip", (1,)))),
            ControlledGate("COuter", "Outer", 3),
        )
        manager = GateManagerDialog(session, self.window)
        self.addCleanup(manager.deleteLater)
        self.assertTrue(manager.visualize_button.isHidden())
        manager.select_gate("COuter")
        self.assertFalse(manager.visualize_button.isHidden())

        opened = []

        def inspect(dialog):
            opened.append(dialog.windowTitle())
            diagram = dialog.findChild(CircuitView)
            self.assertIsNone(dialog.findChild(QTableWidget))
            self.assertFalse(diagram._editable)
            gates = diagram._gates
            self.assertEqual(gates, (
                PlacedGate(0, "RY", (0, 1), 0.5),
                PlacedGate(1, "CNOT", (0, 1, 2)),
                PlacedGate(2, "Flip", (0, 2)),
            ))
            self.assertEqual(diagram._enclosing_controls, dict.fromkeys(gates, 1))

        with patch.object(QDialog, "exec", inspect):
            manager.visualize_button.click()
        self.assertEqual(opened, ["Gate diagram — COuter"])
        self.assertEqual(session.gates, [])

    def test_custom_gate_can_be_deleted_only_after_removing_it(self):
        """A placed custom gate shows its matrix but can be deleted only after it is removed from the circuit."""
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

        with patch.object(GateManagerDialog, "exec", check_blocked):
            window.manage_gates_action.trigger()
        self.right_click_cell(0, 0)
        with patch.object(GateManagerDialog, "exec", delete):
            window.manage_gates_action.trigger()
        self.assertNotIn("Rot", window.gate_buttons)
        self.assertNotIn("Rot", window.session.library)

    def test_large_gate_shows_a_note_instead_of_its_matrix(self):
        """A six-wire gate shows a note instead of its 64x64 matrix."""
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
