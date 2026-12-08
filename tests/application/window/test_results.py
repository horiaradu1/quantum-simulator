"""Inspect run settings, measurements, state comparisons and plots."""

import csv
import gc
import weakref
from threading import Event
from time import perf_counter
from unittest.mock import patch

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QGraphicsSimpleTextItem,
    QMessageBox,
    QTableWidget,
)

from quantum_simulator import Circuit, MatrixGate, PlacedGate, RunSettings, run
from quantum_simulator.application.circuit_run import run_circuit_file
from quantum_simulator.gui import result_tools
from quantum_simulator.gui.basis_inputs_dialog import (
    MAX_BASIS_TABLE_QUBITS,
    BasisInputsDialog,
)
from quantum_simulator.gui.channel_dialog import ChannelDialog
from quantum_simulator.gui.qubit_dialogs import QubitStateDialog
from quantum_simulator.gui.result_tools import CompareStatesDialog, MatrixViewer
from quantum_simulator.gui.shot_plots import ShotPlotsDialog
from quantum_simulator.gui.tomography_dialog import TomographyDialog
from quantum_simulator.serialization.circuit_file import (
    load_circuit,
    save_circuit,
    shared_circuits,
)

from .case import TEST_CIRCUITS, WindowTestCase


class TestBasisInputs(WindowTestCase):
    """Inspect every computational-basis input from the Results panel."""

    def test_basis_sweep_preserves_editor_result_and_shows_phase(self):
        """Each input gets its own output column, including relative phases, while the editor keeps its run."""
        window = self.window
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        self.drop_gate("S", 2, 1)
        window.initial_state.setValue(2)
        window.run_button.click()
        self.wait_for_editor()
        snapshot = window.session.results.current

        def inspect(dialog):
            try:
                self.wait_for_comparison(dialog)
                table = dialog.table
                self.assertEqual(table.horizontalHeaderItem(2).text(), "In 10")
                self.assertEqual(table.verticalHeaderItem(3).text(), "Out 11")
                probabilities = [
                    [table.item(row, column).text() for column in range(4)] for row in range(4)
                ]
                self.assertEqual(probabilities, [
                    ["50.00%", "0.00%", "50.00%", "0.00%"],
                    ["0.00%", "50.00%", "0.00%", "50.00%"],
                    ["0.00%", "50.00%", "0.00%", "50.00%"],
                    ["50.00%", "0.00%", "50.00%", "0.00%"],
                ])
                dialog.view.setCurrentText("Amplitude")
                self.assertEqual(table.item(3, 0).text(), "0.0000+0.7071i")
                self.assertEqual(table.item(3, 2).text(), "0.0000-0.7071i")
            finally:
                dialog.reject()

        with patch.object(BasisInputsDialog, "exec", inspect):
            window.basis_inputs_button.click()
        self.assertEqual(window.initial_state.text(), "10")
        self.assertIs(window.session.results.current, snapshot)
        self.assertIsNone(window.session.results.previous)

    def test_noisy_density_sweep_and_size_limit(self):
        """A noisy density sweep shows exact probabilities for both inputs and an oversized table is disabled."""
        window = self.window
        window.qubit_count.setValue(1)
        self.drop_gate("X", 0, 0)
        window.simulation_mode.setCurrentIndex(window.simulation_mode.findData(True))
        window.noise_probability.setValue(0.25)

        def inspect(dialog):
            try:
                self.wait_for_comparison(dialog)
                self.assertEqual(dialog.view.count(), 1)
                self.assertEqual(dialog.table.item(0, 0).text(), "25.00%")
                self.assertEqual(dialog.table.item(0, 1).text(), "75.00%")
            finally:
                dialog.reject()

        with patch.object(BasisInputsDialog, "exec", inspect):
            window.basis_inputs_button.click()
        window.qubit_count.setValue(MAX_BASIS_TABLE_QUBITS + 1)
        self.assertFalse(window.basis_inputs_button.isEnabled())
        self.assertIn(f"{MAX_BASIS_TABLE_QUBITS} qubits", window.basis_inputs_button.toolTip())


