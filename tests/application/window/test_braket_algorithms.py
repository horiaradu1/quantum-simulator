"""Open Amazon Braket library algorithms from File > Examples > Amazon Braket with chosen parameters."""

from unittest.mock import patch

from quantum_simulator import run
from quantum_simulator.gui.braket_algorithm_dialog import BraketAlgorithmDialog

from .case import WindowTestCase


class TestBraketAlgorithms(WindowTestCase):
    """Build a library algorithm's circuit with the dialog's parameters and open it in the editor."""

    def test_bernstein_vazirani_opens_for_the_chosen_hidden_string(self):
        """The dialog shows the library's description and credit, rejects a bad hidden string, then opens the chosen one."""
        window = self.window
        menu = {action.text(): action for action in window.braket_examples_menu.actions()}
        self.assertEqual(len(menu), 16)

        def choose_hidden_string(dialog):
            try:
                description = dialog.description.toPlainText()
                self.assertIn("Bernstein-Vazirani algorithm is the first quantum algorithm", description)
                self.assertIn("Amazon Braket Algorithm Library by Amazon.com, Inc., Apache-2.0", description)
                dialog.fields["hidden_string"].setText("12")
                dialog.open_button.click()
                self.assertIn("enter a string of 0s and 1s", dialog.status.text())
                self.assertEqual(window.session.gates, [])
                dialog.fields["hidden_string"].setText("1101")
                dialog.open_button.click()
            finally:
                dialog.reject()

        with patch.object(BraketAlgorithmDialog, "exec", choose_hidden_string):
            menu["Bernstein-Vazirani Algorithm"].trigger()

        self.assertEqual(window.circuit_title.text(), "Circuit: Bernstein-Vazirani Algorithm")
        self.assertEqual(window.session.qubits, 5)
        state = run(window.session.circuit(window.initial_state.text()))
        found = sum(outcome.probability for outcome in state.outcomes() if outcome.basis.startswith("1101"))
        self.assertAlmostEqual(found, 1)
