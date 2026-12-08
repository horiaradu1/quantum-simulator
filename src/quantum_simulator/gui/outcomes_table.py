"""Shared joint-state table for simulator results."""

import sys
from collections.abc import Iterator
from math import atan2, degrees

from numpy import format_float_positional
from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
)

from ..quantum import SimulatedState
from ..quantum.density_state import DensityMatrixState

_DISPLAY_TOLERANCE = 1e-12
_AMPLITUDE_COLUMN = 1
_PHASE_COLUMN = 3


def amplitude_text(amplitude: complex) -> str:
    """Write an amplitude to four decimals, such as 0.7071 or -0.5000+0.5000i."""
    text = f"{amplitude.real:z.4f}"
    if abs(amplitude.imag) >= _DISPLAY_TOLERANCE:
        text += f"{amplitude.imag:+z.4f}i"
    return text


def probability_text(probability: float) -> str:
    """Show four significant digits for percentages below 0.01%."""
    percent = 100 * probability
    if 0 < percent < 0.01:
        return format_float_positional(percent, precision=4, unique=False, fractional=False, trim="-") + "%"
    return f"{percent:.2f}%"


def _result_rows(state: SimulatedState) -> Iterator[tuple[str, complex | None, float]]:
    """Each basis label with its amplitude and probability. A density matrix has no amplitudes."""
    if isinstance(state, DensityMatrixState):
        for basis_index, probability in enumerate(state.probabilities):
            yield format(basis_index, f"0{state.n_qubits}b"), None, float(probability)
    else:
        for outcome in state.outcomes():
            yield outcome.basis, outcome.amplitude, outcome.probability


class OutcomesTable(QTableWidget):
    """Display basis labels, amplitudes, probabilities and phases for the current state."""

    def __init__(self):
        super().__init__(0, 4)
        self.setHorizontalHeaderLabels(["0/1 basis state", "Amplitude", "Probability", "Phase (deg)"])
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.verticalHeader().hide()
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setAlternatingRowColors(True)
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        font.setPointSize(10)
        if sys.platform == "win32":
            font.setFamily("Consolas")
        self.setFont(font)

    def show_state(self, state: SimulatedState) -> Iterator[None]:
        """Populate the table incrementally so large registers can yield to Qt."""
        is_density = isinstance(state, DensityMatrixState)
        self.setColumnHidden(_AMPLITUDE_COLUMN, is_density)
        self.setColumnHidden(_PHASE_COLUMN, is_density)
        outcome_count = 0
        self.setRowCount(2**state.n_qubits)
        for basis, amplitude, probability in _result_rows(state):
            if probability > _DISPLAY_TOLERANCE**2:
                self._set_outcome_row(outcome_count, basis, amplitude, probability)
                outcome_count += 1
            yield
        self.setRowCount(outcome_count)

    def _set_outcome_row(self, row: int, basis: str, amplitude: complex | None, probability: float) -> None:
        amplitude_label = ""
        phase = ""
        if amplitude is not None:
            phase = f"{degrees(atan2(amplitude.imag, amplitude.real)):z.2f}"
            amplitude_label = amplitude_text(amplitude)
        values = (basis, amplitude_label, probability_text(probability), phase)
        for column, value in enumerate(values):
            item = QTableWidgetItem(value)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.setItem(row, column, item)
