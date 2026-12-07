"""Check the main window layout, run lifecycle and recovery."""

import gc
import weakref
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QFileDialog, QMessageBox

from quantum_simulator import QuantumState
from quantum_simulator.integrations.hardware import ibm

from .case import WindowTestCase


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

        with patch.object(QMessageBox, "warning") as warning, patch.object(QFileDialog, "exec") as choose:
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
