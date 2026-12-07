"""Choose a destination and export the editor circuit to OpenQASM or a Python SDK."""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QWidget

from ..circuits.circuit import Circuit
from ..integrations.qasm_file import export_qasm
from ..serialization.text_file import write_text
from ..simulation.simulators import Simulator, adapter, check_size


def _destination(parent: QWidget, title: str, suggested: Path, file_filter: str) -> Path | None:
    try:
        suggested.parent.mkdir(parents=True, exist_ok=True)
        directory = str(suggested.parent)
    except OSError:
        directory = ""

    dialog = QFileDialog(parent, title, directory, file_filter)
    dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
    dialog.setDefaultSuffix(suggested.suffix.lstrip("."))
    dialog.selectFile(suggested.name)
    filename = dialog.selectedFiles()[0] if dialog.exec() else ""
    dialog.deleteLater()
    return Path(filename) if filename else None


def save_qasm(parent: QWidget, circuit: Circuit, suggested: Path) -> None:
    title = "Export OpenQASM 3"
    path = _destination(parent, title, suggested, "OpenQASM files (*.qasm)")
    if path is None:
        return
    try:
        export_qasm(path, circuit)
    except (OSError, ValueError) as error:
        QMessageBox.warning(parent, title, str(error))


def _save_script(parent: QWidget, title: str, suggested: Path, source: Callable[[], str]) -> None:
    path = _destination(parent, title, suggested, "Python files (*.py)")
    if path is None:
        return
    # Generating the first script imports its SDK and can take several seconds.
    failure = None
    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    try:
        write_text(path, source())
    except (ImportError, OSError, ValueError) as error:
        failure = str(error)
    finally:
        QApplication.restoreOverrideCursor()
    if failure is not None:
        QMessageBox.warning(parent, title, failure)


def save_sdk_script(parent: QWidget, circuit: Circuit, name: str, simulator: Simulator, folder: Path) -> None:
    title = f"Export Python for {simulator.name}"
    try:
        check_size(circuit)
    except ValueError as error:
        QMessageBox.warning(parent, title, str(error))
        return
    suggested = folder / f"{name}_{simulator.adapter}.py"
    _save_script(parent, title, suggested, lambda: adapter(simulator).script(circuit, name))


def save_ibm_script(parent: QWidget, circuit: Circuit, suggested: Path) -> None:
    def source() -> str:
        from ..integrations.hardware.ibm import DEFAULT_SHOTS, run_script

        return run_script(circuit, None, DEFAULT_SHOTS)

    _save_script(parent, "Export Python for Qiskit Aer / IBM", suggested, source)