class TestRunSettings(WindowTestCase):
    """Choose the simulation, noise and measurement basis, and keep them with the circuit."""

    def test_density_run_measured_in_plus_minus_basis_and_reopened(self):
        """A density-matrix run shows only probabilities and can measure in the +/- basis, and both settings are saved with the file."""
        window = self.window
        window.simulation_mode.setCurrentIndex(window.simulation_mode.findData(True))
        window.measure_basis.setCurrentIndex(window.measure_basis.findData("hadamard"))
        window.circuit_view.gate_dropped.emit("H", 0, 0)
        window.circuit_view.gate_dropped.emit("CNOT", 1, 0)
        window.circuit_view.gate_dropped.emit("CNOT", 1, 1)
        window.run_button.click()
        self.wait_for_editor()

        table = window.results_table
        self.assertTrue(table.isColumnHidden(1))
        rows = [(table.item(row, 0).text(), table.item(row, 2).text()) for row in range(table.rowCount())]
        self.assertEqual(rows, [("00", "50.00%"), ("11", "50.00%")])
        # H on both qubits leaves this Bell pair unchanged, so its +/- outcomes agree too.
        window.measure_button.click()
        self.assertIn(table.item(0, 0).text(), ("00", "11"))
        self.assertRegex(window.result_summary.text(), r"^Measured \|(\+\+|--)> in \+/- basis")

        path = self.data_directory / "density.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            window.save_action.trigger()
        window.new_circuit_action.trigger()
        self.assertFalse(window.simulation_mode.currentData())
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            window.open_action.trigger()
        self.assertTrue(window.simulation_mode.currentData())
        self.assertEqual(window.measure_basis.currentData(), "hadamard")

    def test_matrix_viewer_traces_out_unchecked_qubits(self):
        """On a Bell pair the viewer shows the 4x4 matrix with purity 1, and unchecking q1 shows q0 alone as I/2 with purity 0.5."""
        window = self.window
        window.circuit_view.gate_dropped.emit("H", 0, 0)
        window.circuit_view.gate_dropped.emit("CNOT", 1, 0)
        window.circuit_view.gate_dropped.emit("CNOT", 1, 1)
        window.run_button.click()
        self.wait_for_editor()
        seen = {}

        def inspect(dialog):
            table = dialog.findChild(QTableWidget)
            seen["full"] = (table.rowCount(), dialog.purity_label.text())
            dialog.qubit_boxes[1].setChecked(False)
            seen["q0"] = (table.rowCount(), table.item(0, 0).text(), table.item(0, 1).text(), dialog.purity_label.text())
            seen["title"] = dialog.windowTitle()
            dialog.qubit_boxes[0].setChecked(False)
            seen["none"] = (table.rowCount(), dialog.purity_label.text())
            return QDialog.DialogCode.Accepted

        with patch.object(MatrixViewer, "exec", inspect):
            window.matrix_button.click()
        self.assertEqual(seen["full"], (4, "Purity Tr(rho^2) = 1.0000"))
        self.assertEqual(seen["q0"], (2, "0.5", "0", "Purity Tr(rho^2) = 0.5000"))
        self.assertEqual(seen["title"], "Reduced density matrix of q0")
        self.assertEqual(seen["none"], (0, "Choose at least one qubit."))

    def test_inspect_matrix_and_wire_probabilities(self):
        """The density matrix and wire probabilities follow a measurement of q1 and then of every wire, and clear after an edit."""
        window = self.window
        window.circuit_view.gate_dropped.emit("H", 0, 0)
        window.circuit_view.gate_dropped.emit("S", 1, 0)
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(self.wire_results(), ["50% 0 | 50% 1", "0"])

        def inspect(dialog):
            table = dialog.findChild(QTableWidget)
            self.assertEqual(table.rowCount(), 4)
            self.assertEqual((table.verticalHeaderItem(0).text(), table.horizontalHeaderItem(2).text()), ("<00|", "|10>"))
            self.assertEqual(table.item(0, 2).text(), "-0.5i")
            self.assertEqual(table.item(0, 2).toolTip(), "<00|rho|10>")
            # The product 1 * 0 leaves this entry at -0, which is shown as 0.
            self.assertEqual(table.item(0, 1).text(), "0")
            return QDialog.DialogCode.Accepted

        with patch.object(MatrixViewer, "exec", inspect):
            window.matrix_button.click()
        self.click_wire_label(1)
        window.measure_button.click()
        self.assertIn("Measured q1 = 0", window.result_summary.text())
        self.assertEqual(window.results_table.rowCount(), 2)
        self.click_wire_label(1)
        window.measure_button.click()
        measured = window.results_table.item(0, 0).text()
        self.assertEqual(self.wire_results(), list(measured))
        window.clear_button.click()
        self.assertEqual(self.wire_results(), [None, None])
        window.qubit_count.setValue(6)
        window.run_button.click()
        self.wait_for_editor()
        window.matrix_button.click()
        self.assertIn("up to 5", window.result_summary.text())

    def test_run_shows_each_wire_starting_state(self):
        """Starting bits shown on the wires stay through settings changes and clear on wire or gate edits."""
        window = self.window
        window.initial_state.setValue(0b10)
        window.circuit_view.gate_dropped.emit("X", 0, 1)
        window.run_button.click()
        self.wait_for_editor()

        def starting_states():
            view = window.circuit_view
            texts = {}
            for item in view.scene().items():
                if isinstance(item, QGraphicsSimpleTextItem) and item.text() in ("|0>", "|1>"):
                    texts[round(item.sceneBoundingRect().center().y())] = item.text()
            return [texts.get(round(view.label_center(wire).y())) for wire in range(2)]

        self.assertEqual(starting_states(), ["|1>", "|0>"])
        window.initial_state.setValue(0)
        window.simulation_mode.setCurrentIndex(1)
        window.noise_probability.setValue(0.1)
        self.assertEqual(starting_states(), ["|1>", "|0>"])
        self.assertEqual(self.wire_results(), ["1", "1"])
        self.assertEqual(window.results_table.item(0, 0).text(), "11")
        self.assertTrue(window.result_summary.text().startswith("Last run"))
        self.assertFalse(window.measure_button.isEnabled())
        self.assertTrue(window.matrix_button.isEnabled())

        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(starting_states(), ["|0>", "|0>"])
        self.assertEqual(len(window.results_table.item(0, 0).text()), 2)
        self.assertFalse(window.result_summary.text().startswith("Last run"))

        for edit in (
            lambda: window.qubit_count.setValue(3),
            lambda: window.qubit_count.setValue(2),
            lambda: self.drop_gate("H", 1, 0),
            lambda: self.right_click_cell(1, 0),
        ):
            edit()
            self.assertEqual(starting_states(), [None, None])
            self.assertEqual(self.wire_results(), [None] * window.qubit_count.value())
            self.assertEqual(window.results_table.rowCount(), 0)
            self.assertFalse(window.matrix_button.isEnabled())
            window.run_button.click()
            self.wait_for_editor()

    def test_wire_returned_to_zero_reads_zero(self):
        """After two Hadamards, q0 shows 0 despite rounding errors."""
        window = self.window
        for step, wire in ((0, 0), (0, 1), (1, 0)):
            window.circuit_view.gate_dropped.emit("H", step, wire)
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(self.wire_results(), ["0", "50% 0 | 50% 1"])

    def test_mode_switch_preserves_loaded_noise(self):
        """Changing only the simulation mode keeps a small noise probability through save, reopen and run."""
        circuit = Circuit(1, "0", (PlacedGate(0, "X", (0,)),))
        path = self.data_directory / "small-noise.json"
        save_circuit(path, circuit, RunSettings(p=0.0004))
        window = self.window
        window._open_circuit(path)
        window.simulation_mode.setCurrentIndex(1)
        window.save_action.trigger()
        self.assertEqual(load_circuit(path)[1], RunSettings(p=0.0004, density=True))
        window.new_circuit_action.trigger()
        window._open_circuit(path)
        window.run_button.click()
        self.wait_for_editor()
        assert_allclose(window.session.result.probabilities, [0.0004, 0.9996])

    def test_noisy_state_vector_run_is_labelled(self):
        """Flip marks show the last noisy run, follow the saved idle-noise setting, and clear on a gate edit."""
        window = self.window
        window.qubit_count.setValue(2)
        self.assertFalse(window.idle_noise.isEnabled())
        self.assertFalse(window.idle_noise.isChecked())
        window.noise_probability.setValue(1)
        window.idle_noise.click()
        window.circuit_view.gate_dropped.emit("X", 0, 0)

        def noise_marks():
            items = window.circuit_view.scene().items()
            return [item.text() for item in items if isinstance(item, QGraphicsSimpleTextItem) and item.text() == "XZ"]

        # X makes |10>. The certain bit flips give |01>, which a phase flip on q1 negates.
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.results_table.item(0, 0).text(), "01")
        self.assertIn("4 flips", window.result_summary.text())
        self.assertEqual(noise_marks(), ["XZ", "XZ"])

        # With idle noise off, q1 is left alone and the bit flip on q0 returns |00>.
        window.idle_noise.click()
        self.assertEqual(noise_marks(), ["XZ", "XZ"])
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.results_table.item(0, 0).text(), "00")
        self.assertIn("2 flips", window.result_summary.text())
        self.assertEqual(noise_marks(), ["XZ"])

        window.circuit_view.gate_dropped.emit("H", 1, 0)
        self.assertEqual(noise_marks(), [])

        window.idle_noise.click()
        path = self.data_directory / "noisy.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            window.save_action.trigger()
        window.new_circuit_action.trigger()
        self.assertFalse(window.idle_noise.isChecked())
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            window.open_action.trigger()
        self.assertTrue(window.idle_noise.isChecked())
        self.assertTrue(window.idle_noise.isEnabled())

    def test_seed_replays_a_noisy_run(self):
        """A random run shows its seed, and typing that seed replays the run and saves it with the circuit."""
        window = self.window
        window.noise_probability.setValue(0.5)
        window.circuit_view.gate_dropped.emit("H", 0, 0)
        window.circuit_view.gate_dropped.emit("X", 1, 1)
        run_position = window.run_button.pos()
        window.run_button.click()
        self.wait_for_editor()
        seed = str(window.session.results.current.settings.seed)
        self.assertEqual(window.seed.text(), "")
        self.assertEqual(window.last_seed_label.text(), seed)
        self.assertGreater(window.last_seed_label.x(), window.seed.geometry().right())
        self.assertGreater(window.run_button.x(), window.last_seed_label.geometry().right())
        self.assertGreater(window.measure_basis.x(), window.run_button.geometry().right())
        self.assertEqual(window.run_button.geometry().center().y(), window.seed.geometry().center().y())
        self.assertEqual(window.qubit_count.geometry().center().y(), window.run_button.geometry().center().y())
        self.assertLess(window.initial_state.geometry().right(), window.seed.x())
        self.assertLess(window.run_button.y(), window.simulation_mode.y())
        self.assertEqual(window.run_button.pos(), run_position)
        self.assertNotIn("seed", window.result_summary.text())
        flips = window.session.noise_flips
        amplitudes = window.session.result.amplitudes

        QTest.keyClicks(window.seed, seed)
        self.assertEqual(window.last_seed_label.text(), seed)
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.last_seed_label.text(), "")
        self.assertEqual(window.session.noise_flips, flips)
        assert_array_equal(window.session.result.amplitudes, amplitudes)

        path = self.data_directory / "seeded.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            window.save_action.trigger()
        window.new_circuit_action.trigger()
        self.assertEqual(window.seed.text(), "")
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            window.open_action.trigger()
        self.assertEqual(window.seed.text(), seed)


