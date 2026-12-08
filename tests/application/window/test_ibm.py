"""Exercise the IBM device and credential dialogs with a simulated service."""

from functools import partial
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import keyring
from keyring.backend import KeyringBackend
from keyring.errors import PasswordDeleteError
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox
from qiskit.primitives import BitArray, DataBin, PrimitiveResult, SamplerPubResult
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeBrisbane, FakeManilaV2
from qiskit_ibm_runtime.quantum_program import CircuitItem, QuantumProgram

from quantum_simulator.gui.ibm_dialog import IbmDialog
from quantum_simulator.integrations.hardware import ibm

from .case import WindowTestCase


class MemoryKeyring(KeyringBackend):
    """Keep passwords in a dictionary, so tests never read or change the user's credential store."""

    priority = 1

    def __init__(self):
        super().__init__()
        self.passwords = {}

    def get_password(self, service, username):
        return self.passwords.get((service, username))

    def set_password(self, service, username, password):
        self.passwords[(service, username)] = password

    def delete_password(self, service, username):
        if self.passwords.pop((service, username), None) is None:
            raise PasswordDeleteError(username)


class FakeIbmJob:
    """A job that stays QUEUED until a test sets its state. Its counts come from running the compiled circuit on Aer."""

    def __init__(self, job_id, device, circuit, shots):
        self.id = job_id
        self.device = device
        self.circuit = circuit
        self.shots = shots
        self.state = "QUEUED"
        self.primitive_id = "executor"
        self.inputs = {"quantum_program": QuantumProgram(shots=shots, items=[CircuitItem(circuit=circuit)])}
        self.creation_date = None

    def job_id(self):
        return self.id

    def status(self):
        return self.state

    def backend(self):
        return self.device

    def result(self):
        counts = AerSimulator().run(self.circuit, shots=self.shots, seed_simulator=1).result().get_counts()
        bits = BitArray.from_counts(counts, num_bits=self.circuit.num_clbits)
        return PrimitiveResult([SamplerPubResult(DataBin(meas=bits))])


class FakeIbmService:
    """Stand in for QiskitRuntimeService: two real device snapshots, and the jobs the fake sampler queued."""

    def __init__(self, jobs, *, channel, token, instance):
        self.saved_jobs = jobs
        self.devices = {device.name: device for device in (FakeManilaV2(), FakeBrisbane())}

    def backends(self, operational):
        return list(self.devices.values())

    def backend(self, name):
        return self.devices[name]

    def least_busy(self, *, min_num_qubits, operational):
        return next(device for device in reversed(self.devices.values()) if device.num_qubits >= min_num_qubits)

    def jobs(self, limit):
        return list(reversed(self.saved_jobs.values()))[:limit]

    def job(self, job_id):
        return self.saved_jobs[job_id]


class FakeSampler:
    """Stand in for SamplerV2: queue each submitted circuit as a job of the fake service."""

    def __init__(self, jobs, *, mode):
        self.jobs = jobs
        self.device = mode

    def run(self, pubs, *, shots):
        (circuit,) = pubs
        job = FakeIbmJob(f"job-{len(self.jobs) + 1}", self.device, circuit, shots)
        self.jobs[job.id] = job
        return job


