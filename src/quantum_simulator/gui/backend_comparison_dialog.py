"""Show the final state every simulator returns for a circuit, beside QuikQuak's, and whether each matches."""

from concurrent.futures import ThreadPoolExecutor
from queue import Empty, SimpleQueue
from threading import Event

import numpy as np
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..application.backend_comparison import BackendResult, Status, compare_backends
from ..circuits.circuit import Circuit
from ..circuits.gate_catalog import format_angle
from ..simulation.settings import RunSettings
from ..simulation.simulators import SIMULATORS
from .outcomes_table import amplitude_text, probability_text

_MAX_OUTCOME_ROWS = 256
_SHOWN_PROBABILITY = 1e-24
_PHASE_TOLERANCE = 1e-9
_CHECK_INTERVAL_MS = 50
_STATE_VECTOR_HINT = "Amplitudes use q0 as the leftmost bit. A global phase difference still counts as a match."
_DENSITY_HINT = "Columns show probabilities. Matches means the full state agrees with QuikQuak's density matrix."


def _result_text(result: BackendResult) -> str:
    if result.status is Status.MATCHES and result.global_phase is not None:
        if abs(result.global_phase) > _PHASE_TOLERANCE:
            return f"Matches, global phase {format_angle(result.global_phase)}"
    if result.status is Status.DIFFERS:
        return f"Differs, fidelity {result.fidelity:.4f}"
    return result.status.value


class BackendComparisonDialog(QDialog):
    """Run the captured circuit on a worker and display each backend's result."""

    def __init__(self, circuit: Circuit, settings: RunSettings, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Compare backends")
        self.resize(1000, 420)
        self._qubits = circuit.qubits
        self._density = settings.density
        self.results: list[BackendResult] = []
        self._new_results: SimpleQueue[BackendResult] = SimpleQueue()
        self._stop = Event()

        mode = "Density matrix" if settings.density else "State vector"
        wires = "qubit" if circuit.qubits == 1 else "qubits"
        context = QLabel(f"{circuit.qubits} {wires}  |  {mode}  |  Noise p = {settings.p:g}")
        self.table = QTableWidget(0, 1 + len(SIMULATORS))
        self.table.setHorizontalHeaderLabels(["0/1 basis state", *(simulator.name for simulator in SIMULATORS)])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.status = QLabel()
        self.status.setWordWrap(True)
        hint = QLabel(_DENSITY_HINT if settings.density else _STATE_VECTOR_HINT)
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(context)
        layout.addWidget(self.table, stretch=1)
        layout.addWidget(self.status)
        layout.addWidget(hint)
        layout.addWidget(buttons)

        self._worker = ThreadPoolExecutor(max_workers=1)
        self._task = self._worker.submit(self._compare, circuit, settings)
        self._timer = QTimer(self)
        self._timer.setInterval(_CHECK_INTERVAL_MS)
        self._timer.timeout.connect(self._show_new_results)
        self._timer.start()
        self._show_table()

    @property
    def busy(self) -> bool:
        """Whether simulators are still running."""
        return self._task is not None

    def done(self, result: int) -> None:
        """Stop the comparison after the running simulator and drop the results still to come."""
        self._stop.set()
        self._timer.stop()
        self._worker.shutdown(wait=False, cancel_futures=True)
        super().done(result)

    def _compare(self, circuit: Circuit, settings: RunSettings) -> None:
        for result in compare_backends(circuit, settings):
            if self._stop.is_set():
                return
            self._new_results.put(result)

    def _show_new_results(self) -> None:
        # Checked before reading the queue, so a finished task has already queued every result.
        finished = self._task.done()
        previous_count = len(self.results)
        while True:
            try:
                self.results.append(self._new_results.get_nowait())
            except Empty:
                break
        if not finished:
            if len(self.results) != previous_count:
                self._show_table()
            return
        self._timer.stop()
        error = self._task.exception()
        self._task = None
        self._show_table()
        if error is not None:
            self.status.setText(f"The comparison stopped. {type(error).__name__}: {error}")

    def _show_table(self) -> None:
        """Fill the Result row and one row per outcome that any simulator gives."""
        states = [result.state for result in self.results if result.state is not None]
        outcomes = []
        if states:
            possible = np.any([state.probabilities_of() > _SHOWN_PROBABILITY for state in states], axis=0)
            outcomes = np.flatnonzero(possible)
        shown_outcomes = outcomes[:_MAX_OUTCOME_ROWS]
        self.table.setRowCount(1 + len(shown_outcomes))
        self._set_cell(0, 0, "Result")
        for row, outcome in enumerate(shown_outcomes, start=1):
            self._set_cell(row, 0, format(outcome, f"0{self._qubits}b"))

        by_simulator = {result.simulator: result for result in self.results}
        for column, simulator in enumerate(SIMULATORS, start=1):
            result = by_simulator.get(simulator)
            if result is None:
                waiting = "Running" if column == len(self.results) + 1 and self.busy else "Waiting"
                self._set_cell(0, column, waiting if self.busy else "Not run")
            else:
                self._set_cell(0, column, _result_text(result), result.reason)
            values = self._column_values(result, shown_outcomes)
            for row, value in enumerate(values, start=1):
                self._set_cell(row, column, value)
        self.status.setText(self._status_text(len(outcomes)))

    def _column_values(self, result: BackendResult | None, outcomes) -> list[str]:
        if result is None or result.state is None:
            return ["-"] * len(outcomes)
        if self._density:
            probabilities = result.state.probabilities_of()
            return [probability_text(probabilities[outcome]) for outcome in outcomes]
        amplitudes = result.state.amplitudes
        return [amplitude_text(amplitudes[outcome]) for outcome in outcomes]

    def _status_text(self, outcome_count: int) -> str:
        if self.busy:
            return "Running each simulator in turn..."
        statuses = [result.status for result in self.results]
        if statuses == [Status.FAILED]:
            return f"QuikQuak could not run the circuit. {self.results[0].reason}"
        matching = statuses.count(Status.MATCHES)
        compared = matching + statuses.count(Status.DIFFERS)
        lines = [f"{matching} of {compared} simulators match QuikQuak." if compared else "No simulator could be compared."]
        reasons: dict[tuple[str, str], list[str]] = {}
        for result in self.results:
            if result.reason:
                reasons.setdefault((result.status.value, result.reason), []).append(result.simulator.name)
        lines += [f"{status} {', '.join(names)}: {reason}" for (status, reason), names in reasons.items()]
        if outcome_count > _MAX_OUTCOME_ROWS:
            lines.append(f"Showing the first {_MAX_OUTCOME_ROWS} of {outcome_count} outcomes.")
        return "\n".join(lines)

    def _set_cell(self, row: int, column: int, text: str, tooltip: str = "") -> None:
        item = QTableWidgetItem(text)
        item.setToolTip(tooltip or text)
        self.table.setItem(row, column, item)
