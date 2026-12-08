"""Check that the event log collects records, Python warnings and uncaught exceptions with their tracebacks."""

import io
import logging
import sys
import threading
import unittest
import warnings
from contextlib import redirect_stderr
from unittest.mock import patch

from quantum_simulator.application.event_log import EVENT_LOG, start_event_log


class TestEventLog(unittest.TestCase):
    """start_event_log sends every record and uncaught exception to the in-memory log."""

    def setUp(self):
        root = logging.getLogger()
        app_logger = logging.getLogger("quantum_simulator")
        self.addCleanup(setattr, root, "handlers", list(root.handlers))
        self.addCleanup(root.setLevel, root.level)
        self.addCleanup(app_logger.setLevel, app_logger.level)
        self.addCleanup(logging.captureWarnings, False)
        self.addCleanup(EVENT_LOG.records.clear)
        for hook in (
            patch.object(sys, "excepthook", sys.__excepthook__),
            patch.object(threading, "excepthook", threading.__excepthook__),
        ):
            hook.start()
            self.addCleanup(hook.stop)
        # The console handler copies warnings and errors to stderr, which the test keeps out of its output.
        console = redirect_stderr(io.StringIO())
        console.__enter__()
        self.addCleanup(console.__exit__, None, None, None)

    def test_records_warnings_and_uncaught_exceptions_reach_the_log(self):
        """App records from DEBUG, Python warnings and uncaught exceptions on any thread are kept with tracebacks."""
        start_event_log()
        logging.getLogger("quantum_simulator.test").debug("debug detail")
        with warnings.catch_warnings():
            warnings.simplefilter("always")
            warnings.warn("old option")
        try:
            raise ValueError("main thread failure")
        except ValueError:
            sys.excepthook(*sys.exc_info())
        worker = threading.Thread(target=lambda: 1 / 0, name="worker")
        worker.start()
        worker.join()

        text = EVENT_LOG.text()
        self.assertIn("DEBUG    quantum_simulator.test: debug detail", text)
        self.assertIn("UserWarning: old option", text)
        self.assertIn("Uncaught exception\nTraceback", text)
        self.assertIn("ValueError: main thread failure", text)
        self.assertIn("Uncaught exception in thread worker\nTraceback", text)
        self.assertIn("ZeroDivisionError", text)
        self.assertNotIn("debug detail", EVENT_LOG.text(logging.WARNING))


if __name__ == "__main__":
    unittest.main()
