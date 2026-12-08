"""A dialog that measures T1 and T2 of one qubit under general amplitude damping."""

import numpy as np
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from ..quantum.decoherence import DecoherenceTimes, decoherence_times
from ..quantum.purity import purity
from ..quantum.tomography import TomographyResult, tomography, von_neumann_entropy

_DEFAULT_TOMOGRAPHY_SHOTS = 10_000

PLUS = np.array([[0.5, 0.5], [0.5, 0.5]], dtype=complex)
ONE = np.array([[0, 0], [0, 1]], dtype=complex)


def format_times(times: DecoherenceTimes, step_microseconds: float) -> str:
    """Text for the result label: T1 and T2 in steps, and in microseconds when a step duration is set."""
    lines = []
    for name, measured, exact in (("T1", times.t1, times.analytic_t1), ("T2", times.t2, times.analytic_t2)):
        line = f"{name} = {measured:.6g} steps (closed form {exact:.6g})"
        if step_microseconds > 0:
            line += f" = {measured * step_microseconds:.6g} us"
        lines.append(line)
    return "\n".join(lines)


class DecoherenceDialog(QDialog):
    """Pick a starting state, gamma per step and the thermal |0> population, then compute T1 and T2.

    `last_run` holds the reduced 2x2 matrix of each qubit from the last run, or is empty. `state` is the last
    run's final state, which the tomography section measures. Without it that section is disabled.
    """

    def __init__(self, last_run: list | tuple = (), parent=None, state=None):
        super().__init__(parent)
        self._state = state
        self._tomography_count = 0
        self.setWindowTitle("Decoherence time (general amplitude damping)")
        self._last_run = [np.asarray(matrix, dtype=complex) for matrix in last_run]
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Repeats one general amplitude damping step. T1 is when the population has covered 1 - 1/e of "
            "the way to equilibrium. T2 is when the coherence |rho01| has fallen to 1/e."
        ))

        form = QFormLayout()
        self.state_choice = QComboBox()
        self.state_choice.setAccessibleName("Starting state")
        self.state_choice.addItem("|+>", PLUS)
        self.state_choice.addItem("|1>", ONE)
        for wire, matrix in enumerate(self._last_run):
            self.state_choice.addItem(f"Last run, qubit q{wire}", matrix)
        form.addRow("Starting state", self.state_choice)

        self.gamma = QDoubleSpinBox()
        self.gamma.setAccessibleName("Gamma per step")
        self.gamma.setDecimals(6)
        self.gamma.setRange(0.0, 1.0)
        self.gamma.setSingleStep(0.01)
        self.gamma.setValue(0.05)
        form.addRow("Gamma per step", self.gamma)

        self.thermal = QDoubleSpinBox()
        self.thermal.setAccessibleName("Thermal p")
        self.thermal.setDecimals(4)
        self.thermal.setRange(0.0, 1.0)
        self.thermal.setSingleStep(0.05)
        self.thermal.setValue(1.0)
        self.thermal.setToolTip("Equilibrium population of |0>. 1 is plain amplitude damping.")
        form.addRow("Thermal p", self.thermal)

        self.step_duration = QDoubleSpinBox()
        self.step_duration.setAccessibleName("Step duration")
        self.step_duration.setDecimals(6)
        self.step_duration.setRange(0.0, 1e9)
        self.step_duration.setSuffix(" us")
        self.step_duration.setToolTip("Optional. Leave at 0 to report steps only.")
        form.addRow("Step duration", self.step_duration)
        layout.addLayout(form)

        layout.addLayout(self._build_tomography())

        self.compute_button = QPushButton("Compute")
        self.compute_button.clicked.connect(self.compute)
        layout.addWidget(self.compute_button)

        self.result_label = QLabel()
        self.result_label.setAccessibleName("Decoherence times")
        self.result_label.setWordWrap(True)
        layout.addWidget(self.result_label)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _build_tomography(self) -> QFormLayout:
        form = QFormLayout()
        qubits = 0 if self._state is None else self._state.n_qubits
        self.tomography_first = QComboBox()
        self.tomography_first.setAccessibleName("Tomography qubit")
        self.tomography_second = QComboBox()
        self.tomography_second.setAccessibleName("Tomography second qubit")
        self.tomography_second.addItem("None (one qubit)", None)
        for wire in range(qubits):
            self.tomography_first.addItem(f"q{wire}", wire)
            self.tomography_second.addItem(f"q{wire}", wire)
        form.addRow("Tomography of", self.tomography_first)
        form.addRow("and", self.tomography_second)

        self.tomography_shots = QSpinBox()
        self.tomography_shots.setAccessibleName("Tomography shots")
        self.tomography_shots.setRange(1, 1_000_000)
        self.tomography_shots.setValue(_DEFAULT_TOMOGRAPHY_SHOTS)
        self.tomography_shots.setToolTip("Measurements per X, Y, Z setting: 3 settings for one qubit, 9 for two.")
        form.addRow("Shots per setting", self.tomography_shots)

        self.tomography_button = QPushButton("Run tomography")
        self.tomography_button.setToolTip(
            "Measure the last run in the X, Y and Z bases and rebuild the density matrix. "
            "A one-qubit result is added to the starting states."
        )
        self.tomography_button.clicked.connect(self.run_tomography)
        form.addRow(self.tomography_button)

        self.tomography_output = QPlainTextEdit()
        self.tomography_output.setReadOnly(True)
        self.tomography_output.setAccessibleName("Tomography result")
        self.tomography_output.setMaximumHeight(120)
        form.addRow(self.tomography_output)

        enabled = self._state is not None
        for widget in (self.tomography_first, self.tomography_second, self.tomography_shots, self.tomography_button):
            widget.setEnabled(enabled)
        if not enabled:
            self.tomography_output.setPlainText("Run a circuit first to measure its state.")
        return form

    def run_tomography(self) -> TomographyResult | None:
        """Run tomography on the chosen qubits. A one-qubit result becomes a starting state for the times."""
        wires = [self.tomography_first.currentData(), self.tomography_second.currentData()]
        wires = tuple(wire for wire in wires if wire is not None)
        try:
            result = tomography(self._state, wires, self.tomography_shots.value())
        except ValueError as error:
            self.tomography_output.setPlainText(str(error))
            return None
        names = " ".join(f"q{wire}" for wire in wires)
        matrix = np.array2string(result.rho, precision=3, suppress_small=True)
        entropy = von_neumann_entropy(result.rho)
        self.tomography_output.setPlainText(
            f"{names}, {result.shots} shots per setting:\n{matrix}\n"
            f"Von Neumann entropy = {entropy:.4f} bits, purity Tr(rho^2) = {purity(result.rho):.4f}"
        )
        if len(wires) == 1:
            self._tomography_count += 1
            self.state_choice.addItem(f"Tomography {names} (#{self._tomography_count})", result.rho)
            self.state_choice.setCurrentIndex(self.state_choice.count() - 1)
        return result

    def compute(self) -> DecoherenceTimes | None:
        """Show T1 and T2 for the current inputs, or the reason they cannot be found."""
        try:
            times = decoherence_times(self.state_choice.currentData(), self.gamma.value(), self.thermal.value())
        except ValueError as error:
            self.result_label.setText(str(error))
            return None
        self.result_label.setText(format_times(times, self.step_duration.value()))
        return times