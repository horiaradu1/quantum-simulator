"""Dialogs for inspecting a small density matrix and comparing two results by fidelity."""

from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from threading import Event

from PySide6.QtCore import QSignalBlocker, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..application.circuit_run import run_circuit_file
from ..application.result_history import ResultHistory, ResultSnapshot
from ..config import LIMITS
from ..quantum import SimulatedState
from ..quantum.fidelity import fidelity
from ..quantum.purity import purity
from .result_labels import describe_result

MAX_MATRIX_VIEW_QUBITS = min(LIMITS.max_matrix_view_qubits, LIMITS.max_density_qubits)
_ZERO_TOLERANCE = 1e-12
_IMPORT = "import"
_TASK_CHECK_INTERVAL_MS = 15


def _entry_text(entry: complex) -> str:
    """Write a matrix entry briefly, such as 0.25, -0.5i or 0.5+0.5i. Rounding leftovers and -0 show as 0."""
    real = 0.0 if abs(entry.real) < _ZERO_TOLERANCE else entry.real
    imaginary = 0.0 if abs(entry.imag) < _ZERO_TOLERANCE else entry.imag
    if imaginary == 0:
        return f"{real:.5g}"
    if real == 0:
        return f"{imaginary:.5g}i"
    return f"{real:.5g}{imaginary:+.5g}i"


class MatrixViewer(QDialog):
    """Display complex density entries and the purity of the register, or of the checked qubits with the rest traced out.

    The cell in row <i| and column |j> is <i|rho|j>. Reduced rows and columns follow the order of the checked qubits.
    """

    def __init__(self, state, parent):
        if state.n_qubits > MAX_MATRIX_VIEW_QUBITS:
            raise ValueError(f"The matrix viewer supports up to {MAX_MATRIX_VIEW_QUBITS} qubits.")
        super().__init__(parent)
        self.setWindowTitle("Density matrix")
        self.qubit_boxes: list[QCheckBox] = []
        self._boxes_layout = QHBoxLayout()
        self._boxes_layout.addStretch()
        self.table = QTableWidget(self)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.purity_label = QLabel()
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Qubits to show (the unchecked ones are traced out):"))
        layout.addLayout(self._boxes_layout)
        layout.addWidget(self.table)
        layout.addWidget(self.purity_label)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.resize(500, 340)
        self.set_state(state)

    def set_state(self, state: SimulatedState):
        """Refresh all entries for the paused register, keeping the chosen qubits."""
        self._state = state
        if len(self.qubit_boxes) != state.n_qubits:
            self._rebuild_qubit_boxes(state.n_qubits)
        self._show_matrix()

    def chosen_qubits(self) -> list[int]:
        """The checked qubits, in wire order."""
        return [wire for wire, box in enumerate(self.qubit_boxes) if box.isChecked()]

    def _rebuild_qubit_boxes(self, n_qubits):
        for box in self.qubit_boxes:
            self._boxes_layout.removeWidget(box)
            box.deleteLater()
        self.qubit_boxes = []
        for wire in range(n_qubits):
            box = QCheckBox(f"q{wire}")
            box.setChecked(True)
            box.toggled.connect(self._show_matrix)
            self._boxes_layout.insertWidget(wire, box)
            self.qubit_boxes.append(box)

    def _show_matrix(self, _checked: bool = True):
        state = self._state
        table = self.table
        chosen = self.chosen_qubits()
        if not chosen:
            self.setWindowTitle("Density matrix")
            table.setRowCount(0)
            table.setColumnCount(0)
            self.purity_label.setText("Choose at least one qubit.")
            return
        everything = len(chosen) == state.n_qubits
        names = " ".join(f"q{wire}" for wire in chosen)
        self.setWindowTitle("Density matrix" if everything else f"Reduced density matrix of {names}")
        matrix = state.density_matrix() if everything else state.density_matrix(*chosen)
        self.purity_label.setText(f"Purity Tr(rho^2) = {purity(matrix):.4f}")
        table.setRowCount(len(matrix))
        table.setColumnCount(len(matrix))
        labels = [format(i, f"0{len(chosen)}b") for i in range(len(matrix))]
        table.setVerticalHeaderLabels([f"<{label}|" for label in labels])
        table.setHorizontalHeaderLabels([f"|{label}>" for label in labels])
        for i, row in enumerate(matrix):
            for j, entry in enumerate(row):
                item = QTableWidgetItem(_entry_text(entry))
                item.setToolTip(f"<{labels[i]}|rho|{labels[j]}>")
                table.setItem(i, j, item)


