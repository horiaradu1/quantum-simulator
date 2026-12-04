"""Handle typing and stepping through the initial register's binary values."""

from PySide6.QtCore import Signal
from PySide6.QtGui import QValidator
from PySide6.QtWidgets import QAbstractSpinBox

from .arrow_spin_box import use_arrow_style


class BasisStateSpinBox(QAbstractSpinBox):
    """Display exactly one bit per qubit, including leading zeros.

    The value is a Python int because QSpinBox holds 32-bit values, which stop at 31 qubits.
    """

    valueChanged = Signal(object)

    def __init__(self):
        super().__init__()
        self._qubit_count = 1
        self._value = 0
        use_arrow_style(self)
        self.lineEdit().textEdited.connect(self._read_typed_bits)
        self.set_qubit_count(1)

    def value(self) -> int:
        return self._value

    def setValue(self, value: int) -> None:
        value = min(max(value, 0), self._largest_value())
        self.lineEdit().setText(f"{value:0{self._qubit_count}b}")
        self._store(value)

    def set_qubit_count(self, count: int) -> None:
        bits = self.text()
        if any(bit not in "01" for bit in bits):
            bits = f"{self._value:0{self._qubit_count}b}"
        resized = bits[:count].ljust(count, "0")
        self._qubit_count = count
        self.setValue(int(resized, 2))
        self.lineEdit().setPlaceholderText(f"{count}-bit state")

    def stepBy(self, steps: int) -> None:
        self.setValue(self._value + steps)

    def stepEnabled(self) -> QAbstractSpinBox.StepEnabledFlag:
        enabled = QAbstractSpinBox.StepEnabledFlag.StepNone
        if self._value > 0:
            enabled |= QAbstractSpinBox.StepEnabledFlag.StepDownEnabled
        if self._value < self._largest_value():
            enabled |= QAbstractSpinBox.StepEnabledFlag.StepUpEnabled
        return enabled

    def validate(self, text: str, position: int) -> tuple[QValidator.State, str, int]:
        if len(text) > self._qubit_count or any(bit not in "01" for bit in text):
            state = QValidator.State.Invalid
        elif len(text) < self._qubit_count:
            state = QValidator.State.Intermediate
        else:
            state = QValidator.State.Acceptable
        return state, text, position

    def _read_typed_bits(self, text: str) -> None:
        if len(text) == self._qubit_count:
            self._store(int(text, 2))

    def _store(self, value: int) -> None:
        if value != self._value:
            self._value = value
            self.valueChanged.emit(value)

    def _largest_value(self) -> int:
        return 2**self._qubit_count - 1
