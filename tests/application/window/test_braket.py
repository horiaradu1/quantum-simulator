"""Exercise the Amazon Braket dialog with a simulated AWS service."""

from datetime import datetime
from functools import partial
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import patch

import keyring
from botocore.exceptions import EndpointConnectionError
from braket.aws import AwsDeviceType
from braket.devices import LocalSimulator
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from quantum_simulator.gui.braket_dialog import BraketDialog
from quantum_simulator.integrations.hardware import braket

from .case import WindowTestCase
from .test_ibm import MemoryKeyring

_GATE_MODEL = {"braket.ir.openqasm.program": None}
_ANALOG = {"braket.ir.ahs.program": None}


def _fake_device(name, arn, provider, device_type, action, qubits=None):
    paradigm = SimpleNamespace(qubitCount=qubits)
    properties = SimpleNamespace(action=action, paradigm=paradigm)
    return SimpleNamespace(name=name, arn=arn, provider_name=provider, type=device_type, properties=properties)


_DEVICES = [
    _fake_device("Ankaa-3", "arn:aws:braket:us-west-1::device/qpu/rigetti/Ankaa-3", "Rigetti", AwsDeviceType.QPU, _GATE_MODEL, 84),
    _fake_device("Aquila", "arn:aws:braket:us-east-1::device/qpu/quera/Aquila", "QuEra", AwsDeviceType.QPU, _ANALOG),
    _fake_device("SV1", "arn:aws:braket:::device/quantum-simulator/amazon/sv1", "Amazon Braket", AwsDeviceType.SIMULATOR, _GATE_MODEL, 34),
]


class FakeTask:
    """A task that stays QUEUED until a test sets its state. Its counts come from Braket's local simulator."""

    def __init__(self, task_arn, device_arn, circuit, shots, folder, created_at):
        self.id = task_arn
        self.device_arn = device_arn
        self.circuit = circuit
        self.shots = shots
        self.folder = folder
        self.created_at = created_at
        self.current_state = "QUEUED"

    def summary(self):
        return {"quantumTaskArn": self.id, "deviceArn": self.device_arn, "status": self.current_state, "createdAt": self.created_at}

    def state(self):
        return self.current_state

    def metadata(self):
        return {"deviceArn": self.device_arn}

    def result(self):
        return LocalSimulator().run(self.circuit, shots=self.shots).result()


class FakeAwsDevice:
    """Stand in for AwsDevice: three online devices, and the tasks submitted to them."""

    def __init__(self, tasks, arn, aws_session):
        self.tasks = tasks
        self.arn = arn
        self.name = next(device.name for device in _DEVICES if device.arn == arn)
        region = arn.split(":")[3]
        self.aws_session = aws_session.copy_session(region) if region else aws_session

    @staticmethod
    def get_devices(statuses, aws_session):
        return sorted(_DEVICES, key=lambda device: device.name)

    def run(self, circuit, s3_destination_folder, shots):
        region = self.aws_session.boto_session.region_name
        task_arn = f"arn:aws:braket:{region}:123456789012:quantum-task/task-{len(self.tasks) + 1}"
        folder = s3_destination_folder or (self.aws_session.default_bucket(), "tasks")
        task = FakeTask(task_arn, self.arn, circuit, shots, folder, datetime(2026, 12, 8, 9, 30))
        self.tasks[task_arn] = task
        return task


class FakeBotoSession:
    """Stand in for boto3.Session, which records each sign-in and accepts any keys."""

    def __init__(self, sign_ins, *, aws_access_key_id, aws_secret_access_key, region_name):
        sign_ins.append((aws_access_key_id, aws_secret_access_key, region_name))
        self.region_name = region_name or "us-west-2"
        identity = {"Arn": "arn:aws:iam::123456789012:user/test-user"}
        self.sts = SimpleNamespace(get_caller_identity=lambda: identity)

    def client(self, service):
        return self.sts


