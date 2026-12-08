"""A dialog for the density-matrix noise channels, with custom parameters for all qubits or one qubit.

Each row is one channel: the qubit it acts on, its kind, and the parameters that kind uses. A cell the
kind does not use is greyed out. Probabilities are numbers from 0 to 1 and angles are radians from 0 to pi/2.
"""

from collections.abc import Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..application.gate_expressions import format_complex, parse_angle
from ..quantum.channels import CHANNEL_KINDS, ChannelNoise
from .qubit_dialogs import parse_probability

_HEADERS = ("Qubit", "After gate", "Column", "Channel", "p", "angle (rad)")
_KIND_COLUMN = 3
_COLUMN_COLUMN = 2
_PARAMETER_COLUMN = {"p": 4, "angle": 5}


def _read_column(text: str) -> int | None:
    """Read a 1-based circuit column, or None for an empty cell."""
    text = text.strip()
    if not text:
        return None
    if not text.isdigit() or int(text) < 1:
        raise ValueError(f"{text!r} is not a column number. Enter 1 or more, or leave it empty for every column.")
    return int(text) - 1


class ChannelDialog(QDialog):
    """Edit the list of channels. Accepting reads every row and keeps the dialog open on a bad cell."""

    def __init__(
        self, qubits: int, channels: Sequence[ChannelNoise] = (), gate_ids: Sequence[str] = (), parent=None,
    ):
        super().__init__(parent)
        self.setWindowTitle("Noise channels")
        self.setMinimumSize(620, 420)
        self._qubits = qubits
        self._gate_ids = list(gate_ids)
        layout = QVBoxLayout(self)
        note = QLabel(
            "Channels act after the gates they match, in row order, on the gate's qubits (or every qubit with idle noise). "
            "Choose a qubit, a gate type such as H, or a circuit column to limit a channel. "
            "They need the Density matrix simulation. Amplitude damping has gamma = sin(angle)^2."
        )
        note.setWordWrap(True)
        layout.addWidget(note)

        self.table = QTableWidget(0, len(_HEADERS))
        self.table.setHorizontalHeaderLabels(list(_HEADERS))
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)

        self.add_button = QPushButton("Add channel")
        self.remove_button = QPushButton("Remove selected")
        self.add_button.clicked.connect(lambda: self._add_row())
        self.remove_button.clicked.connect(self._remove_selected)
        layout.addWidget(self.add_button)
        layout.addWidget(self.remove_button)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

        for channel in channels:
            self._add_row(channel)

    def _add_row(self, channel: ChannelNoise | None = None) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        wire_box = QComboBox()
        wire_box.addItem("All qubits", None)
        for wire in range(self._qubits):
            wire_box.addItem(f"q{wire}", wire)
        kind_box = QComboBox()
        for kind, info in CHANNEL_KINDS.items():
            kind_box.addItem(info.label, kind)
        gate_box = QComboBox()
        gate_box.addItem("Any gate", None)
        for gate_id in self._gate_ids:
            gate_box.addItem(gate_id, gate_id)
        self.table.setCellWidget(row, 0, wire_box)
        self.table.setCellWidget(row, 1, gate_box)
        self.table.setCellWidget(row, _KIND_COLUMN, kind_box)
        for column in (_COLUMN_COLUMN, *_PARAMETER_COLUMN.values()):
            self.table.setItem(row, column, QTableWidgetItem(""))
        kind_box.currentIndexChanged.connect(lambda _=0, box=kind_box: self._refresh_row(self._row_of(box)))

        if channel is not None:
            wire_box.setCurrentIndex(0 if channel.wire is None else 1 + channel.wire)
            if channel.gate is not None:
                if channel.gate not in self._gate_ids:
                    gate_box.addItem(channel.gate, channel.gate)
                gate_box.setCurrentIndex(gate_box.findData(channel.gate))
            if channel.step is not None:
                self.table.item(row, _COLUMN_COLUMN).setText(str(channel.step + 1))
            kind_box.setCurrentIndex(list(CHANNEL_KINDS).index(channel.kind))
            for name, value in zip(CHANNEL_KINDS[channel.kind].parameters, channel.parameters):
                self.table.item(row, _PARAMETER_COLUMN[name]).setText(format_complex(value))
        self._refresh_row(row)

    def _row_of(self, widget) -> int:
        return next(row for row in range(self.table.rowCount()) if self.table.cellWidget(row, _KIND_COLUMN) is widget)

    def _refresh_row(self, row: int) -> None:
        """Grey out the parameter cells the row's kind does not use, and fill the used ones with a default."""
        used = CHANNEL_KINDS[self.table.cellWidget(row, _KIND_COLUMN).currentData()].parameters
        for name, column in _PARAMETER_COLUMN.items():
            item = self.table.item(row, column)
            if name in used:
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable | Qt.ItemFlag.ItemIsEnabled)
                if not item.text():
                    item.setText("0.1" if name == "p" else "pi/8")
            else:
                item.setText("")
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable & ~Qt.ItemFlag.ItemIsEnabled)

    def _remove_selected(self) -> None:
        for row in sorted({index.row() for index in self.table.selectedIndexes()}, reverse=True):
            self.table.removeRow(row)

    def channels(self) -> tuple[ChannelNoise, ...]:
        """Read every row. Raise ValueError naming the first row that cannot be read."""
        channels = []
        for row in range(self.table.rowCount()):
            kind = self.table.cellWidget(row, _KIND_COLUMN).currentData()
            wire = self.table.cellWidget(row, 0).currentData()
            gate = self.table.cellWidget(row, 1).currentData()
            try:
                step = _read_column(self.table.item(row, _COLUMN_COLUMN).text())
                values = []
                for name in CHANNEL_KINDS[kind].parameters:
                    text = self.table.item(row, _PARAMETER_COLUMN[name]).text()
                    values.append(parse_probability(text) if name == "p" else parse_angle(text))
                channels.append(ChannelNoise(kind, tuple(values), wire, gate, step))
            except ValueError as error:
                raise ValueError(f"Row {row + 1}: {error}") from None
        return tuple(channels)

    def accept(self) -> None:
        try:
            self._chosen = self.channels()
        except ValueError as error:
            QMessageBox.warning(self, "Noise channels", str(error))
            return
        super().accept()

    def chosen_channels(self) -> tuple[ChannelNoise, ...]:
        """The channels read when the dialog was accepted."""
        return self._chosen
