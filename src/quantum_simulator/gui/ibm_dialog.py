"""Submit the editor circuit to an IBM Quantum device, and open jobs by ID to check their status and counts."""

from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import suppress
from pathlib import Path

from keyring.errors import KeyringError
from PySide6.QtCore import QTimer
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..circuits.circuit import Circuit
from ..integrations.hardware.ibm import (
    DEFAULT_SHOTS,
    Device,
    IbmAccount,
    IbmConnection,
    JobReport,
    forget_account,
    remember_account,
    run_script,
    saved_account,
)

_CHECK_INTERVAL_MS = 50
_MAX_SHOTS = 100_000
_UNFINISHED = {"SUBMITTED", "INITIALIZING", "QUEUED", "RUNNING"}
_COMPILED_CIRCUIT_HINT = "Compiled to the device's native gates and qubits, so it looks different but gives the same result."


class IbmDialog(QDialog):
    """Connect to IBM Quantum, submit the circuit captured when the dialog opens, and open jobs by ID.

    Each network request runs on a worker thread, one at a time, so the dialog stays responsive.
    """

    def __init__(self, circuit: Circuit | None, export_folder: Path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("IBM Quantum")
        self.resize(560, 520)
        self._circuit = circuit
        self._export_folder = export_folder
        self._connection: IbmConnection | None = None
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ibm")
        self._task: Future | None = None
        self._task_name = ""
        self._show_task_result: Callable = lambda result: None
        self._timer = QTimer(self)
        self._timer.setInterval(_CHECK_INTERVAL_MS)
        self._timer.timeout.connect(self._finish_task)

        self.api_key = QLineEdit()
        self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.instance = QLineEdit()
        self.instance.setPlaceholderText("Optional CRN or instance name")
        self.api_key.textEdited.connect(self._clear_connection)
        self.instance.textEdited.connect(self._clear_connection)
        self.instance.setToolTip("Selects the IBM Quantum service instance used for access and billing. Leave blank for automatic selection.")
        self.connect_button = QPushButton("&Connect")
        self.connect_button.clicked.connect(self._connect)
        self.forget_button = QPushButton("&Forget key")
        self.forget_button.clicked.connect(self._forget_account)
        account_buttons = QHBoxLayout()
        account_buttons.addWidget(self.connect_button)
        account_buttons.addWidget(self.forget_button)
        account_buttons.addStretch()

        self.device = QComboBox()
        self.refresh_button = QPushButton("Refresh devices")
        self.refresh_button.clicked.connect(self._refresh_devices)
        device_row = QHBoxLayout()
        device_row.addWidget(self.device, 1)
        device_row.addWidget(self.refresh_button)
        self.shots = QSpinBox()
        self.shots.setRange(1, _MAX_SHOTS)
        self.shots.setValue(DEFAULT_SHOTS)
        self.submit_button = QPushButton("&Submit circuit")
        self.submit_button.setObjectName("submitCircuitButton")
        self.submit_button.clicked.connect(self._submit)
        if circuit is None:
            self.submit_button.setToolTip("Enter a complete initial state in the editor to submit the circuit.")
        submit_row = QHBoxLayout()
        submit_row.addWidget(self.shots)
        submit_row.addWidget(self.submit_button)
        self.export_button = QPushButton("Export Python...")
        self.export_button.clicked.connect(self._export)
        submit_row.addWidget(self.export_button)
        submit_row.addStretch()

        self.job_id = QLineEdit()
        self.job_id.setPlaceholderText("Paste a job ID")
        self.job_id.textChanged.connect(self._update_buttons)
        self.job_id.textChanged.connect(lambda: self.counts.setRowCount(0))
        self.copy_button = QPushButton("Co&py")
        self.copy_button.clicked.connect(self._copy_job_id)
        self.open_job_button = QPushButton("&Open job")
        self.open_job_button.clicked.connect(self._open_job)
        job_row = QHBoxLayout()
        job_row.addWidget(self.job_id, 1)
        job_row.addWidget(self.copy_button)
        job_row.addWidget(self.open_job_button)
        self.circuit_button = QPushButton("View circuit")
        self.circuit_button.clicked.connect(self._view_circuit)
        job_row.addWidget(self.circuit_button)

        self.history = QComboBox()
        self.history.setPlaceholderText("Select a previous job")
        self.history.activated.connect(lambda index: self.job_id.setText(self.history.itemData(index)))
        self.jobs_button = QPushButton("List jobs")
        self.jobs_button.clicked.connect(self._list_jobs)
        history_row = QHBoxLayout()
        history_row.addWidget(self.history, 1)
        history_row.addWidget(self.jobs_button)

        form = QFormLayout()
        form.addRow("&API key", self.api_key)
        form.addRow("&Instance", self.instance)
        form.addRow("", account_buttons)
        shots_label = QLabel("S&hots")
        shots_label.setBuddy(self.shots)
        job_label = QLabel("&Job ID")
        job_label.setBuddy(self.job_id)
        form.addRow("Device", device_row)
        form.addRow(shots_label, submit_row)
        form.addRow("Job history", history_row)
        form.addRow(job_label, job_row)

        self.status = QLabel("Enter your IBM Quantum API key and connect.")
        self.status.setWordWrap(True)
        self.counts = QTableWidget(0, 3)
        self.counts.setHorizontalHeaderLabels(["Outcome (bit 0 left)", "Count", "Share of shots"])
        self.counts.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.counts.verticalHeader().hide()
        self.counts.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.status)
        layout.addWidget(self.counts, stretch=1)
        layout.addWidget(buttons)

        try:
            account = saved_account()
        except KeyringError:
            account = None
        if account is not None:
            self.api_key.setText(account.api_key)
            self.instance.setText(account.instance)
            self.status.setText("Connect to use the saved key.")
        self._update_buttons()

    @property
    def busy(self) -> bool:
        """Whether a request to IBM Quantum is still running."""
        return self._task is not None

    def done(self, result: int) -> None:
        """Close without waiting for a running request. Its result is dropped."""
        self._timer.stop()
        self._worker.shutdown(wait=False, cancel_futures=True)
        super().done(result)

    def _connect(self) -> None:
        account = IbmAccount(self.api_key.text().strip(), self.instance.text().strip())
        self._clear_connection()
        if not account.api_key:
            self.status.setText("Enter your IBM Quantum API key.")
            return

        def sign_in() -> tuple[IbmConnection, list[Device]]:
            connection = IbmConnection(account)
            return connection, connection.devices()

        def show_devices(result: tuple[IbmConnection, list[Device]]) -> None:
            self._connection, devices = result
            self._show_devices(devices)
            message = f"Connected. Devices available: {len(devices)}."
            try:
                remember_account(account)
            except KeyringError as error:
                message += f" The key was not saved: {error}"
            self.status.setText(message)

        self._start("Connecting", sign_in, show_devices)

    def _show_devices(self, devices: list[Device]) -> None:
        selected = self.device.currentData()
        self.device.clear()
        if devices:
            self.device.addItem("Least busy", None)
        for device in devices:
            self.device.addItem(f"{device.name} ({device.qubits} qubits)", device.name)
        if selected is not None:
            self.device.setCurrentIndex(max(0, self.device.findData(selected)))
        self.status.setText(f"Available devices: {len(devices)}.")

    def _refresh_devices(self) -> None:
        self._start("Refreshing devices", self._connection.devices, self._show_devices)

    def _list_jobs(self) -> None:
        def show(entries):
            self.history.clear()
            for job_id, label in entries:
                self.history.addItem(label, job_id)
            self.history.setCurrentIndex(-1)
            self.status.setText(f"Jobs in this instance: {len(entries)}.")

        self._start("Loading jobs", self._connection.jobs, show)

    def _view_circuit(self) -> None:
        job_id = self.job_id.text().strip()
        connection = self._connection

        def show(diagram):
            viewer = QDialog(self)
            viewer.setWindowTitle(f"Submitted circuit / {job_id}")
            display = QPlainTextEdit(diagram)
            display.setReadOnly(True)
            display.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
            display.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
            hint = QLabel(_COMPILED_CIRCUIT_HINT)
            hint.setObjectName("hint")
            hint.setWordWrap(True)
            layout = QVBoxLayout(viewer)
            layout.addWidget(hint)
            layout.addWidget(display)
            viewer.resize(800, 450)
            self.status.setText(f"Retrieved inputs for {job_id}.")
            viewer.exec()

        self._start("Retrieving circuit", lambda: connection.job_circuits(job_id), show)

    def _export(self) -> None:
        with suppress(OSError):
            self._export_folder.mkdir(parents=True, exist_ok=True)
        suggested = self._export_folder / "ibm_circuit.py"
        path, _ = QFileDialog.getSaveFileName(self, "Export IBM circuit", str(suggested), "Python (*.py)")
        if path:
            try:
                source = run_script(self._circuit, self.device.currentData(), self.shots.value())
                Path(path).write_text(source, encoding="utf-8")
            except (OSError, ValueError) as error:
                self.status.setText(f"Export failed: {error}")
            else:
                self.status.setText(f"Exported {Path(path).name}.")

    def _clear_connection(self) -> None:
        self._connection = None
        self.device.clear()
        self.history.clear()
        self.job_id.clear()
        self.counts.setRowCount(0)
        self._update_buttons()

    def _forget_account(self) -> None:
        try:
            forget_account()
        except KeyringError:
            self.status.setText("Could not remove the key from the credential store.")
            return
        self._clear_connection()
        self.api_key.clear()
        self.instance.clear()
        self.status.setText("Removed the saved key from this computer.")
        self._update_buttons()

    def _submit(self) -> None:
        connection, circuit = self._connection, self._circuit
        device, shots = self.device.currentData(), self.shots.value()
        target = device or "the least busy available IBM device"
        unit = "shot" if shots == 1 else "shots"
        answer = QMessageBox.question(
            self,
            "Real qubits, real money?",
            f"Just making sure you want to run this circuit for {shots:,} {unit} on {target}?\n\n"
            "Those qubits are real, and the bill will be too :)",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._start("Submitting", lambda: connection.submit(circuit, device, shots), self._show_job)

    def _open_job(self) -> None:
        connection, job_id = self._connection, self.job_id.text().strip()
        self._start("Opening the job", lambda: connection.job(job_id), self._show_job)

    def _copy_job_id(self) -> None:
        QApplication.clipboard().setText(self.job_id.text().strip())
        self.status.setText("Copied the job ID.")

    def _show_job(self, report: JobReport) -> None:
        self.job_id.setText(report.job_id)
        message = f"Job on {report.device}: {report.status}."
        if report.status in _UNFINISHED:
            message += " Open the job again later for its counts."
        elif report.status == "DONE" and report.counts is None:
            message += " No single measurement histogram is available."
        self.status.setText(message)

        counts = sorted((report.counts or {}).items(), key=lambda item: (-item[1], item[0]))
        total = sum(count for _, count in counts)
        self.counts.setRowCount(len(counts))
        for row, (outcome, count) in enumerate(counts):
            self.counts.setItem(row, 0, QTableWidgetItem(outcome))
            self.counts.setItem(row, 1, QTableWidgetItem(str(count)))
            self.counts.setItem(row, 2, QTableWidgetItem(f"{count / total:.2%}"))

    def _start(self, name: str, request: Callable, show_result: Callable) -> None:
        """Run the request on the worker, then pass its result to show_result on the GUI thread."""
        self._task_name = name
        self._show_task_result = show_result
        self._task = self._worker.submit(request)
        self.status.setText(f"{name}...")
        self._update_buttons()
        self._timer.start()

    def _finish_task(self) -> None:
        if not self._task.done():
            return
        self._timer.stop()
        task, self._task = self._task, None
        try:
            result = task.result()
        except Exception as error:
            self.status.setText(f"{self._task_name} failed: {error}")
        else:
            self._show_task_result(result)
        self._update_buttons()

    def _update_buttons(self) -> None:
        idle = self._task is None
        connected = self._connection is not None
        has_job_id = bool(self.job_id.text().strip())
        self.connect_button.setEnabled(idle)
        for field in (self.api_key, self.instance, self.job_id, self.history, self.device):
            field.setEnabled(idle)
        self.refresh_button.setEnabled(idle and connected)
        self.jobs_button.setEnabled(idle and connected)
        self.circuit_button.setEnabled(idle and connected and has_job_id)
        self.export_button.setEnabled(idle and self._circuit is not None)
        self.forget_button.setEnabled(idle)
        self.submit_button.setEnabled(idle and connected and self._circuit is not None and self.device.count() > 0)
        self.open_job_button.setEnabled(idle and connected and has_job_id)
        self.copy_button.setEnabled(has_job_id)
