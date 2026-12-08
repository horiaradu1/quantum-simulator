"""Choose the parameters of an Amazon Braket library algorithm and open its circuit in the editor."""

import logging
from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ..circuits.circuit import Circuit
from ..integrations.braket_algorithms import (
    LIBRARY_URL,
    BraketAlgorithm,
    algorithm_text,
    build_circuit,
)
from .arrow_spin_box import ArrowSpinBox

logger = logging.getLogger(__name__)


class BraketAlgorithmDialog(QDialog):
    """Show one library algorithm's description, credit and parameters, and open its circuit in the editor.

    open_circuit replaces the editor's circuit and returns whether it did.
    """

    def __init__(self, algorithm: BraketAlgorithm, open_circuit: Callable[[Circuit, str], bool], parent=None):
        super().__init__(parent)
        self._algorithm = algorithm
        self._open_circuit = open_circuit
        self._text = algorithm_text(algorithm)
        self.setWindowTitle(self._text.name)
        self.resize(560, 480)

        self.description = QTextBrowser()
        self.description.setOpenExternalLinks(True)
        credit = (
            f"From the [Amazon Braket Algorithm Library]({LIBRARY_URL}) by Amazon.com, Inc., Apache-2.0. "
            f"[Source and notebook]({self._text.url})."
        )
        self.description.setMarkdown(f"{self._text.markdown}\n\n{credit}")

        form = QFormLayout()
        self.fields: dict[str, QWidget] = {}
        for parameter in algorithm.parameters:
            if parameter.kind == "integer":
                field = ArrowSpinBox()
                field.setRange(parameter.minimum, parameter.maximum)
                field.setValue(parameter.default)
            elif parameter.kind == "choice":
                field = QComboBox()
                field.addItems(parameter.options)
                field.setCurrentText(parameter.default)
            elif parameter.kind == "flag":
                field = QCheckBox()
                field.setChecked(parameter.default)
            else:
                field = QLineEdit(parameter.default)
            self.fields[parameter.key] = field
            form.addRow(parameter.label, field)

        self.status = QLabel()
        self.status.setWordWrap(True)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.open_button = buttons.addButton("&Open in editor", QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.accepted.connect(self._open)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.description, 1)
        layout.addLayout(form)
        layout.addWidget(self.status)
        layout.addWidget(buttons)

    def entries(self) -> dict:
        """The value of each parameter field: text, a whole number, a choice or a checkbox state."""
        values = {}
        for key, field in self.fields.items():
            if isinstance(field, QSpinBox):
                values[key] = field.value()
            elif isinstance(field, QComboBox):
                values[key] = field.currentText()
            elif isinstance(field, QCheckBox):
                values[key] = field.isChecked()
            else:
                values[key] = field.text().strip()
        return values

    def _open(self) -> None:
        # The first circuit imports the Braket SDK, which takes a few seconds.
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            circuit = build_circuit(self._algorithm, self.entries())
        # The library is third-party code that rejects values with its own errors, so show any of them here.
        except Exception as error:
            logger.warning("%s: could not build the circuit", self._text.name, exc_info=error)
            self.status.setText(f"Cannot build the circuit: {error}")
            return
        finally:
            QApplication.restoreOverrideCursor()
        if self._open_circuit(circuit, self._text.name):
            self.accept()
