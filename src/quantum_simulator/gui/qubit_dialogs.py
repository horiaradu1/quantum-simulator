"""A dialog that gives each qubit its own starting superposition, with one table row per qubit.

A row left empty means the qubit starts in its bit from Initial state.
"""

from collections.abc import Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QLabel,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..application.gate_expressions import format_complex, parse_complex
from ..circuits.circuit import Superposition

_MIN_DIALOG_SIZE = (520, 420)


def parse_probability(text: str) -> float:
    """Read a probability such as 0.05 or 1/20. Raise ValueError unless it is a real number from 0 to 1."""
    value = parse_complex(text)
    if value.imag != 0 or not 0 <= value.real <= 1:
        raise ValueError(f"{text.strip()!r} is not a probability. Enter a real number from 0 to 1.")
    return value.real


class _QubitTableDialog(QDialog):
    """A table with one row per qubit: a read-only qubit name, then editable cells, then optional read-only cells.

    Subclasses read one row with _read_row. Accepting the dialog reads every row first, so a cell that
    cannot be read keeps the dialog open and names its row.
    """

    def __init__(
        self, title: str, note: str, headers: Sequence[str], editable_columns: int, qubits: int, parent=None,
    ):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(*_MIN_DIALOG_SIZE)
        self._editable_columns = range(1, 1 + editable_columns)
        layout = QVBoxLayout(self)

        description = QLabel(note)
        description.setWordWrap(True)
        layout.addWidget(description)

        self.table = QTableWidget(qubits, len(headers))
        self.table.setHorizontalHeaderLabels(list(headers))
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for row in range(qubits):
            self._set_cell(row, 0, f"q{row}", editable=False)
        layout.addWidget(self.table, 1)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.clear_button = self.buttons.addButton("Clear all", QDialogButtonBox.ButtonRole.ResetRole)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self.clear_button.clicked.connect(self._clear_all)
        layout.addWidget(self.buttons)

    def accept(self) -> None:
        for row in range(self.table.rowCount()):
            try:
                self._read_row(row)
            except ValueError as error:
                QMessageBox.warning(self, self.windowTitle(), f"q{row}: {error}")
                self.table.setCurrentCell(row, 1)
                return
        super().accept()

    def _read_row(self, row: int):
        raise NotImplementedError

    def _set_cell(self, row: int, column: int, text: str, *, editable: bool = True) -> None:
        item = QTableWidgetItem(text)
        if not editable:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.table.setItem(row, column, item)

    def _cell_text(self, row: int, column: int) -> str:
        item = self.table.item(row, column)
        return "" if item is None else item.text().strip()

    def _clear_all(self) -> None:
        previous = self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            for column in self._editable_columns:
                self._set_cell(row, column, "")
        self.table.blockSignals(previous)
        self._after_clear()

    def _after_clear(self) -> None:
        """Let a dialog refresh the cells it derives from the editable ones."""


class QubitStateDialog(_QubitTableDialog):
    """Choose the amplitudes alpha and beta of the wires that start in alpha|0> + beta|1>.

    The amplitudes are scaled to unit length, so 1 and 1 give (|0> + |1>) / sqrt(2). A cell left empty
    counts as 0 when the other one is filled, and a row with both empty starts in its bit.
    """

    _STATE_COLUMN = 3

    def __init__(self, qubits: int, superpositions: Sequence[Superposition] = (), parent=None):
        super().__init__(
            "Initial superposition",
            "Give a qubit the amplitudes alpha of |0> and beta of |1>. They are normalized for you. "
            "Leave both empty to start the qubit in its bit from Initial state.",
            ("Qubit", "alpha  (|0>)", "beta  (|1>)", "Starts in"),
            2, qubits, parent,
        )
        self.table.setObjectName("qubitStateTable")
        chosen = {superposition.wire: superposition for superposition in superpositions}
        for row in range(qubits):
            superposition = chosen.get(row)
            self._set_cell(row, 1, "" if superposition is None else format_complex(superposition.alpha))
            self._set_cell(row, 2, "" if superposition is None else format_complex(superposition.beta))
            self._set_cell(row, self._STATE_COLUMN, "", editable=False)
            self._refresh_state(row)
        self.table.cellChanged.connect(self._cell_changed)

    def superpositions(self) -> tuple[Superposition, ...]:
        """The normalized superpositions in the table. Raise ValueError if a cell cannot be read."""
        rows = (self._read_row(row) for row in range(self.table.rowCount()))
        return tuple(superposition for superposition in rows if superposition is not None)

    def _read_row(self, row: int) -> Superposition | None:
        alpha_text, beta_text = self._cell_text(row, 1), self._cell_text(row, 2)
        if not alpha_text and not beta_text:
            return None
        alpha = parse_complex(alpha_text) if alpha_text else 0j
        beta = parse_complex(beta_text) if beta_text else 0j
        return Superposition.normalized(row, alpha, beta)

    def _cell_changed(self, row: int, column: int) -> None:
        if column in self._editable_columns:
            self._refresh_state(row)

    def _after_clear(self) -> None:
        for row in range(self.table.rowCount()):
            self._refresh_state(row)

    def _refresh_state(self, row: int) -> None:
        try:
            superposition = self._read_row(row)
        except ValueError:
            text = "unreadable"
        else:
            if superposition is None:
                text = "its bit"
            else:
                text = f"{format_complex(superposition.alpha)}|0> + {format_complex(superposition.beta)}|1>"
        previous = self.table.blockSignals(True)
        self._set_cell(row, self._STATE_COLUMN, text, editable=False)
        self.table.blockSignals(previous)