class TestIbmQuantum(WindowTestCase):
    """Submit the circuit to an IBM device and reopen jobs by ID, through Run on Real Quantum Devices > IBM Quantum and a fake IBM service."""

    def setUp(self):
        super().setUp()
        self.keyring = MemoryKeyring()
        previous_keyring = keyring.get_keyring()
        keyring.set_keyring(self.keyring)
        self.addCleanup(keyring.set_keyring, previous_keyring)
        self.jobs = {}
        for name, fake in (("QiskitRuntimeService", FakeIbmService), ("SamplerV2", FakeSampler)):
            patcher = patch.object(ibm, name, partial(fake, self.jobs))
            patcher.start()
            self.addCleanup(patcher.stop)

    def use_ibm_dialog(self, steps):
        """Open Run on Real Quantum Devices > IBM Quantum..., let steps drive the dialog, then close it."""
        def drive(dialog):
            try:
                steps(dialog)
            finally:
                dialog.reject()

        with patch.object(IbmDialog, "exec", drive):
            self.window.ibm_action.trigger()

    def click_and_wait(self, dialog, button):
        """Click a button that sends a request, and process events until its result is shown."""
        button.click()
        deadline = perf_counter() + 30
        while dialog.busy:
            self.assertLess(perf_counter(), deadline, "The IBM request did not finish.")
            QTest.qWait(10)

    def test_submit_to_a_chosen_device_then_reopen_the_job_by_id(self):
        """A circuit is compiled and sent to the chosen IBM device, and reopening the job by ID gives counts in wire order."""
        self.drop_gate("Y", 0, 0)

        def submit(dialog):
            dialog.api_key.setText("fake-key")
            self.click_and_wait(dialog, dialog.connect_button)
            devices = [dialog.device.itemText(index) for index in range(dialog.device.count())]
            self.assertEqual(devices, ["Least busy", "fake_brisbane (127 qubits)", "fake_manila (5 qubits)"])
            dialog.device.setCurrentText("fake_manila (5 qubits)")
            self.click_and_wait(dialog, dialog.refresh_button)
            self.assertEqual(dialog.device.currentData(), "fake_manila")
            dialog.shots.setValue(500)
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Cancel) as prompt:
                self.click_and_wait(dialog, dialog.submit_button)
            self.assertIn("500 shots on fake_manila", prompt.call_args.args[2])
            self.assertEqual(prompt.call_args.args[-1], QMessageBox.StandardButton.Cancel)
            self.assertFalse(self.jobs)
            with (
                patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes),
                patch.object(FakeIbmJob, "status", side_effect=TimeoutError),
            ):
                self.click_and_wait(dialog, dialog.submit_button)
            self.assertEqual(dialog.job_id.text(), "job-1")
            self.assertIn("SUBMITTED", dialog.status.text())
            dialog.copy_button.click()
            self.assertEqual(QApplication.clipboard().text(), "job-1")

        self.use_ibm_dialog(submit)
        job = self.jobs["job-1"]
        self.assertEqual((job.device.name, job.circuit.num_qubits, job.shots), ("fake_manila", 5, 500))
        device_operations = set(job.device.target.operation_names) | {"barrier"}
        self.assertLessEqual(set(job.circuit.count_ops()), device_operations)
        self.assertEqual(job.circuit.count_ops()["measure"], 2)

        def reopen(dialog):
            self.assertEqual(dialog.api_key.text(), "fake-key")
            self.click_and_wait(dialog, dialog.connect_button)
            self.click_and_wait(dialog, dialog.jobs_button)
            self.assertEqual(dialog.history.itemData(0), "job-1")
            dialog.history.activated.emit(0)
            self.assertIn("meas", dialog._connection.job_circuits("job-1"))
            self.click_and_wait(dialog, dialog.open_job_button)
            self.assertEqual(dialog.status.text(), "Job on fake_manila: QUEUED. Open the job again later for its counts.")
            self.assertEqual(dialog.counts.rowCount(), 0)

            job.state = "DONE"
            self.click_and_wait(dialog, dialog.open_job_button)
            self.assertEqual(dialog.status.text(), "Job on fake_manila: DONE.")
            counts = dialog.counts
            rows = [[counts.item(row, column).text() for column in range(3)] for row in range(counts.rowCount())]
            self.assertEqual(rows, [["10", "500", "100.00%"]])
            job.primitive_id = "sampler"
            job.inputs = {"pubs": [(job.circuit, None, job.shots)]}
            self.assertIn("meas", dialog._connection.job_circuits(job.id))
            self.assertEqual(dialog._connection.job(job.id).counts, {"10": 500})
            job.primitive_id = "estimator"
            self.click_and_wait(dialog, dialog.open_job_button)
            self.assertIn("DONE", dialog.status.text())
            self.assertEqual(counts.rowCount(), 0)

        self.use_ibm_dialog(reopen)

    def test_api_key_stays_in_the_credential_store(self):
        """The IBM API key is kept only in the credential store, never in logs, circuits or exports, and Forget key removes it."""
        window = self.window
        self.drop_gate("H", 0, 0)
        key = "fake-key-7f3a9c"

        def submit(dialog):
            dialog.api_key.setText(key)
            dialog.instance.setText("fake-instance")
            self.click_and_wait(dialog, dialog.connect_button)
            path = self.data_directory / "hardware" / "ibm_circuit.py"
            with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")) as choose_path:
                dialog.export_button.click()
            self.assertEqual(Path(choose_path.call_args.args[2]), path)
            source = path.read_text(encoding="utf-8")
            self.assertNotIn(key, source)
            self.assertNotIn("Statevector", source)
            self.assertNotIn("fake-instance", source)
            with patch("builtins.print") as output:
                exec(compile(source, str(path), "exec"), {})
            self.assertEqual(sum(output.call_args.args[0].values()), dialog.shots.value())
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
                self.click_and_wait(dialog, dialog.submit_button)
            self.assertEqual(dialog.job_id.text(), "job-1")

        # Compiling logs each transpiler pass, so the capture is never empty.
        with self.assertLogs(level="DEBUG") as logs:
            self.use_ibm_dialog(submit)
        service = "QuikQuak IBM Quantum"
        self.assertEqual(self.keyring.passwords, {(service, "api_key"): key, (service, "instance"): "fake-instance"})
        self.assertFalse([line for line in logs.output if key in line])

        circuit_path = self.data_directory / "circuits" / "Plus.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(circuit_path), "")):
            window.save_as_action.trigger()
        with patch.object(QFileDialog, "exec", return_value=QDialog.DialogCode.Accepted):
            window.export_qasm_action.trigger()
            window.export_python_actions["Qiskit"].trigger()
            window.export_ibm_python_action.trigger()
        saved = [path for path in self.data_directory.rglob("*") if path.is_file()]
        self.assertEqual(len(saved), 5)
        self.assertIn(self.data_directory / "hardware" / "Plus_ibm.py", saved)
        for path in saved:
            self.assertNotIn(key, path.read_text())

        def forget(dialog):
            self.assertEqual(dialog.api_key.text(), key)
            dialog.forget_button.click()
            self.assertEqual(dialog.api_key.text(), "")

        self.use_ibm_dialog(forget)
        self.assertEqual(self.keyring.passwords, {})
