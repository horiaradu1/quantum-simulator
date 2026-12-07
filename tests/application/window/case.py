"""Shared offscreen window fixture and circuit interactions."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from PySide6.QtCore import QEvent, QMimeData, QPointF, Qt
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QHelpEvent
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QGraphicsSimpleTextItem, QMessageBox, QToolTip

from quantum_simulator.gui.gate_button import GATE_MIME_TYPE
from quantum_simulator.gui.result_tools import CompareStatesDialog
from quantum_simulator.gui.window import SimulatorWindow

TEST_CIRCUITS = Path(__file__).parents[2] / "resources" / "circuits"


def _raise_first(errors):
    if errors:
        raise errors[0]


class WindowTestCase(unittest.TestCase):
    """Open an offscreen simulator window for each test."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        # Qt reports slot exceptions via excepthook. Re-raise them during cleanup so assertions count.
        slot_errors = []
        self.addCleanup(_raise_first, slot_errors)
        collect_errors = patch.object(sys, "excepthook", lambda kind, error, traceback: slot_errors.append(error))
        collect_errors.start()
        self.addCleanup(collect_errors.stop)

        # Discard by default so an unsaved-changes prompt cannot block an offscreen test.
        answer_discard = patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Discard)
        answer_discard.start()
        self.addCleanup(answer_discard.stop)

        data_directory = tempfile.TemporaryDirectory()
        self.addCleanup(data_directory.cleanup)
        self.data_directory = Path(data_directory.name)
        self.window = SimulatorWindow(self.data_directory)
        self.window.show()
        self.addCleanup(self.dispose_window)

    def dispose_window(self):
        if self.window is not None:
            self.window.close()
            self.window.deleteLater()
            self.app.sendPostedEvents(self.window, QEvent.Type.DeferredDelete)
            self.window = None

    def wait_for_editor(self):
        switched = QSignalSpy(self.window.pages.currentChanged)
        self.assertTrue(switched.wait(5000))
        self.assertFalse(self.window.loading_screen.isVisible())

    def drop_gate(self, gate_id, step, wire):
        # Send the events a palette drag delivers, so the canvas's own drop handlers run.
        view = self.window.circuit_view
        mime = QMimeData()
        mime.setData(GATE_MIME_TYPE, gate_id.encode("utf-8"))
        position = QPointF(view.mapFromScene(view.cell_center(step, wire)))
        drag = (Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(view.viewport(), QDragEnterEvent(position, *drag))
        drop = QDropEvent(position, *drag)
        QApplication.sendEvent(view.viewport(), drop)
        self.assertTrue(drop.isAccepted())

    def right_click_cell(self, step, wire):
        view = self.window.circuit_view
        position = view.mapFromScene(view.cell_center(step, wire))
        QTest.mouseClick(view.viewport(), Qt.MouseButton.RightButton, Qt.KeyboardModifier.NoModifier, position)

    def wire_results(self):
        """The 0/1 probabilities shown at the end of each wire, or None for a wire without one."""
        view = self.window.circuit_view
        right_edge = view.mapToScene(view.viewport().rect().topRight()).x()
        labels = {}
        for item in view.scene().items():
            center = item.sceneBoundingRect().center()
            if hasattr(item, "text") and center.x() > right_edge - 150:
                labels[center.y()] = item.text()
        return [labels.get(view.cell_center(0, wire).y()) for wire in range(self.window.qubit_count.value())]

    def click_wire_label(self, wire):
        view = self.window.circuit_view
        position = view.mapFromScene(view.label_center(wire))
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, position)

    def hover_tooltips(self, text):
        """Hover over each circuit label showing text and return the tooltips that appear."""
        view = self.window.circuit_view
        viewport = view.viewport()
        tooltips = []
        for item in view.scene().items():
            if isinstance(item, QGraphicsSimpleTextItem) and item.text() == text:
                position = view.mapFromScene(item.sceneBoundingRect().center())
                QApplication.sendEvent(viewport, QHelpEvent(QEvent.Type.ToolTip, position, viewport.mapToGlobal(position)))
                tooltips.append(QToolTip.text())
                QToolTip.hideText()
        return tooltips

    def wire_shots(self):
        """Return the single-shot labels actually drawn beside each wire."""
        view = self.window.circuit_view
        centers = [view.cell_center(0, wire).y() for wire in range(self.window.qubit_count.value())]
        shots = {}
        for item in view.scene().items():
            if isinstance(item, QGraphicsSimpleTextItem) and item.text().startswith("Measured "):
                y = item.sceneBoundingRect().center().y()
                wire = min(range(len(centers)), key=lambda index: abs(centers[index] - y))
                shots[wire] = item.text()
        return shots

    def wait_for_comparison(self, dialog):
        """Process events until the dialog's import or fidelity calculation on its worker thread finishes."""
        deadline = perf_counter() + 5
        while dialog.busy:
            self.assertLess(perf_counter(), deadline, "The comparison did not finish.")
            QTest.qWait(10)

    def import_circuit(self, dialog, side, path):
        """Choose Import circuit... on one side of a comparison and pick path, or cancel with an empty path."""
        with patch.object(QFileDialog, "getOpenFileName", return_value=(path, "")):
            side.picker.setCurrentIndex(side.picker.findText("Import circuit..."))
        self.wait_for_comparison(dialog)

    def compare_states(self, check):
        """Open Compare states..., let check inspect the dialog once its first comparison finishes, then close it."""
        def inspect_and_close(dialog):
            try:
                self.wait_for_comparison(dialog)
                check(dialog)
            finally:
                dialog.reject()

        with patch.object(CompareStatesDialog, "exec", inspect_and_close):
            self.window.compare_button.click()

    def create_gate(self, dialog_class, action, name, save_to=None):
        """Name a gate in a creation dialog, then press Create, or Create and save... choosing save_to."""
        def fill_and_choose(dialog):
            dialog.name_edit.setText(name)
            if save_to is None:
                return QDialog.DialogCode.Accepted.value
            with patch.object(QFileDialog, "getSaveFileName", return_value=(str(save_to), "")):
                dialog.save_button.click()
            return dialog.result()

        with patch.object(dialog_class, "exec", fill_and_choose):
            action.trigger()
