"""Submit the editor circuit to an Amazon Braket device, and open tasks by ARN to check their state and counts."""

from keyring.errors import KeyringError
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from ..circuits.circuit import Circuit
from ..integrations.hardware.braket import (
    DEFAULT_SHOTS,
    BraketAccount,
    BraketConnection,
    Device,
    TaskReport,
    forget_account,
    remember_account,
    saved_account,
)
from .arrow_spin_box import ArrowSpinBox
from .hardware_widgets import RequestRunner, counts_table, show_counts

_MAX_SHOTS = 100_000
_UNFINISHED = {"SUBMITTED", "CREATED", "QUEUED", "RUNNING"}


class BraketDialog(QDialog):
    """Connect to Amazon Braket, submit the circuit captured when the dialog opens, and open tasks by ARN.

    Each network request runs on a worker thread, one at a time, so the dialog stays responsive.
    """

    def __init__(self, circuit: Circuit | None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Amazon Braket")
        self.resize(620, 560)
        self._circuit = circuit
        self._connection: BraketConnection | None = None

        self.access_key_id = QLineEdit()
        self.secret_access_key = QLineEdit()
        self.secret_access_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.region = QLineEdit()
        self.region.setPlaceholderText("Default region of your AWS configuration")
        self.results_folder = QLineEdit()
        self.results_folder.setPlaceholderText("Braket's default bucket")
        for field in (self.access_key_id, self.secret_access_key, self.region, self.results_folder):
            field.textEdited.connect(self._clear_connection)
        self.connect_button = QPushButton("&Connect")
        self.connect_button.clicked.connect(self._connect)
        self.forget_button = QPushButton("&Forget keys")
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
        self.shots = ArrowSpinBox()
        self.shots.setRange(1, _MAX_SHOTS)
        self.shots.setValue(DEFAULT_SHOTS)
        self.submit_button = QPushButton("&Submit circuit")
        self.submit_button.clicked.connect(self._submit)
        if circuit is None:
            self.submit_button.setToolTip("Enter a complete initial state in the editor to submit the circuit.")
        submit_row = QHBoxLayout()
        submit_row.addWidget(self.shots)
        submit_row.addWidget(self.submit_button)
        submit_row.addStretch()

        self.task_arn = QLineEdit()
        self.task_arn.setPlaceholderText("Paste a task ARN")
        self.task_arn.textChanged.connect(self._update_buttons)
        self.task_arn.textChanged.connect(lambda: self.counts.setRowCount(0))
        self.copy_button = QPushButton("Co&py")
        self.copy_button.clicked.connect(self._copy_task_arn)
        self.open_task_button = QPushButton("&Open task")
        self.open_task_button.clicked.connect(self._open_task)
        task_row = QHBoxLayout()
        task_row.addWidget(self.task_arn, 1)
        task_row.addWidget(self.copy_button)
        task_row.addWidget(self.open_task_button)

        self.history = QComboBox()
        self.history.setPlaceholderText("Select a previous task")
        self.history.activated.connect(lambda index: self.task_arn.setText(self.history.itemData(index)))
        self.tasks_button = QPushButton("List tasks")
        self.tasks_button.clicked.connect(self._list_tasks)
        history_row = QHBoxLayout()
        history_row.addWidget(self.history, 1)
        history_row.addWidget(self.tasks_button)

        form = QFormLayout()
        form.addRow("&Access key ID", self.access_key_id)
        form.addRow("S&ecret access key", self.secret_access_key)
        form.addRow("&Region", self.region)
        form.addRow("Results &folder", self.results_folder)
        form.addRow("", account_buttons)
        shots_label = QLabel("S&hots")
        shots_label.setBuddy(self.shots)
        task_label = QLabel("&Task ARN")
        task_label.setBuddy(self.task_arn)
        form.addRow("Device", device_row)
        form.addRow(shots_label, submit_row)
        form.addRow("Task history", history_row)
        form.addRow(task_label, task_row)

        self.status = QLabel("Enter your AWS access keys and connect.")
        self.status.setWordWrap(True)
        self.counts = counts_table()
        self._requests = RequestRunner(self, "Amazon Braket", self.status.setText, self._update_buttons)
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
            self.access_key_id.setText(account.access_key_id)
            self.secret_access_key.setText(account.secret_access_key)
            self.region.setText(account.region)
            self.results_folder.setText(account.results_folder)
            self.status.setText("Connect to use the saved keys.")
        self._update_buttons()

    @property
    def busy(self) -> bool:
        """Whether a request to Amazon Braket is still running."""
        return self._requests.busy

    def done(self, result: int) -> None:
        """Close without waiting for a running request. Its result is dropped."""
        self._requests.stop()
        super().done(result)

    def _connect(self) -> None:
        account = BraketAccount(
            self.access_key_id.text().strip(),
            self.secret_access_key.text().strip(),
            self.region.text().strip(),
            self.results_folder.text().strip(),
        )
        self._clear_connection()
        if not account.access_key_id or not account.secret_access_key:
            self.status.setText("Enter your AWS access key ID and secret access key.")
            return

        def sign_in() -> tuple[BraketConnection, list[Device]]:
            connection = BraketConnection(account)
            return connection, connection.devices()

        def show_devices(result: tuple[BraketConnection, list[Device]]) -> None:
            self._connection, devices = result
            self._show_devices(devices)
            location = self._connection.results_location
            message = f"Connected. Results go to {location}. Devices available: {len(devices)}."
            try:
                remember_account(account)
            except KeyringError as error:
                message += f" The keys were not saved: {error}"
            self.status.setText(message)

        self._requests.start("Connecting", sign_in, show_devices)

    def _show_devices(self, devices: list[Device]) -> None:
        selected = self.device.currentData()
        self.device.clear()
        for device in devices:
            self.device.addItem(f"{device.name} ({device.provider}, {device.qubits} qubits)", device.arn)
        if selected is not None:
            self.device.setCurrentIndex(max(0, self.device.findData(selected)))
        self.status.setText(f"Available devices: {len(devices)}.")

    def _refresh_devices(self) -> None:
        self._requests.start("Refreshing devices", self._connection.devices, self._show_devices)

    def _list_tasks(self) -> None:
        def show(entries: list[tuple[str, str]]) -> None:
            self.history.clear()
            for task_arn, label in entries:
                self.history.addItem(label, task_arn)
            self.history.setCurrentIndex(-1)
            self.status.setText(f"Tasks in this account: {len(entries)}.")

        self._requests.start("Loading tasks", self._connection.tasks, show)

    def _clear_connection(self) -> None:
        self._connection = None
        self.device.clear()
        self.history.clear()
        self.task_arn.clear()
        self.counts.setRowCount(0)
        self._update_buttons()

    def _forget_account(self) -> None:
        try:
            forget_account()
        except KeyringError:
            self.status.setText("Could not remove the keys from the credential store.")
            return
        self._clear_connection()
        self.access_key_id.clear()
        self.secret_access_key.clear()
        self.status.setText("Removed the saved keys from this computer.")

    def _submit(self) -> None:
        connection, circuit = self._connection, self._circuit
        device_arn, shots = self.device.currentData(), self.shots.value()
        unit = "shot" if shots == 1 else "shots"
        answer = QMessageBox.question(
            self,
            "Real qubits, real money?",
            f"Just making sure you want to run this circuit for {shots:,} {unit} on {self.device.currentText()}?\n\n"
            "AWS bills every task, on simulators and real qubits alike.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._requests.start("Submitting", lambda: connection.submit(circuit, device_arn, shots), self._show_task)

    def _open_task(self) -> None:
        connection, task_arn = self._connection, self.task_arn.text().strip()
        self._requests.start("Opening the task", lambda: connection.task(task_arn), self._show_task)

    def _copy_task_arn(self) -> None:
        QApplication.clipboard().setText(self.task_arn.text().strip())
        self.status.setText("Copied the task ARN.")

    def _show_task(self, report: TaskReport) -> None:
        self.task_arn.setText(report.task_arn)
        message = f"Task on {report.device}: {report.state}."
        if report.state in _UNFINISHED:
            message += " Open the task again later for its counts."
        elif report.state == "COMPLETED" and report.counts is None:
            message += " This task has no gate-model shot counts."
        self.status.setText(message)
        show_counts(self.counts, report.counts)

    def _update_buttons(self) -> None:
        idle = not self._requests.busy
        connected = self._connection is not None
        has_task_arn = bool(self.task_arn.text().strip())
        account_fields = (self.access_key_id, self.secret_access_key, self.region, self.results_folder)
        for field in (*account_fields, self.task_arn, self.device, self.history):
            field.setEnabled(idle)
        self.connect_button.setEnabled(idle)
        self.forget_button.setEnabled(idle)
        self.refresh_button.setEnabled(idle and connected)
        self.tasks_button.setEnabled(idle and connected)
        self.submit_button.setEnabled(idle and connected and self._circuit is not None and self.device.count() > 0)
        self.open_task_button.setEnabled(idle and connected and has_task_arn)
        self.copy_button.setEnabled(has_task_arn)
