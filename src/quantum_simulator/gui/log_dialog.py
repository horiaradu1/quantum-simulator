"""Show the event log: what the app did, the warnings it showed and exceptions with their tracebacks."""

import logging
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..application.event_log import EVENT_LOG, LogBuffer, LogEntry

_LEVELS = {
    "Debug": logging.DEBUG,
    "Info": logging.INFO,
    "Warning": logging.WARNING,
    "Error": logging.ERROR,
}
# Tracebacks take several lines per record, so the view keeps more lines than the log keeps records.
_MAX_LINES = 50_000


class LogDialog(QDialog):
    """List the log's records at or above the chosen level, adding new ones as they arrive."""

    # Records can come from worker threads. A signal delivers them to the view on the GUI thread.
    record_logged = Signal(object)

    def __init__(self, log: LogBuffer = EVENT_LOG, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Log")
        self.resize(960, 520)
        self._log = log

        self.level = QComboBox()
        self.level.addItems(_LEVELS)
        self.level.setCurrentText("Info")
        self.level.currentTextChanged.connect(self._show_records)
        level_label = QLabel("&Level")
        level_label.setBuddy(self.level)
        self.clear_button = QPushButton("&Clear")
        self.clear_button.clicked.connect(self._clear)
        self.save_button = QPushButton("&Save...")
        self.save_button.clicked.connect(self._save)
        controls = QHBoxLayout()
        controls.addWidget(level_label)
        controls.addWidget(self.level)
        controls.addStretch()
        controls.addWidget(self.clear_button)
        controls.addWidget(self.save_button)

        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.view.setMaximumBlockCount(_MAX_LINES)
        self.view.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))

        layout = QVBoxLayout(self)
        layout.addLayout(controls)
        layout.addWidget(self.view)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        listener = self.record_logged.emit
        self.record_logged.connect(self._append)
        log.listeners.append(listener)
        # Closing the main window deletes this one without hiding it, so stop listening on destruction.
        self.destroyed.connect(lambda: log.listeners.remove(listener))
        self._show_records()

    def _minimum_level(self) -> int:
        return _LEVELS[self.level.currentText()]

    def _show_records(self) -> None:
        self._last_record, text = self._log.snapshot(self._minimum_level())
        self.view.setPlainText(text)
        self.view.verticalScrollBar().setValue(self.view.verticalScrollBar().maximum())

    def _append(self, entry: LogEntry) -> None:
        # A filter change or Clear can reach the view before a worker's queued signal.
        if entry.number <= self._last_record:
            return
        if entry.number > self._last_record + 1:
            self._show_records()
            return
        self._last_record = entry.number
        if entry.level >= self._minimum_level():
            self.view.appendPlainText(entry.text)

    def _clear(self) -> None:
        self._log.clear()
        self._show_records()

    def _save(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save log", "quikquak.log", "Log files (*.log *.txt)")
        if not path:
            return
        try:
            Path(path).write_text(self._log.text(self._minimum_level()) + "\n", encoding="utf-8")
        except OSError as error:
            QMessageBox.warning(self, "Save log", f"Could not save {Path(path).name}: {error.strerror or error}.")
