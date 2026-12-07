"""Run and compare local simulators and exchange circuits with their SDKs."""

import sys
from contextlib import contextmanager
from threading import Event
from time import perf_counter, sleep
from unittest.mock import patch

from numpy.testing import assert_allclose
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QFileDialog, QMessageBox, QTableWidget
from qiskit.quantum_info import Statevector

from quantum_simulator import Circuit, ControlledGate, MatrixGate, PlacedGate, run
from quantum_simulator.gui.backend_comparison_dialog import BackendComparisonDialog
from quantum_simulator.gui.result_tools import MatrixViewer
from quantum_simulator.gui.shot_plots import ShotPlotsDialog
from quantum_simulator.gui.window import SimulatorWindow
from quantum_simulator.integrations.qasm_file import export_qasm

from .case import WindowTestCase


class TestIntegrationMenu(WindowTestCase):
    """Import OpenQASM 3, export Python scripts and compare backends from the Integration menu."""

    def test_import_qasm_replaces_the_circuit_only_once_read(self):
        """A failed QASM import preserves the editor. A valid import opens as an unsaved circuit."""
        window = self.window
        self.drop_gate("H", 0, 0)
        folder = self.data_directory / "integration"
        folder.mkdir()
        measured = folder / "measured.qasm"
        measured.write_text('OPENQASM 3.0;\ninclude "stdgates.inc";\nqubit q;\nbit c;\nc = measure q;\n')
        with (
            patch.object(QFileDialog, "getOpenFileName", return_value=(str(measured), "")),
            patch.object(QMessageBox, "warning") as warning,
            patch.object(QMessageBox, "question") as question,
        ):
            window.import_qasm_action.trigger()
        self.assertIn("Line 5: Measurement cannot be shown in the editor.", warning.call_args.args[2])
        question.assert_not_called()
        self.assertEqual([gate.name for gate in window.session.gates], ["H"])

        swap_with_phases = MatrixGate("W", [
            [1, 0, 0, 0],
            [0, 0, 1j, 0],
            [0, 1, 0, 0],
            [0, 0, 0, -1],
        ])
        circuit = Circuit(3, "100", (
            PlacedGate(0, "H", (1,)),
            PlacedGate(1, "CW", (2, 0, 1)),
        ), definitions=(swap_with_phases, ControlledGate("CW", "W", 3)))
        path = folder / "phases.qasm"
        export_qasm(path, circuit)
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            window.import_qasm_action.trigger()
        self.assertEqual(window.circuit_title.text(), "Circuit: phases")
        self.assertTrue(window.session.modified)
        self.assertEqual((window.qubit_count.value(), window.initial_state.value()), (3, 0))
        window.run_button.click()
        self.wait_for_editor()
        assert_allclose(window.session.result.amplitudes, run(circuit).amplitudes, atol=1e-10)

    def test_export_python_saves_a_script_for_each_simulator(self):
        """The Integration menu holds both imports and exports and Compare backends. Each simulator's export saves a named script in the exports folder, and the Qiskit script builds qc and runs it."""
        window = self.window
        integration = next(menu for menu in window.menuBar().actions() if menu.text() == "&Integration").menu()
        entries = [action.text() for action in integration.actions() if not action.isSeparator()]
        self.assertEqual(entries, ["&Import OpenQASM 3...", "Export &OpenQASM 3...", "Export &Python", "&Compare backends..."])
        self.drop_gate("X", 0, 0)
        with patch.object(QFileDialog, "exec", return_value=QDialog.DialogCode.Accepted):
            for action in window.export_python_actions.values():
                action.trigger()

        folder = self.data_directory / "integration"
        expected = ["qiskit", "tket", "cirq", "qsharp", "pennylane", "braket"]
        self.assertEqual(sorted(path.name for path in folder.iterdir()), sorted(f"Untitled_{name}.py" for name in expected))
        self.assertEqual((folder / "Untitled_qiskit.py").read_text(), '"""Untitled circuit in Qiskit.\n\nQiskit writes basis states with q0 on the right.\n"""\n\nfrom qiskit import QuantumCircuit\nfrom qiskit.quantum_info import Statevector\n\nqc = QuantumCircuit(2)\n\nqc.x(0)\n\nstate = Statevector.from_label("00").evolve(qc)\nprint(state)\n')

    def test_compare_backends_shows_every_simulators_state(self):
        """Backend comparison shows Bell amplitudes alongside the reference and explains skipped noisy runs."""
        window = self.window
        choices = [window.simulator_choice.itemText(index) for index in range(window.simulator_choice.count())]
        self.assertEqual(
            choices, ["QuikQuak", "Qiskit", "Qiskit Aer", "TKET (WIP)", "Cirq", "Q# (WIP)", "PennyLane", "Amazon Braket"]
        )
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        shown = []

        def compare(dialog):
            try:
                deadline = perf_counter() + 120
                while dialog.busy:
                    self.assertLess(perf_counter(), deadline, "The comparison did not finish.")
                    # The worker thread imports and runs the SDKs. QTest.qWait slows it down, sleep does not.
                    sleep(0.02)
                    self.app.processEvents()
                table = dialog.table
                headers = [table.horizontalHeaderItem(column).text() for column in range(table.columnCount())]
                rows = [[table.item(row, column).text() for column in range(table.columnCount())] for row in range(table.rowCount())]
                shown.append((headers, rows, dialog.status.text()))
            finally:
                dialog.reject()

        with patch.object(BackendComparisonDialog, "exec", compare):
            window.compare_backends_action.trigger()
            window.noise_probability.setValue(0.1)
            window.compare_backends_action.trigger()

        (headers, ideal_rows, ideal_status), (_, noisy_rows, noisy_status) = shown
        self.assertEqual(headers, ["0/1 basis state", *choices])
        self.assertEqual(ideal_rows, [
            ["Result", "Reference", *["Matches"] * 7],
            ["00", *["0.7071"] * 8],
            ["11", *["0.7071"] * 8],
        ])
        self.assertEqual(ideal_status, "7 of 7 simulators match QuikQuak.")
        self.assertEqual(noisy_rows[0], ["Result", "Reference", *["Skipped"] * 7])
        self.assertEqual(noisy_status, (
            "No simulator could be compared.\n"
            "Skipped Qiskit, TKET (WIP), Cirq, Q# (WIP), PennyLane, Amazon Braket: No noise simulation. Set Noise p to 0 to compare.\n"
            "Skipped Qiskit Aer: A noisy state vector is one random run. Choose Density matrix to compare the exact average."
        ))