def _qubit_count(snapshot: ResultSnapshot) -> str:
    qubits = snapshot.state.n_qubits
    return f"{qubits} {'qubit' if qubits == 1 else 'qubits'}"


@dataclass
class ComparisonSide:
    """One side of a comparison: its source picker, the chosen source's description, and that source's index."""

    picker: QComboBox
    description: QLabel
    source: int | None = None


class CompareStatesDialog(QDialog):
    """Compare editor results and imported circuits by fidelity on a worker thread.
    Each imported circuit runs once and its result is available on either side until the dialog closes.
    """

    def __init__(self, history: ResultHistory, last_run: bool, import_folder: str, parent: QWidget | None = None):
        """last_run labels the current result Last run, because the editor has changed since it ran."""
        super().__init__(parent)
        self.setWindowTitle("Compare states")
        self.setMinimumWidth(560)
        self._import_folder = import_folder
        self._sources: list[tuple[str, ResultSnapshot]] = []
        current = previous = None
        if history.current is not None:
            current = len(self._sources)
            self._sources.append(("Last run" if last_run else "Current result", history.current))
        if history.previous is not None:
            previous = len(self._sources)
            self._sources.append(("Previous result", history.previous))

        self._closing = Event()
        self._worker = ThreadPoolExecutor(max_workers=1)
        self._tasks: list[tuple[Future, Callable[[Future], None]]] = []
        self._task_timer = QTimer(self)
        self._task_timer.setInterval(_TASK_CHECK_INTERVAL_MS)
        self._task_timer.timeout.connect(self._finish_done_tasks)
        self._comparison_number = 0
        self._comparison: Future | None = None

        layout = QGridLayout(self)
        layout.setHorizontalSpacing(14)
        layout.setVerticalSpacing(10)
        layout.setColumnStretch(2, 1)
        self.sides = (self._add_side(layout, 0, "&A"), self._add_side(layout, 1, "&B"))

        fidelity_title = QLabel("Fidelity")
        self.fidelity_value = QLabel("-")
        font = self.fidelity_value.font()
        font.setPointSize(font.pointSize() + 3)
        font.setBold(True)
        self.fidelity_value.setFont(font)
        layout.addWidget(fidelity_title, 2, 0, 1, 2)
        layout.addWidget(self.fidelity_value, 2, 2)
        self.status = QLabel()
        self.status.setObjectName("hint")
        self.status.setWordWrap(True)
        layout.addWidget(self.status, 3, 0, 1, 3)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons, 4, 0, 1, 3)

        # Previous against current when both exist. After the first run, the other side waits for an import.
        first, second = self.sides
        self._choose(first, previous)
        self._choose(second, current)
        self._compare()

    @property
    def busy(self) -> bool:
        """Whether an import or a fidelity calculation is still running."""
        return bool(self._tasks)

    def snapshot(self, side: ComparisonSide) -> ResultSnapshot | None:
        """The result a side shows, or None before one is chosen."""
        return None if side.source is None else self._sources[side.source][1]

    def done(self, result: int) -> None:
        """Stop an import between gates, drop unfinished work, and release the imported states."""
        self._closing.set()
        self._task_timer.stop()
        self._tasks.clear()
        self._worker.shutdown(wait=False, cancel_futures=True)
        self._sources.clear()
        super().done(result)

    def _add_side(self, layout: QGridLayout, row: int, title_text: str) -> ComparisonSide:
        picker = QComboBox()
        picker.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        picker.setPlaceholderText("Choose a source")
        for index, (label, _) in enumerate(self._sources):
            picker.addItem(label, index)
        picker.addItem("Import circuit...", _IMPORT)
        title = QLabel(title_text)
        title.setBuddy(picker)
        description = QLabel()
        description.setObjectName("hint")
        description.setWordWrap(True)
        layout.addWidget(title, row, 0)
        layout.addWidget(picker, row, 1)
        layout.addWidget(description, row, 2)

        side = ComparisonSide(picker, description)
        picker.currentIndexChanged.connect(partial(self._pick, side))
        return side

    def _add_import(self, snapshot: ResultSnapshot) -> int:
        """Offer an imported result on both sides, before Import circuit..., and return its index."""
        label = f"Imported {snapshot.name}"
        taken = {existing for existing, _ in self._sources}
        unique_label, number = label, 2
        while unique_label in taken:
            unique_label = f"{label} ({number})"
            number += 1
        index = len(self._sources)
        self._sources.append((unique_label, snapshot))
        for side in self.sides:
            with QSignalBlocker(side.picker):
                side.picker.insertItem(index, unique_label, index)
        return index

    def _choose(self, side: ComparisonSide, source: int | None) -> None:
        """Show a source on a side without treating it as the user's pick. None shows the placeholder."""
        side.source = source
        with QSignalBlocker(side.picker):
            side.picker.setCurrentIndex(-1 if source is None else side.picker.findData(source))
        side.description.setText("" if source is None else describe_result(self._sources[source][1]))

    def _pick(self, side: ComparisonSide, index: int) -> None:
        choice = side.picker.itemData(index)
        if choice == _IMPORT:
            self._import_into(side)
            return
        self._choose(side, choice)
        self._compare()

    def _import_into(self, side: ComparisonSide) -> None:
        # The side keeps its source until the import succeeds, so a cancel or a failure changes nothing.
        self._choose(side, side.source)
        path, _ = QFileDialog.getOpenFileName(self, "Import circuit", self._import_folder, "Circuit files (*.json)")
        if not path:
            return
        path = Path(path)
        for each_side in self.sides:
            each_side.picker.setEnabled(False)
        side.description.setText(f"Running {path.name}...")
        self._start(run_circuit_file, path, self._closing.is_set, then=partial(self._finish_import, side, path))

    def _finish_import(self, side: ComparisonSide, path: Path, task: Future) -> None:
        for each_side in self.sides:
            each_side.picker.setEnabled(True)
        try:
            snapshot = task.result()
        except ValueError as error:
            self._choose(side, side.source)
            self.status.setText(f"Could not import {path.name}: {error}")
            return
        self._choose(side, self._add_import(snapshot))
        self._compare()

    def _compare(self) -> None:
        """Compute the fidelity of the two chosen results, or explain why they cannot be compared."""
        self._comparison_number += 1
        self._drop_waiting_comparison()
        first, second = (self.snapshot(side) for side in self.sides)
        if first is None or second is None:
            self._show_comparison("-", "Choose a result or import a circuit for each side.")
            return
        if first.state.n_qubits != second.state.n_qubits:
            self._show_comparison(
                "-", f"A has {_qubit_count(first)} and B has {_qubit_count(second)}. "
                "Fidelity compares registers of the same width.",
            )
            return
        self.fidelity_value.setText("...")
        self.status.setText("Comparing...")
        then = partial(self._finish_comparison, self._comparison_number)
        self._comparison = self._start(fidelity, first.state, second.state, then=then)

    def _drop_waiting_comparison(self) -> None:
        """Cancel the previous comparison if it has not started, so the newest choice runs next.

        A comparison already running finishes, and its answer is ignored.
        """
        if self._comparison is not None and self._comparison.cancel():
            self._tasks = [task for task in self._tasks if task[0] is not self._comparison]
        self._comparison = None

    def _finish_comparison(self, comparison_number: int, task: Future) -> None:
        if comparison_number != self._comparison_number:
            return
        try:
            value = task.result()
        except ValueError as error:
            self._show_comparison("-", str(error))
            return
        self._show_comparison(f"{value:.4f}", "")

    def _show_comparison(self, value: str, explanation: str) -> None:
        self.fidelity_value.setText(value)
        self.status.setText(explanation)

    def _start(self, work: Callable, *arguments, then: Callable[[Future], None]) -> Future:
        """Run the computation on a worker and invoke its completion callback on the Qt thread."""
        task = self._worker.submit(work, *arguments)
        self._tasks.append((task, then))
        self._task_timer.start()
        return task

    def _finish_done_tasks(self) -> None:
        for task in [task for task in self._tasks if task[0].done()]:
            self._tasks.remove(task)
            future, then = task
            then(future)
        if not self._tasks:
            self._task_timer.stop()