class TestResultPlots(WindowTestCase):
    """Inspect Bloch states and run shot batches through the desktop controls."""

    def test_select_qubit_and_measure_with_bloch_sphere_open(self):
        """The Bloch sphere switches between an entangled wire and a pure wire, then shows the measured state."""
        window = self.window
        window.seed.setText("7")
        window.qubit_count.setValue(3)
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        window.run_button.click()
        self.wait_for_editor()

        sphere = window.bloch_sphere
        window.result_tabs.setCurrentWidget(sphere)
        self.assertTrue(sphere.canvas.isVisible())
        self.assertEqual(sphere.coordinates.text(), "X 0.000   Y 0.000   Z 0.000")
        sphere.wire.setCurrentText("q2")
        self.assertEqual(sphere.coordinates.text(), "X 0.000   Y 0.000   Z 1.000")
        sphere.wire.setCurrentText("q0")
        self.click_wire_label(0)
        window.measure_button.click()
        bit = window.result_summary.text().removeprefix("Measured q0 = ")[0]
        self.assertEqual(sphere.coordinates.text(), f"X 0.000   Y 0.000   Z {1 - 2 * int(bit):.3f}")

        self.right_click_cell(0, 0)
        self.assertFalse(sphere.canvas.isVisible())
        self.assertFalse(sphere.wire.isEnabled())

    def test_shot_plot_compares_bell_outcomes(self):
        """The shot plot shows exact and sampled Bell probabilities, repeats the counts for a typed seed, and keeps the editor result."""
        window = self.window
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        window.run_button.click()
        self.wait_for_editor()
        original = window.session.result

        def run_shots(dialog):
            dialog.run_button.click()
            deadline = perf_counter() + 5
            while not dialog.run_button.isEnabled() and perf_counter() < deadline:
                QTest.qWait(10)
            self.assertTrue(dialog.run_button.isEnabled())
            axes, = dialog.canvas.figure.axes
            return axes

        def run_and_inspect(dialog):
            dialog.show()
            self.assertEqual(dialog.seed.text(), "")
            dialog.shots.setValue(40)
            dialog.seed.setText("7")
            axes = run_shots(dialog)
            self.assertEqual(dialog.summary.text(), "40 shots | Seed 7")
            exact, observed = axes.containers
            assert_allclose([bar.get_height() for bar in exact], [0.5, 0.5])
            self.assertAlmostEqual(sum(bar.get_height() for bar in observed), 1)
            labels = [label.get_text() for label in axes.get_xticklabels()]
            for label, bits, bar in zip(labels, ("00", "11"), observed):
                self.assertEqual(label, f"{bits} ({round(40 * bar.get_height())})")
            self.assertEqual([label.get_text() for label in run_shots(dialog).get_xticklabels()], labels)
            dialog.reject()

        with patch.object(ShotPlotsDialog, "exec", run_and_inspect):
            window.shot_plots_button.click()
        self.assertIs(window.session.result, original)
        self.assertTrue(window.measure_button.isEnabled())


