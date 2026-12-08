"""Collect log records, Python warnings and uncaught exceptions in memory for the Logging window."""

import logging
import sys
import threading
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

MAX_RECORDS = 5000
_FORMAT = "%(asctime)s  %(levelname)-8s %(name)s: %(message)s"
_TIME_FORMAT = "%H:%M:%S"

logger = logging.getLogger("quantum_simulator")


@dataclass(frozen=True)
class LogEntry:
    """A formatted message and its position in the process log."""

    number: int
    level: int
    text: str


class LogBuffer(logging.Handler):
    """Keep the most recent records, oldest first. Listeners are called on the thread that logged each record."""

    def __init__(self, capacity: int = MAX_RECORDS):
        super().__init__(logging.DEBUG)
        self.records: deque[LogEntry] = deque(maxlen=capacity)
        self.listeners: list[Callable[[LogEntry], None]] = []
        self._number = 0
        self.setFormatter(logging.Formatter(_FORMAT, _TIME_FORMAT))

    def emit(self, record: logging.LogRecord) -> None:
        # Keep the traceback text without keeping its stack frames and simulation arrays alive.
        self._number += 1
        entry = LogEntry(self._number, record.levelno, self.format(record))
        self.records.append(entry)
        for listener in list(self.listeners):
            # A failing listener must not raise into the code that logged, as for any logging handler.
            try:
                listener(entry)
            except Exception:
                self.handleError(record)

    def snapshot(self, minimum_level: int) -> tuple[int, str]:
        """Return the last record number and matching text from the same instant."""
        with self.lock:
            return self._number, "\n".join(entry.text for entry in self.records if entry.level >= minimum_level)

    def text(self, minimum_level: int = logging.DEBUG) -> str:
        return self.snapshot(minimum_level)[1]

    def clear(self) -> None:
        with self.lock:
            self.records.clear()


# One log per process, so every window and worker thread writes to the same place.
EVENT_LOG = LogBuffer()


def start_event_log() -> None:
    """Collect QuikQuak's records from DEBUG and other libraries' from INFO, plus warnings and uncaught exceptions.

    Warnings and errors still reach the console. Calling it again changes nothing.
    """
    root = logging.getLogger()
    if EVENT_LOG in root.handlers:
        return
    root.setLevel(logging.INFO)
    logger.setLevel(logging.DEBUG)
    root.addHandler(EVENT_LOG)
    console = logging.StreamHandler()
    console.setLevel(logging.WARNING)
    root.addHandler(console)
    logging.captureWarnings(True)

    previous_hook = sys.excepthook

    def log_uncaught(exception_type, exception, traceback):
        logger.critical("Uncaught exception", exc_info=(exception_type, exception, traceback))
        # The console handler has printed the traceback. Pass it on only to a hook another tool installed.
        if previous_hook is not sys.__excepthook__:
            previous_hook(exception_type, exception, traceback)

    def log_uncaught_in_thread(arguments: threading.ExceptHookArgs) -> None:
        exc_info = (arguments.exc_type, arguments.exc_value, arguments.exc_traceback)
        logger.critical("Uncaught exception in thread %s", arguments.thread.name, exc_info=exc_info)

    sys.excepthook = log_uncaught
    threading.excepthook = log_uncaught_in_thread
