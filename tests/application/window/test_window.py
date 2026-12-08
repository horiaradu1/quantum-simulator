"""Check the main window layout, run lifecycle and recovery."""

import gc
import weakref
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPalette
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QFileDialog, QMessageBox

from quantum_simulator import QuantumState
from quantum_simulator.gui.circuit_view import circuit_image
from quantum_simulator.integrations.hardware import ibm

from .case import WindowTestCase


class TechnicalTests(WindowTestCase):
    """Check Run, Measure, error recovery, the qubit limits, and closing a busy window."""

    def test_export_current_circuit_png(self):
        """File export captures the unsaved gates and starting bits in a readable PNG."""
        window = self.window
        self.drop_gate("H", 0, 0)
        window.initial_state.setValue(2)
        expected = circuit_image(window.session.circuit(window.initial_state.text()))
        path = self.data_directory / "diagram.png"
        with patch.object(QFileDialog, "exec", return_value=True), patch.object(
            QFileDialog, "selectedFiles", return_value=[str(path)]
        ):
            window.export_png_action.trigger()
        self.assertEqual(path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(QImage(str(path)).convertToFormat(expected.format()), expected)

    def test_wide_registers_can_be_edited_but_run_reports_the_limit(self):
        """201 qubits is refused, while 40 qubits can be edited and Run declines them as above the state-vector limit."""
        window = self.window
        window.qubit_count.lineEdit().selectAll()
        with patch.object(QMessageBox, "warning") as warning:
            QTest.keyClicks(window.qubit_count, "201")
            QTest.keyClick(window.qubit_count, Qt.Key.Key_Return)
        self.assertEqual(warning.call_args.args[2], "Please don't ruin my memory :'( We can display up to 200 qubits.")
        self.assertEqual(window.session.qubits, 2)

        window.qubit_count.setValue(40)
        window.initial_state.lineEdit().selectAll()
        QTest.keyClicks(window.initial_state, "1" + "0" * 38 + "1")
        self.assertEqual(window.initial_state.value(), 2**39 + 1)

        with patch.object(QMessageBox, "warning") as warning, patch.object(QFileDialog, "exec") as choose:
            window.export_python_actions["Qiskit"].trigger()
        self.assertIn("at most 20 qubits", warning.call_args.args[2])
        choose.assert_not_called()
        source = ibm.run_script(window.session.circuit(window.initial_state.text()), None, 1)
        with self.assertRaisesRegex(ValueError, "at most 20 qubits"):
            exec(source, {})

        window.run_button.click()
        self.assertFalse(window.loading_screen.isVisible())
        self.assertTrue(window.result_summary.text().startswith(
            "We will respectfully decline your request of 40 qubits, it is too much for us right now"
        ))
        self.assertFalse(window.measure_button.isEnabled())

    def test_run_then_measure(self):
        """Run shows the loading screen, then the Bell pair can be measured."""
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
        """Closing during a run discards its unfinished results."""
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

    def test_seed_remains_readable_when_switching_themes(self):
        """Typing a seed in dark mode paints a dark field and preserves the seed on return to light mode."""
        window = self.window
        field = window.seed
        role = QPalette.ColorRole
        self.addCleanup(self.app.setPalette, self.app.palette())
        window.dark_mode_action.trigger()
        field.setFocus()
        QTest.keyClicks(field, "123")

        dark_image = field.grab().toImage()
        dark_background = dark_image.pixelColor(dark_image.width() - 12, dark_image.height() // 2)
        self.assertLess(dark_background.lightness(), 100)
        self.assertGreater(field.palette().color(role.Text).lightness(), 175)

        window.dark_mode_action.trigger()
        light_image = field.grab().toImage()
        light_background = light_image.pixelColor(light_image.width() - 12, light_image.height() // 2)
        self.assertGreater(light_background.lightness(), 175)
        self.assertLess(field.palette().color(role.Text).lightness(), 100)
        self.assertEqual(field.seed(), 123)

    def test_switch_theme_with_a_circuit_and_results_open(self):
        """Switch the editor and its drawings between themes while keeping the open circuit and result."""
        window = self.window
        self.drop_gate("H", 0, 0)
        self.click_wire_label(1)
        window.run_button.click()
        self.wait_for_editor()
        window.result_tabs.setCurrentWidget(window.bloch_sphere)
        view = window.circuit_view
        sphere = window.bloch_sphere.canvas.figure
        role = QPalette.ColorRole
        light_input = window.qubit_count.palette().color(role.Base)
        light_canvas = view.backgroundBrush().color()
        light_plot = sphere.get_facecolor()
        circuit = window.session.circuit(window.initial_state.text())
        result = window.session.result
        light_export = circuit_image(circuit)
        settings = next(action.menu() for action in window.menuBar().actions() if action.text() == "&Settings")
        dark_mode = next(action for action in settings.actions() if action.text() == "&Dark mode")
        self.addCleanup(self.app.setPalette, self.app.palette())
        self.assertFalse(dark_mode.isChecked())

        dark_mode.trigger()
        self.assertTrue(dark_mode.isChecked())
        self.assertLess(window.qubit_count.palette().color(role.Base).lightness(), light_input.lightness())
        self.assertLess(view.backgroundBrush().color().lightness(), light_canvas.lightness())
        self.assertLess(sphere.get_facecolor()[0], light_plot[0])
        self.assertEqual(window.session.circuit(window.initial_state.text()), circuit)
        self.assertIs(window.session.result, result)
        self.assertEqual(view.selected_wires, (1,))
        self.assertEqual(circuit_image(circuit), light_export)

        dark_mode.trigger()
        self.assertFalse(dark_mode.isChecked())
        self.assertEqual(window.qubit_count.palette().color(role.Base), light_input)
        self.assertEqual(view.backgroundBrush().color(), light_canvas)
        self.assertEqual(sphere.get_facecolor(), light_plot)


class TestMemoryLifetime(WindowTestCase):
    """Check that discarded simulation states and native Qt timers are released."""

    def test_replacing_and_clearing_results(self):
        """Rerunning keeps only the current and previous results, and clearing the circuit keeps both."""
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
        """Closing a busy window also destroys its run timer."""
        window = self.window
        window_destroyed = QSignalSpy(window.destroyed)
        timer_destroyed = QSignalSpy(window._run_timer.destroyed)
        window.run_button.click()
        self.assertTrue(window._run_timer.isActive())

        self.dispose_window()

        self.assertEqual(window_destroyed.count(), 1)
        self.assertEqual(timer_destroyed.count(), 1)