class TestMeasureAndCompare(WindowTestCase):
    """Choose wires to measure on the circuit, and compare current, previous and imported results by fidelity."""

    def run_bell_pair_and_plus(self):
        """Prepare a Bell pair on q0 and q1, with q2 independently in |+>."""
        self.window.qubit_count.setValue(3)
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        self.drop_gate("H", 0, 2)
        self.window.run_button.click()
        self.wait_for_editor()

    def test_measure_one_bell_wire_chosen_on_the_circuit(self):
        """Wires clicked on the circuit are listed top to bottom, and measuring only q0 settles both Bell wires while q2 stays at 50%."""
        window = self.window
        self.run_bell_pair_and_plus()
        result = window.session.result
        self.assertEqual(window.measure_button.text(), "&Measure all")
        self.click_wire_label(2)
        self.assertEqual(window.measure_button.text(), "&Measure q2")
        self.click_wire_label(0)
        self.assertEqual(window.measure_button.text(), "&Measure q0, q2")
        self.click_wire_label(2)
        self.assertEqual(window.measure_button.text(), "&Measure q0")
        self.assertIs(window.session.result, result)
        self.assertEqual(window.results_table.rowCount(), 4)

        window.measure_button.click()
        summary = window.result_summary.text()
        self.assertRegex(summary, r"^Measured q0 = [01] in 0/1 basis$")
        bit = summary.removeprefix("Measured q0 = ")[0]
        self.assertEqual(self.wire_results(), [bit, bit, "50% 0 | 50% 1"])
        self.assertEqual(self.wire_shots(), {0: f"Measured {bit} (0/1)"})

        self.click_wire_label(0)
        self.assertEqual(window.measure_button.text(), "&Measure all")

        window.measure_button.click()
        self.assertEqual(set(self.wire_shots()), {0, 1, 2})
        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(self.wire_shots(), {})

    def test_wire_choice_lasts_until_a_new_circuit(self):
        """Wires chosen with the keyboard stay chosen through runs and measurements, drop a removed wire, and reset on New circuit."""
        window = self.window
        self.run_bell_pair_and_plus()
        for key in (Qt.Key.Key_Down, Qt.Key.Key_Space, Qt.Key.Key_Down, Qt.Key.Key_Space):
            QTest.keyClick(window.circuit_view, key)
        self.assertEqual(window.measure_button.text(), "&Measure q1, q2")

        window.run_button.click()
        self.wait_for_editor()
        self.assertEqual(window.measure_button.text(), "&Measure q1, q2")
        window.measure_button.click()
        first = window.result_summary.text()
        window.measure_button.click()
        self.assertEqual(window.result_summary.text(), first)

        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Ok):
            window.qubit_count.setValue(2)
        self.assertEqual(window.measure_button.text(), "&Measure q1")
        window.new_circuit_action.trigger()
        self.assertEqual(window.measure_button.text(), "&Measure all")

    def test_changing_sources_during_a_comparison_computes_only_the_last_choice(self):
        """While a fidelity calculation runs, only the last chosen pair of states is computed next."""
        window = self.window
        self.drop_gate("H", 0, 0)
        for _ in range(2):
            window.run_button.click()
            self.wait_for_editor()

        started, release = Event(), Event()
        compared = []

        def slow_fidelity(first, second):
            started.set()
            release.wait(5)
            compared.append((first, second))
            return 1.0

        def switch_sources(dialog):
            first, second = dialog.sides
            try:
                self.assertTrue(started.wait(5))
                for source in ("Current result", "Previous result", "Current result"):
                    first.picker.setCurrentIndex(first.picker.findText(source))
                release.set()
                self.wait_for_comparison(dialog)
                current = dialog.snapshot(second).state
                # The opening comparison was already running. Of the three choices, only the last ran.
                self.assertEqual(len(compared), 2)
                self.assertIs(compared[-1][0], current)
                self.assertEqual(dialog.fidelity_value.text(), "1.0000")
            finally:
                release.set()
                dialog.reject()

        with (
            patch("quantum_simulator.gui.result_tools.fidelity", slow_fidelity),
            patch.object(CompareStatesDialog, "exec", switch_sources),
        ):
            window.compare_button.click()

    def test_compare_previous_and_current_results(self):
        """Compare states pairs the current result with the previous run or the state before a measurement, and a measured Bell pair has fidelity 0.5 with the original."""
        window = self.window
        self.drop_gate("H", 0, 0)
        window.run_button.click()
        self.wait_for_editor()

        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)

        def last_run_only(dialog):
            first, second = dialog.sides
            self.assertEqual(first.picker.currentIndex(), -1)
            self.assertEqual(second.picker.currentText(), "Last run")
            self.assertEqual(second.description.text(), "Untitled | Run 1 | QuikQuak | 2 qubits")
            self.assertEqual(dialog.fidelity_value.text(), "-")

        self.compare_states(last_run_only)
        window.run_button.click()
        self.wait_for_editor()

        def runs(dialog):
            first, second = dialog.sides
            self.assertEqual((first.picker.currentText(), second.picker.currentText()), ("Previous result", "Current result"))
            self.assertEqual(first.description.text(), "Untitled | Run 1 | QuikQuak | 2 qubits")
            # |+0> and the Bell pair overlap by 1/2, so the fidelity is 1/4.
            self.assertEqual(dialog.fidelity_value.text(), "0.2500")

        self.compare_states(runs)
        self.click_wire_label(0)
        window.measure_button.click()
        bit = window.result_summary.text().removeprefix("Measured q0 = ")[0]

        def measurement(dialog):
            first, second = dialog.sides
            self.assertEqual(first.description.text(), "Untitled | Run 2 | QuikQuak | 2 qubits")
            self.assertEqual(second.description.text(), f"Untitled | Run 2 | QuikQuak | 2 qubits | after measuring q0 = {bit}")
            self.assertEqual(dialog.fidelity_value.text(), "0.5000")

        self.compare_states(measurement)

    def test_compare_with_imported_circuits(self):
        """Comparing with an imported circuit uses its saved settings once, and a different qubit count leaves the editor result intact."""
        window = self.window
        window._add_definition(MatrixGate("Rot", [[0, 1], [1, 0]]))
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        window.run_button.click()
        self.wait_for_editor()
        current, gates = window.session.results.current, list(window.session.gates)

        # This file's Rot is H, not the editor's X.
        noisy_rotation = Circuit(1, "1", (PlacedGate(0, "Rot", (0,)),), definitions=(MatrixGate("Rot", np.array([
            [1, 1],
            [1, -1],
        ]) / np.sqrt(2)),))
        settings = RunSettings(seed=3, p=0.5)
        rotation_file = self.data_directory / "noisy rotation.json"
        save_circuit(rotation_file, noisy_rotation, settings)
        imported = []

        def compare_imports(dialog):
            first, second = dialog.sides
            self.assertEqual(first.picker.currentIndex(), -1)
            self.assertEqual(second.picker.currentText(), "Current result")
            self.import_circuit(dialog, first, "")
            self.assertEqual(first.picker.currentIndex(), -1)

            self.import_circuit(dialog, first, str(shared_circuits()["bell"]))
            self.assertEqual(first.picker.currentText(), "Imported bell")
            self.assertEqual(dialog.fidelity_value.text(), "1.0000")

            self.import_circuit(dialog, first, str(rotation_file))
            self.assertEqual(first.description.text(), "noisy rotation | imported | QuikQuak | 1 qubit | noisy state vector, seed 3")
            assert_array_equal(dialog.snapshot(first).state.amplitudes, run(noisy_rotation, settings).amplitudes)
            self.assertEqual(dialog.fidelity_value.text(), "-")
            self.assertIn("A has 1 qubit and B has 2 qubits", dialog.status.text())

            for label in ("Imported bell", "Imported noisy rotation"):
                first.picker.setCurrentIndex(first.picker.findText(label))
                self.wait_for_comparison(dialog)
            self.assertEqual(runs.call_count, 2)

            self.import_circuit(dialog, first, str(TEST_CIRCUITS / "overlapping_gates.json"))
            self.assertIn("Could not import overlapping_gates.json", dialog.status.text())
            self.assertEqual(first.picker.currentText(), "Imported noisy rotation")
            imported.append(weakref.ref(dialog.snapshot(first).state))

        with patch.object(result_tools, "run_circuit_file", wraps=run_circuit_file) as runs:
            self.compare_states(compare_imports)

        gc.collect()
        self.assertIsNone(imported[0]())
        self.assertEqual(window.session.gates, gates)
        self.assertEqual(window.session.library.matrix("Rot")[0, 1], 1)
        self.assertIs(window.session.results.current, current)
        self.assertIsNotNone(window.session.result)


