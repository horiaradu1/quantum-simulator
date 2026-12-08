"""Display the circuit output for each computational-basis input."""

from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..application.circuit_run import run_basis_inputs
from ..circuits.circuit import Circuit
from ..quantum.state import QuantumState
from ..simulation.settings import RunSettings, with_drawn_seed
from ..simulation.simulators import Simulator
from .outcomes_table import amplitude_text, probability_text

MAX_BASIS_TABLE_QUBITS = 8


class BasisInputsDialog(QDialog):
    """Run one input at a time and show the completed columns as they arrive."""

    def __init__(self, circuit: Circuit, settings: RunSettings, simulator: Simulator, parent=None):
        if circuit.qubits > MAX_BASIS_TABLE_QUBITS:
            raise ValueError(f"The basis-input table supports up to {MAX_BASIS_TABLE_QUBITS} qubits.")
        super().__init__(parent)
        self.setWindowTitle("Run all basis inputs")
        self.resize(700, 410)

        mode = "Density matrix" if settings.density else "State vector"
        context = f"{simulator.name}  |  {mode}  |  Noise p = {settings.p:g}"
        if settings.p and not settings.density:
            settings = with_drawn_seed(settings)
            context += f"  |  Same noise trajectory for each input (seed {settings.seed})"
        self.view = QComboBox()
        self.view.addItem("Probability")
        if not settings.density:
            self.view.addItem("Amplitude")
        view_label = QLabel("&Show")
        view_label.setBuddy(self.view)
        controls = QHBoxLayout()
        controls.addWidget(view_label)
        controls.addWidget(self.view)
        controls.addStretch()

        count = 2**circuit.qubits
        labels = [format(index, f"0{circuit.qubits}b") for index in range(count)]
        self.table = QTableWidget(count, count)
        self.table.setHorizontalHeaderLabels([f"In {bits}" for bits in labels])
        self.table.setVerticalHeaderLabels([f"Out {bits}" for bits in labels])
        self.table.setAccessibleName("Computational-basis outputs by input")
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        cell_width = self.table.fontMetrics().horizontalAdvance("-0.7071+0.7071i") + 16
        self.table.horizontalHeader().setDefaultSectionSize(cell_width)
        self.status = QLabel(f"Running input 1 of {count}…")
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(context))
        layout.addLayout(controls)
        layout.addWidget(self.table, stretch=1)
        layout.addWidget(self.status)
        layout.addWidget(buttons)

        self._probabilities = []
        self._amplitudes = []
        self.view.currentIndexChanged.connect(self._refresh_table)
        self._runs = run_basis_inputs(circuit, settings, simulator)
        self._worker = ThreadPoolExecutor(max_workers=1)
        self._task = self._worker.submit(next, self._runs)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._receive_column)
        self._timer.start(15)

    @property
    def busy(self) -> bool:
        return self._timer.isActive()

    def done(self, result: int) -> None:
        self._timer.stop()
        self._worker.shutdown(wait=False, cancel_futures=True)
        super().done(result)

    def _receive_column(self) -> None:
        if not self._task.done():
            return
        column = len(self._probabilities)
        try:
            state = self._task.result()
        except Exception as error:
            self._timer.stop()
            label = self.table.horizontalHeaderItem(column).text()
            self.status.setText(f"{label} failed. {error}")
            return
        self._probabilities.append(state.probabilities)
        if isinstance(state, QuantumState):
            self._amplitudes.append(state.amplitudes)
        self._show_column(column)
        count = self.table.columnCount()
        if column + 1 == count:
            self._timer.stop()
            self.status.setText(f"Completed all {count} inputs.")
        else:
            self.status.setText(f"Running input {column + 2} of {count}…")
            self._task = self._worker.submit(next, self._runs)

    def _refresh_table(self) -> None:
        for column in range(len(self._probabilities)):
            self._show_column(column)

    def _show_column(self, column: int) -> None:
        show_amplitude = self.view.currentIndex() == 1
        for row, probability in enumerate(self._probabilities[column]):
            if show_amplitude:
                text = amplitude_text(self._amplitudes[column][row])
            else:
                text = probability_text(probability)
            item = QTableWidgetItem(text)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if probability == 0:
                item.setForeground(self.palette().brush(QPalette.ColorRole.PlaceholderText))
            self.table.setItem(row, column, item)
