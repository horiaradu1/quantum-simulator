"""Step through and measure a circuit in the desktop debuggers."""

from time import perf_counter
from unittest.mock import patch

from numpy.testing import assert_allclose, assert_array_equal
from PySide6.QtTest import QTest

from quantum_simulator import run
from quantum_simulator.gui.debug_dialog import DebugDialog
from quantum_simulator.gui.result_labels import MIXED_STATE_TOOLTIP, PURE_STATE_TOOLTIP, with_purity

from .case import WindowTestCase


class TestDebugMode(WindowTestCase):
    """Navigate the main circuit and inspect its paused results."""

    def step(self, button):
        button.click()
        if self.window._run_steps is not None:
            self.wait_for_editor()

    def test_debug_phase_and_matrix(self):
        """The debugger shows amplitudes and phases like Run, and an open density matrix follows Back and Next."""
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
        """Per-wire Bell readouts update after each gate, and a seeded noisy run gives the same state after Back."""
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
        self.assertEqual(self.hover_tooltips("State |+>"), [with_purity(PURE_STATE_TOOLTIP, 1.0)])
        self.step(window.next_button)
        self.assertEqual(self.wire_results(), ["50% 0 | 50% 1"] * 2)
        self.assertEqual(self.hover_tooltips("Mixed"), [with_purity(MIXED_STATE_TOOLTIP, 0.5)] * 2)
        self.assertEqual(window.results_table.horizontalHeaderItem(0).text(), "State")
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
        """Measuring while paused uses the chosen wires and basis, and the result survives stepping back and forward."""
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
        """Measuring a collapsed Bell pair in the other basis leaves the third wire unchanged, in both simulation modes."""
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
        """The debugger window and the editor's debugger step through columns independently."""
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
