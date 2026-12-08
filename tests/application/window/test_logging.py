"""Follow what the editor does in the Logging window: runs, measurements and the warnings it shows."""

import logging
import threading
from unittest.mock import patch

from PySide6.QtWidgets import QFileDialog, QMessageBox

from quantum_simulator.application.event_log import EVENT_LOG

from .case import WindowTestCase


class TestLogWindow(WindowTestCase):
    """Show the app's log records in the Logging window as they happen."""

    def setUp(self):
        super().setUp()
        # The app's main() attaches the log to the root logger. Here it listens to QuikQuak's records only.
        app_logger = logging.getLogger("quantum_simulator")
        self.addCleanup(app_logger.setLevel, app_logger.level)
        app_logger.setLevel(logging.DEBUG)
        app_logger.addHandler(EVENT_LOG)
        self.addCleanup(app_logger.removeHandler, EVENT_LOG)
        self.addCleanup(EVENT_LOG.records.clear)

    def test_log_window_lists_runs_and_warnings_with_tracebacks(self):
        """Logging > Show log adds a run and a measurement as they happen, shows a failed open with its traceback and filters by level."""
        window = self.window
        window.show_log_action.trigger()
        log_window = window._log_dialog
        self.assertTrue(log_window.isVisible())

        window.circuit_view.gate_dropped.emit("H", 0, 0)
        window.run_button.click()
        self.wait_for_editor()
        window.measure_button.click()
        text = log_window.view.toPlainText()
        self.assertIn("Run Untitled on QuikQuak: qubits=2 gates=1 mode=state p=0", text)
        self.assertIn("Run Untitled finished on QuikQuak", text)
        self.assertIn("Measured all wires in the computational basis", text)

        broken = self.data_directory / "broken.json"
        broken.write_text("{", encoding="utf-8")
        with (
            patch.object(QFileDialog, "getOpenFileName", return_value=(str(broken), "")),
            patch.object(QMessageBox, "warning") as warning,
        ):
            window.open_action.trigger()
        warning.assert_called_once()
        text = log_window.view.toPlainText()
        self.assertIn("WARNING  quantum_simulator.gui.window: Open circuit: broken.json is not valid JSON", text)
        self.assertIn("Traceback (most recent call last)", text)

        log_window.level.setCurrentText("Warning")
        text = log_window.view.toPlainText()
        self.assertNotIn("Measured", text)
        self.assertIn("Open circuit", text)

        log_window.clear_button.click()
        self.assertEqual(log_window.view.toPlainText(), "")
        self.assertEqual(len(EVENT_LOG.records), 0)

    def test_worker_message_queued_before_refilter_or_clear(self):
        """A queued worker message appears once after filtering and stays cleared after Clear."""
        self.window.show_log_action.trigger()
        dialog = self.window._log_dialog
        logger = logging.getLogger("quantum_simulator.test")
        def log_from_worker():
            worker = threading.Thread(target=logger.warning, args=("worker message",))
            worker.start()
            worker.join()

        log_from_worker()
        dialog.level.setCurrentText("Warning")
        self.app.processEvents()
        self.assertEqual(dialog.view.toPlainText().count("worker message"), 1)

        log_from_worker()
        dialog.clear_button.click()
        self.app.processEvents()
        self.assertEqual(dialog.view.toPlainText(), "")