class TestSuperpositionAndChannels(WindowTestCase):
    """Use the superposition, noise channel and tomography dialogs."""

    def test_superposed_bell_pair_with_amplitude_damping(self):
        """q0 = 0.6|0> + 0.8|1> through CNOT gives 36% 00 and 64% 11, and damping q1 turns 11 into 10."""
        window = self.window
        self.drop_gate("CNOT", 0, 0)
        self.drop_gate("CNOT", 0, 1)

        def type_amplitudes(dialog):
            dialog.table.item(0, 1).setText("0.6")
            dialog.table.item(0, 2).setText("0.8")
            dialog.accept()
            return dialog.result()

        with patch.object(QubitStateDialog, "exec", type_amplitudes):
            window.superposition_button.click()
        self.assertEqual(window.superposition_button.text(), "Su&perposition (1)...")
        self.assertFalse(window.basis_inputs_button.isEnabled())
        window.run_button.click()
        self.wait_for_editor()
        assert_allclose(window.session.result.probabilities, [0.36, 0, 0, 0.64], atol=1e-12)
        self.assertEqual(self.hover_tooltips("|psi>"), ["q0 starts in (0.6)|0> + (0.8)|1>"])

        def add_damping(dialog):
            dialog.add_button.click()
            dialog.table.cellWidget(0, 0).setCurrentIndex(2)
            kind = dialog.table.cellWidget(0, 3)
            kind.setCurrentIndex(kind.findData("amplitude_damping"))
            dialog.table.item(0, 5).setText("pi/2")
            dialog.accept()
            return dialog.result()

        with patch.object(ChannelDialog, "exec", add_damping):
            window.channels_button.click()
        self.assertEqual(window.channels_button.text(), "Noise channels (1)...")
        self.assertFalse(window.run_button.isEnabled())
        window.simulation_mode.setCurrentIndex(1)
        window.run_button.click()
        self.wait_for_editor()
        assert_allclose(window.session.result.probabilities, [0.36, 0, 0.64, 0], atol=1e-12)

    def test_tomography_of_the_last_run_and_a_shot_sweep(self):
        """Tomography... rebuilds the Bell pair from the last run and plots a shot sweep of an example state."""
        window = self.window
        self.drop_gate("H", 0, 0)
        self.drop_gate("CNOT", 1, 0)
        self.drop_gate("CNOT", 1, 1)
        window.run_button.click()
        self.wait_for_editor()

        opened = []

        def rebuild_and_sweep(dialog):
            opened.append(dialog)
            dialog.second.setCurrentIndex(dialog.second.findData(1))
            result = dialog.run_tomography()
            self.assertGreater(result.fidelity(window.session.result), 0.95)
            self.assertIn("Fidelity", dialog.output.toPlainText())
            self.assertIn("purity of A = 0.5", dialog.output.toPlainText())

            dialog.source.setCurrentIndex(dialog.source.findData("Classical mixture"))
            dialog.sweep_counts.setText("100, 1000")
            dialog.repeats.setValue(3)
            self.assertEqual([point.shots for point in dialog.run_sweep()], [100, 1000])
            self.assertEqual(len(dialog.canvas.figure.axes), 2)
            return QDialog.DialogCode.Accepted.value

        with patch.object(TomographyDialog, "exec", rebuild_and_sweep):
            window.tomography_button.click()
        self.assertEqual(len(opened), 1)


