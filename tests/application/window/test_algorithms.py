"""Generate native algorithm circuits through the desktop menu."""

from unittest.mock import patch

from PySide6.QtWidgets import QInputDialog, QMessageBox

from .case import WindowTestCase


class TestAlgorithmsMenu(WindowTestCase):
    """Check that generated circuits use the editor's normal document workflow."""

    def test_balanced_circuit_run_and_unsaved_prompt(self):
        """Deutsch-Jozsa from the menu: a balanced table runs to 10, then New circuit asks before discarding it."""
        window = self.window
        with patch.object(QInputDialog, "getText", return_value=("0011", True)):
            window.deutsch_jozsa_action.trigger()
        self.assertIn("1 oracle call. Balanced function.", window.statusBar().currentMessage())
        self.assertIn("at least one 1", window.statusBar().currentMessage())
        window.run_button.click()
        self.wait_for_editor()
        self.assertAlmostEqual(window.session.result.probabilities_of(0, 1)[2], 1)
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Cancel) as prompt:
            window.new_circuit_action.trigger()
        prompt.assert_called_once()
        self.assertEqual(prompt.call_args.args[1], "Unsaved changes")
        self.assertIn("Deutsch-Jozsa", window.circuit_title.text())
        window.new_circuit_action.trigger()
        self.assertEqual(window.statusBar().currentMessage(), "")

    def test_teleportation_angles_open_in_editor(self):
        """Teleportation from the menu: the two angles become editable RY and RZ gates in an unsaved three-qubit circuit."""
        window = self.window
        with patch.object(QInputDialog, "getDouble", side_effect=[(1.2, True), (-0.75, True)]):
            window.quantum_teleportation_action.trigger()
        self.assertEqual(window.session.qubits, 3)
        rotations = [(gate.name, gate.angle) for gate in window.session.gates if gate.angle is not None]
        self.assertEqual(rotations, [("RY", 1.2), ("RZ", -0.75)])
        self.assertTrue(window.session.modified)

    def test_cancelled_and_invalid_generators_preserve_the_editor(self):
        """Bernstein-Vazirani from the menu stays open after a cancelled Grover prompt and an invalid Deutsch-Jozsa table."""
        window = self.window
        with patch.object(QInputDialog, "getText", return_value=("011", True)):
            window.bernstein_vazirani_action.trigger()
        self.assertIn("011", window.statusBar().currentMessage())
        circuit = window.session.circuit(window.initial_state.text())
        with patch.object(QInputDialog, "getText", return_value=("101", True)), \
                patch.object(QInputDialog, "getItem", return_value=("Custom", True)), \
                patch.object(QInputDialog, "getInt", return_value=(2, False)):
            window.grover_action.trigger()
        with patch.object(QInputDialog, "getText", return_value=("bad", True)), patch.object(window, "_warn") as warn:
            window.deutsch_jozsa_action.trigger()
        warn.assert_called_once()
        self.assertEqual(window.session.circuit(window.initial_state.text()), circuit)
