"""Pieces the network dialogs share: a background worker for requests, and the hardware counts table."""

import logging
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor

from PySide6.QtCore import QObject, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
)

logger = logging.getLogger(__name__)

_CHECK_INTERVAL_MS = 50


class RequestRunner:
    """Run one request at a time on a worker thread, then hand its result to the GUI thread.

    A timer checks for the result, so the dialog stays responsive while a request waits on the network.
    """

    def __init__(
        self, parent: QObject, service: str, show_status: Callable[[str], None], on_change: Callable[[], None]
    ):
        self._service = service
        self._show_status = show_status
        self._on_change = on_change
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix=service)
        self._task: Future | None = None
        self._name = ""
        self._show_result: Callable = lambda result: None
        self._timer = QTimer(parent)
        self._timer.setInterval(_CHECK_INTERVAL_MS)
        self._timer.timeout.connect(self._finish)

    @property
    def busy(self) -> bool:
        """Whether a request is still running."""
        return self._task is not None

    def start(self, name: str, request: Callable, show_result: Callable) -> None:
        """Run the request on the worker, then pass its result to show_result. A failure becomes the status."""
        self._name = name
        self._show_result = show_result
        self._task = self._worker.submit(request)
        self._show_status(f"{name}...")
        self._on_change()
        self._timer.start()

    def stop(self) -> None:
        """Drop a running request without waiting for it."""
        self._timer.stop()
        self._worker.shutdown(wait=False, cancel_futures=True)

    def _finish(self) -> None:
        if not self._task.done():
            return
        self._timer.stop()
        task, self._task = self._task, None
        try:
            result = task.result()
        except Exception as error:
            logger.warning("%s: %s failed", self._service, self._name, exc_info=error)
            self._show_status(f"{self._name} failed: {error}")
        else:
            logger.info("%s: %s finished", self._service, self._name)
            self._show_result(result)
        self._on_change()


def counts_table() -> QTableWidget:
    """An empty read-only table of outcomes, counts and shares."""
    table = QTableWidget(0, 3)
    table.setHorizontalHeaderLabels(["Outcome (bit 0 left)", "Count", "Share of shots"])
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.verticalHeader().hide()
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    return table


def show_counts(table: QTableWidget, counts: dict[str, int] | None) -> None:
    """List the outcomes from most to least frequent, or clear the table when there are no counts."""
    ordered = sorted((counts or {}).items(), key=lambda item: (-item[1], item[0]))
    total = sum(count for _, count in ordered)
    table.setRowCount(len(ordered))
    for row, (outcome, count) in enumerate(ordered):
        table.setItem(row, 0, QTableWidgetItem(outcome))
        table.setItem(row, 1, QTableWidgetItem(str(count)))
        table.setItem(row, 2, QTableWidgetItem(f"{count / total:.2%}"))
