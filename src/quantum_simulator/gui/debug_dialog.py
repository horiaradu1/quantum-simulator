"""Inspect a captured circuit at column boundaries in a separate window."""

from collections.abc import Iterator
from time import perf_counter

from PySide6.QtCore import QSignalBlocker, Qt, QTimer
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
)

from ..application.debugger import DebugSession
from .bloch_sphere import BlochSphere
from .circuit_view import CircuitView
from .outcomes_table import OutcomesTable
from .result_labels import wire_result_labels
from .result_tools import MAX_MATRIX_VIEW_QUBITS, MatrixViewer


class DebugDialog(QDialog):
    """Navigate an independent seeded run and keep its inspectors on the selected step."""

    def __init__(self, session: DebugSession, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Circuit debugger")
        self.resize(920, 680)
        self.session = session
        self.matrix = None
        self._work = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._advance)
        circuit = session.circuit
        layout = QVBoxLayout(self)
        controls = QHBoxLayout()
        self.back = QPushButton("Back")
        self.forward = QPushButton("Next")
        self.replay = QPushButton("Restart")
        self.matrix_button = QPushButton("Density matrix")
        for button in (self.back, self.forward, self.replay, self.matrix_button):
            controls.addWidget(button)
        self.back.clicked.connect(lambda: self.navigate(session.step - 1))
        self.forward.clicked.connect(lambda: self.navigate(session.step + 1))
        self.replay.clicked.connect(lambda: self.navigate(0))
        self.matrix_button.clicked.connect(self._open_matrix)
        controls.addStretch()
        self.status = QLabel()
        controls.addWidget(self.status)
        layout.addLayout(controls)

        self.view = CircuitView(library=circuit.gate_library(), editable=False)
        self.view.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        self.view.render_circuit(n_qubits=circuit.qubits, gates=circuit.gates, column_count=circuit.column_count)
        self.view.set_initial_state(circuit.initial_bits, circuit.initial_superpositions)
        layout.addWidget(self.view, 1)

        self.timeline = QListWidget()
        self.timeline.addItem("0 - Initial state")
        for gates in session.columns:
            operations = []
            for gate in gates:
                wires = ", ".join(f"q{wire}" for wire in gate.wires)
                operations.append(f"{gate.name} ({wires})")
            self.timeline.addItem(f"Column {gates[0].step + 1} - {', '.join(operations)}")
        self.timeline.currentRowChanged.connect(self.navigate)
        self.table = OutcomesTable()
        self.bloch = BlochSphere()
        tabs = QTabWidget()
        tabs.addTab(self.table, "Outcomes")
        tabs.addTab(self.bloch, "Bloch sphere")
        split = QSplitter()
        split.addWidget(self.timeline)
        split.addWidget(tabs)
        split.setStretchFactor(1, 2)
        layout.addWidget(split, 2)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.navigate(0)

    def navigate(self, step: int):
        if self._work is not None or not 0 <= step <= len(self.session.columns):
            return
        self.timeline.setEnabled(False)
        for button in (self.back, self.forward, self.replay, self.matrix_button):
            button.setEnabled(False)
        self.status.setText(f"Loading step {step}...")
        self._work = self._show_step(step)
        self._advance()

    def _show_step(self, step: int) -> Iterator[None]:
        session = self.session
        yield from session.seek(step)
        self.view.highlight_column(session.current_column)
        self.view.set_noise_flips(session.noise_flips)
        self.view.set_wire_results(wire_result_labels(session.state))
        self.bloch.set_state(session.state)
        if self.matrix is not None and self.matrix.isVisible():
            self.matrix.set_state(session.state)
        yield from self.table.show_state(session.state)
        with QSignalBlocker(self.timeline):
            self.timeline.setCurrentRow(step)
        total = len(session.columns)
        self.status.setText(f"Step {step} of {total} - Seed {session.settings.seed}")
        self.timeline.setEnabled(True)
        self.back.setEnabled(step > 0)
        self.forward.setEnabled(step < total)
        self.replay.setEnabled(step > 0)
        self.matrix_button.setEnabled(session.circuit.qubits <= MAX_MATRIX_VIEW_QUBITS)

    def _advance(self):
        deadline = perf_counter() + 0.008
        try:
            while perf_counter() < deadline:
                next(self._work)
        except StopIteration:
            self._work = None
            self._timer.stop()
            return
        self._timer.start(1)

    def _open_matrix(self):
        if self.matrix is None:
            self.matrix = MatrixViewer(self.session.state, self)
        else:
            self.matrix.set_state(self.session.state)
        self.matrix.show()
        self.matrix.raise_()

    def done(self, result: int):
        self._timer.stop()
        self._work = None
        super().done(result)