class TestResultExport(WindowTestCase):
    """Save the shown result as a CSV file."""

    def test_export_results_as_csv(self):
        """Export CSV saves each nonzero outcome with its amplitude, probability and phase, and only probabilities for a density matrix."""
        window = self.window
        window.qubit_count.setValue(1)
        self.assertFalse(window.export_results_button.isEnabled())
        self.drop_gate("H", 0, 0)
        self.drop_gate("S", 1, 0)
        window.run_button.click()
        self.wait_for_editor()

        path = self.data_directory / "results.csv"
        with patch.object(QFileDialog, "exec", return_value=True), patch.object(
            QFileDialog, "selectedFiles", return_value=[str(path)]
        ):
            window.export_results_button.click()
            header, *rows = csv.reader(path.read_text(encoding="utf-8").splitlines())
            self.assertEqual(header, ["State", "Real", "Imag", "Prob", "Phase (deg)"])
            self.assertEqual([row[0] for row in rows], ["|0>", "|1>"])
            numbers = [[float(cell) for cell in row[1:]] for row in rows]
            assert_allclose(numbers, [[2**-0.5, 0, 0.5, 0], [0, 2**-0.5, 0.5, 90]], atol=1e-9)

            window.simulation_mode.setCurrentIndex(window.simulation_mode.findData(True))
            window.run_button.click()
            self.wait_for_editor()
            window.export_results_button.click()
            self.assertEqual(path.read_text(encoding="utf-8"), "State,Real,Imag,Prob,Phase (deg)\n|0>,,,0.5,\n|1>,,,0.5,\n")