class TestSimulatorChoice(WindowTestCase):
    """Choose the simulator beside Run, see what it supports, and keep each result's simulator with it."""

    @contextmanager
    def held_qiskit(self):
        """Hold every Qiskit SDK call until release is set. Yield the calls made, release, and an event set once a call returns."""
        calls = []
        release = Event()
        returned = Event()
        run_statevector = Statevector.from_instruction

        def hold(circuit):
            calls.append(circuit)
            release.wait(5)
            state = run_statevector(circuit)
            returned.set()
            return state

        with patch.object(Statevector, "from_instruction", side_effect=hold):
            try:
                yield calls, release, returned
            finally:
                release.set()

    def process_events_until(self, condition):
        deadline = perf_counter() + 5
        while not condition():
            self.assertLess(perf_counter(), deadline, "The condition was not met.")
            QTest.qWait(10)

    def test_held_qiskit_run_keeps_the_window_responsive(self):
        """While Qiskit runs, the window handles events and blocks duplicate runs and circuit edits."""
        window = self.window
        window.activateWindow()
        self.assertTrue(QTest.qWaitForWindowActive(window))
        self.drop_gate("X", 0, 0)
        window.simulator_choice.setCurrentText("Qiskit")
        with self.held_qiskit() as (calls, release, _):
            window.run_button.click()
            self.process_events_until(lambda: calls)
            self.assertTrue(window.loading_screen.isVisible())
            self.assertEqual(window.loading_message.text(), "Running Qiskit...")

            handled = []
            QTimer.singleShot(0, lambda: handled.append(window.loading_screen.isVisible()))
            QTest.qWait(50)
            self.assertEqual(handled, [True])
            window.run_button.click()
            QTest.keyClick(window, Qt.Key.Key_R, Qt.KeyboardModifier.AltModifier)
            QTest.qWait(50)
            self.assertEqual(len(calls), 1)
            self.assertFalse(window.menuBar().isEnabled())
            QTest.keyClick(window, Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier)
            self.assertEqual(len(window.session.gates), 1)
            self.assertTrue(window.loading_screen.isVisible())

            release.set()
            self.wait_for_editor()
        self.assertTrue(window.menuBar().isEnabled())
        self.assertEqual(len(calls), 1)
        self.assertEqual(window.result_source.text(), "from Qiskit")
        self.assertEqual(window.results_table.item(0, 0).text(), "10")

    def test_closing_during_a_qiskit_run_drops_its_result(self):
        """Closing while a Qiskit call is held stops the run at once. The call returns later without publishing a result or touching the deleted window."""
        window = self.window
        session = window.session
        self.drop_gate("X", 0, 0)
        window.simulator_choice.setCurrentText("Qiskit")
        with self.held_qiskit() as (calls, release, returned):
            window.run_button.click()
            self.process_events_until(lambda: calls)
            self.assertTrue(window.close())
            self.assertFalse(window._run_timer.isActive())
            self.dispose_window()

            release.set()
            self.assertTrue(returned.wait(5))
            QTest.qWait(50)
        self.assertIsNone(session.result)
        self.assertIsNone(session.results.current)

    def test_qiskit_explains_each_conflict_then_runs(self):
        """Qiskit reports incompatible settings and shows results after a valid state-vector run."""
        window = self.window
        self.drop_gate("H", 0, 0)
        self.drop_gate("X", 0, 1)
        window.noise_probability.setValue(0.1)
        window.simulation_mode.setCurrentIndex(window.simulation_mode.findData(True))
        self.assertEqual(window.simulator_choice.currentText(), "QuikQuak")

        window.simulator_choice.setCurrentText("Qiskit")
        message = window.simulator_message
        self.assertEqual(
            message.text(), "To run with Qiskit, set Noise p to 0 and choose State vector, or select QuikQuak."
        )
        self.assertFalse(window.run_button.isEnabled())
        self.assertTrue(window.noise_probability.isEnabled() and window.simulation_mode.isEnabled())
        window.noise_probability.setValue(0)
        self.assertEqual(message.text(), "To run with Qiskit, choose State vector, or select QuikQuak.")
        self.assertFalse(window.run_button.isEnabled())
        window.simulation_mode.setCurrentIndex(window.simulation_mode.findData(False))
        self.assertEqual(message.text(), "Qiskit only supports state vector runs.")
        window.debug_mode.setChecked(True)
        self.assertEqual(message.text(), "To run with Qiskit, turn off Debug Mode, or select QuikQuak.")
        window.debug_mode.setChecked(False)
        self.assertFalse(window.shot_plots_button.isEnabled())
        self.assertEqual(window.shot_plots_button.toolTip(), "Qiskit cannot run shots yet. Select QuikQuak to plot shots.")
        self.assertFalse(window.start_debug_action.isEnabled())

        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.result_source.text(), "from Qiskit")
        table = window.results_table
        self.assertEqual([table.item(row, 0).text() for row in range(table.rowCount())], ["01", "11"])
        self.assertEqual(table.item(0, 1).text(), "0.7071")
        self.assertEqual(self.wire_results(), ["50% 0 | 50% 1", "1"])
        sphere = window.bloch_sphere
        window.result_tabs.setCurrentWidget(sphere)
        sphere.wire.setCurrentText("q1")
        self.assertEqual(sphere.coordinates.text(), "X 0.000   Y 0.000   Z -1.000")

        def inspect(dialog):
            self.assertEqual(dialog.findChild(QTableWidget).item(1, 3).text(), "0.5")
            return QDialog.DialogCode.Accepted

        with patch.object(MatrixViewer, "exec", inspect):
            window.matrix_button.click()
        self.assertFalse(window.measure_button.isEnabled())
        self.assertEqual(
            window.measure_button.toolTip(),
            "Qiskit results cannot be measured yet. Select QuikQuak and run again to measure.",
        )

    def test_qiskit_aer_runs_noise_as_a_density_matrix_and_plots_noisy_shots(self):
        """Aer shows exact noisy probabilities in density mode and sampled noisy counts in state-vector mode."""
        window = self.window
        self.drop_gate("X", 0, 0)
        window.noise_probability.setValue(0.1)
        window.simulator_choice.setCurrentText("Qiskit Aer")
        self.assertEqual(
            window.simulator_message.text(),
            "To run with Qiskit Aer, choose Density matrix or set Noise p to 0, or select QuikQuak.",
        )
        self.assertFalse(window.run_button.isEnabled())

        window.simulation_mode.setCurrentIndex(window.simulation_mode.findData(True))
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.result_source.text(), "from Qiskit Aer")
        self.assertEqual(self.wire_results(), ["10% 0 | 90% 1", "0"])

        def run_shots(dialog):
            dialog.show()
            dialog.shots.setValue(2000)
            dialog.seed.setText("3")
            dialog.run_button.click()
            self.process_events_until(dialog.run_button.isEnabled)
            self.assertEqual(dialog.summary.text(), "2,000 shots | Seed 3")
            axes, = dialog.canvas.figure.axes
            exact, observed = axes.containers
            assert_allclose([bar.get_height() for bar in exact], [0.1, 0.9])
            assert_allclose([bar.get_height() for bar in observed], [0.1, 0.9], atol=0.03)
            dialog.reject()

        window.simulation_mode.setCurrentIndex(window.simulation_mode.findData(False))
        self.assertFalse(window.run_button.isEnabled())
        with patch.object(ShotPlotsDialog, "exec", run_shots):
            window.shot_plots_button.click()

    def test_result_keeps_its_simulator_until_another_run_succeeds(self):
        """A QuikQuak result still says QuikQuak after choosing Qiskit and after a Qiskit run fails. A successful Qiskit run takes over, and Compare states names both simulators."""
        window = self.window
        window.initial_state.lineEdit().selectAll()
        QTest.keyClicks(window.initial_state, "01")
        self.drop_gate("X", 0, 0)
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.result_source.text(), "from QuikQuak")

        window.simulator_choice.setCurrentText("Qiskit")
        self.assertEqual(window.result_source.text(), "from QuikQuak")
        self.assertTrue(window.result_summary.text().startswith("Last run"))
        with patch.object(Statevector, "from_instruction", side_effect=RuntimeError("Qiskit stopped")):
            window.run_button.click()
            self.wait_for_editor()
        self.assertEqual(
            window.result_summary.text(), "Last run shown. Qiskit run failed: Qiskit stopped. Run again, or select QuikQuak."
        )
        self.assertEqual(window.result_source.text(), "from QuikQuak")
        self.assertEqual(window.results_table.item(0, 0).text(), "11")

        def last_quikquak_run(dialog):
            _, second = dialog.sides
            self.assertEqual(second.picker.currentText(), "Last run")
            self.assertEqual(second.description.text(), "Untitled | Run 1 | QuikQuak | 2 qubits")

        self.compare_states(last_quikquak_run)
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.result_source.text(), "from Qiskit")
        self.assertEqual(window.results_table.item(0, 0).text(), "11")

        def both_simulators(dialog):
            first, second = dialog.sides
            self.assertEqual(first.description.text(), "Untitled | Run 1 | QuikQuak | 2 qubits")
            self.assertEqual(second.description.text(), "Untitled | Run 2 | Qiskit | 2 qubits")
            self.assertEqual(dialog.fidelity_value.text(), "1.0000")

        self.compare_states(both_simulators)

    def test_without_qiskit_the_app_explains_how_to_install_it(self):
        """Without the qiskit package the app opens with QuikQuak selected and still lists Qiskit. Choosing it shows how to install the dependencies and disables Run, and QuikQuak still runs."""
        missing = {name: None for name in [*sys.modules, "qiskit"] if name.partition(".")[0] == "qiskit"}
        with patch.dict(sys.modules, missing):
            sys.modules.pop("quantum_simulator.integrations.adapters.qiskit", None)
            self.dispose_window()
            self.window = window = SimulatorWindow(self.data_directory)
            window.show()
            self.assertEqual(window.simulator_choice.currentText(), "QuikQuak")

            window.simulator_choice.setCurrentText("Qiskit")
            self.assertEqual(
                window.simulator_message.text(),
                "Qiskit needs the qiskit package. To install the project's dependencies, run uv sync --locked"
                " and restart the app, or select QuikQuak.",
            )
            self.assertFalse(window.run_button.isEnabled())
            window.simulator_choice.setCurrentText("QuikQuak")
            self.drop_gate("X", 0, 0)
            window.run_button.click()
            self.wait_for_editor()
            self.assertEqual(window.results_table.item(0, 0).text(), "10")