class FakeAwsSession:
    """Stand in for AwsSession in one region. Its task search finds the tasks whose ARN names that region.

    Like Braket, it creates the default bucket the first time it is asked for, and records it in created_buckets.
    """

    def __init__(self, tasks, created_buckets, boto_session):
        self.tasks = tasks
        self.created_buckets = created_buckets
        self.boto_session = boto_session
        self.braket_client = SimpleNamespace(get_paginator=lambda operation: SimpleNamespace(paginate=self._search))

    def _search(self, filters):
        region = self.boto_session.region_name
        found = [task.summary() for arn, task in self.tasks.items() if arn.split(":")[3] == region]
        return [{"quantumTasks": found}]

    def default_bucket(self):
        bucket = f"amazon-braket-{self.boto_session.region_name}-123456789012"
        if bucket not in self.created_buckets:
            self.created_buckets.append(bucket)
        return bucket

    def copy_session(self, region):
        return FakeAwsSession(self.tasks, self.created_buckets, SimpleNamespace(region_name=region))


class TestAmazonBraket(WindowTestCase):
    """Submit the circuit to a Braket device and reopen tasks by ARN, through Run on Real Quantum Devices > Amazon Braket and a fake AWS service."""

    def setUp(self):
        super().setUp()
        self.keyring = MemoryKeyring()
        previous_keyring = keyring.get_keyring()
        keyring.set_keyring(self.keyring)
        self.addCleanup(keyring.set_keyring, previous_keyring)
        self.tasks = {}
        self.sign_ins = []
        self.created_buckets = []
        fakes = {
            "boto3": SimpleNamespace(Session=partial(FakeBotoSession, self.sign_ins)),
            "AwsSession": partial(FakeAwsSession, self.tasks, self.created_buckets),
            "AwsDevice": partial(FakeAwsDevice, self.tasks),
            "AwsQuantumTask": self.open_fake_task,
        }
        fakes["AwsDevice"].get_devices = FakeAwsDevice.get_devices
        fakes["AwsDevice"].REGIONS = ("us-east-1", "us-west-1", "us-west-2")
        for name, fake in fakes.items():
            patcher = patch.object(braket, name, fake)
            patcher.start()
            self.addCleanup(patcher.stop)

    def open_fake_task(self, task_arn, aws_session):
        """Stand in for AwsQuantumTask, which finds a task only through a session in the task's region."""
        self.assertEqual(aws_session.boto_session.region_name, task_arn.split(":")[3])
        return self.tasks[task_arn]

    def use_braket_dialog(self, steps):
        """Open Run on Real Quantum Devices > Amazon Braket..., let steps drive the dialog, then close it."""
        def drive(dialog):
            try:
                steps(dialog)
            finally:
                dialog.reject()

        with patch.object(BraketDialog, "exec", drive):
            self.window.braket_action.trigger()

    def click_and_wait(self, dialog, button):
        """Click a button that sends a request, and process events until its result is shown."""
        button.click()
        deadline = perf_counter() + 30
        while dialog.busy:
            self.assertLess(perf_counter(), deadline, "The Braket request did not finish.")
            QTest.qWait(10)

    def test_submit_to_sv1_then_reopen_the_task_from_the_history(self):
        """The circuit runs on the chosen gate-based device with results in the chosen S3 folder. List tasks shows every region's tasks newest first, and reopening one gives counts with q0 on the left."""
        self.drop_gate("X", 0, 0)

        def submit(dialog):
            dialog.access_key_id.setText("AKIAFAKE")
            dialog.secret_access_key.setText("fake-secret")
            dialog.results_folder.setText("my-results/quikquak/runs")
            self.click_and_wait(dialog, dialog.connect_button)
            self.assertIn("s3://my-results/quikquak/runs", dialog.status.text())
            devices = [dialog.device.itemText(index) for index in range(dialog.device.count())]
            self.assertEqual(devices, ["SV1 (Amazon Braket, 34 qubits)", "Ankaa-3 (Rigetti, 84 qubits)"])
            dialog.shots.setValue(200)
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Cancel) as prompt:
                dialog.submit_button.click()
            self.assertIn("200 shots on SV1", prompt.call_args.args[2])
            self.assertFalse(self.tasks)
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
                self.click_and_wait(dialog, dialog.submit_button)
            self.assertTrue(dialog.task_arn.text().endswith("quantum-task/task-1"))
            self.assertEqual(dialog.status.text(), "Task on SV1: QUEUED. Open the task again later for its counts.")
            dialog.copy_button.click()
            self.assertEqual(QApplication.clipboard().text(), dialog.task_arn.text())

        self.use_braket_dialog(submit)
        (task,) = self.tasks.values()
        self.assertEqual(task.folder, ("my-results", "quikquak/runs"))
        self.assertEqual(self.sign_ins[0][2], None)
        self.assertEqual((task.shots, len(task.circuit.qubits)), (200, 2))

        older_arn = "arn:aws:braket:us-east-1:123456789012:quantum-task/older"
        older_device = _DEVICES[0].arn
        self.tasks[older_arn] = FakeTask(older_arn, older_device, None, 100, None, datetime(2026, 12, 1, 14, 5))
        task.current_state = "COMPLETED"

        def reopen(dialog):
            self.assertEqual(dialog.secret_access_key.text(), "fake-secret")
            self.click_and_wait(dialog, dialog.connect_button)
            self.click_and_wait(dialog, dialog.tasks_button)
            history = [dialog.history.itemText(index) for index in range(dialog.history.count())]
            self.assertEqual(history, [
                "2026-12-08 09:30   sv1   COMPLETED",
                "2026-12-01 14:05   Ankaa-3   QUEUED",
            ])
            dialog.history.activated.emit(0)
            self.assertEqual(dialog.task_arn.text(), task.id)
            self.click_and_wait(dialog, dialog.open_task_button)
            self.assertEqual(dialog.status.text(), "Task on SV1: COMPLETED.")
            counts = dialog.counts
            rows = [[counts.item(row, column).text() for column in range(3)] for row in range(counts.rowCount())]
            self.assertEqual(rows, [["10", "200", "100.00%"]])

            with patch.object(FakeTask, "result", return_value=SimpleNamespace(measurement_counts=None)):
                self.click_and_wait(dialog, dialog.open_task_button)
            self.assertIn("no gate-model shot counts", dialog.status.text())
            self.assertEqual(counts.rowCount(), 0)

        self.use_braket_dialog(reopen)

    def test_keys_stay_in_the_credential_store(self):
        """The AWS keys are kept only in the credential store, never in logs, and Forget keys removes them. With a blank results folder, Braket's default bucket is created at the first submit, not on Connect."""
        secret = "fake-secret-7f3a9c"

        def connect(dialog):
            dialog.access_key_id.setText("AKIAFAKE")
            dialog.secret_access_key.setText(secret)
            dialog.region.setText("eu-north-1")
            self.click_and_wait(dialog, dialog.connect_button)
            self.assertIn("Results go to Braket's default bucket.", dialog.status.text())
            self.assertEqual(self.created_buckets, [])
            dialog.device.setCurrentIndex(dialog.device.findData(_DEVICES[0].arn))
            with (
                patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes),
                patch.object(FakeTask, "state", side_effect=EndpointConnectionError(endpoint_url="test")),
            ):
                self.click_and_wait(dialog, dialog.submit_button)
            self.assertIn(dialog.task_arn.text(), self.tasks)
            self.assertIn("SUBMITTED", dialog.status.text())

        with self.assertLogs("quantum_simulator", level="DEBUG") as logs:
            self.use_braket_dialog(connect)
        self.assertEqual(self.sign_ins, [("AKIAFAKE", secret, "eu-north-1")])
        (task,) = self.tasks.values()
        self.assertEqual(task.folder, ("amazon-braket-us-west-1-123456789012", "tasks"))
        service = "QuikQuak Amazon Braket"
        self.assertEqual(self.keyring.passwords, {
            (service, "access_key_id"): "AKIAFAKE",
            (service, "secret_access_key"): secret,
            (service, "region"): "eu-north-1",
        })
        self.assertFalse([line for line in logs.output if secret in line])
        self.assertNotIn(secret, repr(braket.saved_account()))

        def forget(dialog):
            self.assertEqual((dialog.region.text(), dialog.results_folder.text()), ("eu-north-1", ""))
            dialog.forget_button.click()
            self.assertEqual(dialog.secret_access_key.text(), "")

        self.use_braket_dialog(forget)
        self.assertEqual(self.keyring.passwords, {})
