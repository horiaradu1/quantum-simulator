"""Build a circuit and ask about it through AI > Local assistant, with a scripted model in place of Ollama."""

import json
from time import perf_counter
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtTest import QTest

from quantum_simulator.gui import assistant_dialog
from quantum_simulator.gui.assistant_dialog import AssistantDialog

from .case import WindowTestCase

_BELL_REPLY = json.dumps({
    "qubits": 2,
    "initial_bits": "00",
    "gates": [{"gate": "H", "wires": [0]}, {"gate": "CNOT", "wires": [0, 1]}],
    "explanation": "The result is always 00.",
})


class FakeOllama:
    """One installed model that gives scripted replies and records the messages it was sent."""

    replies: list[str] = []
    requests: list[list[dict]] = []

    def __init__(self, url):
        self.url = url

    def models(self):
        return ["fake-model"]

    def chat(self, model, messages, response_format=None, max_tokens=None):
        self.requests.append(messages)
        return self.replies.pop(0)


class TestLocalAssistant(WindowTestCase):
    """Open a circuit the model built in the editor, then ask about the editor's circuit."""

    def setUp(self):
        super().setUp()
        FakeOllama.replies = [_BELL_REPLY, "q0 and q1 always agree.", "Now |11> has a minus sign."]
        FakeOllama.requests = []
        patcher = patch.object(assistant_dialog, "OllamaClient", FakeOllama)
        patcher.start()
        self.addCleanup(patcher.stop)

    def wait(self, dialog):
        """Process events until the dialog's request has finished."""
        deadline = perf_counter() + 30
        while dialog.busy:
            self.assertLess(perf_counter(), deadline, "The assistant request did not finish.")
            QTest.qWait(10)

    def test_build_a_circuit_then_ask_about_it(self):
        """A built circuit opens in the editor only on request, and questions describe the editor's current circuit."""
        window = self.window

        def use_assistant(dialog):
            try:
                self.wait(dialog)
                self.assertEqual(dialog.model.currentText(), "fake-model")
                dialog.question.setPlainText("Make a Bell pair.")
                dialog.build_button.click()
                self.wait(dialog)
                self.assertIn("2 equally likely measurement outcomes (50% each)", dialog.transcript.toPlainText())
                self.assertNotIn("always 00", dialog.transcript.toPlainText())
                self.assertIn("|11>: amplitude +0.7071", dialog.transcript.toPlainText())
                self.assertEqual(window.session.gates, [])

                dialog.open_button.click()
                gates = [(gate.step, gate.name, gate.wires) for gate in window.session.gates]
                self.assertEqual(gates, [(0, "H", (0,)), (1, "CNOT", (0, 1))])
                self.assertEqual(window.circuit_title.text(), "Circuit: Assistant circuit")

                dialog.question.setPlainText("Why do the wires agree?")
                dialog.ask_button.click()
                self.wait(dialog)
                self.assertIn("fake-model: q0 and q1 always agree.", dialog.transcript.toPlainText())
                document = dialog.transcript.document()
                for label in ("You:", "Proposed circuit:", "fake-model:"):
                    self.assertEqual(document.find(label).charFormat().fontWeight(), QFont.Weight.Bold)
                self.assertLess(document.find("q0 and q1 always agree.").charFormat().fontWeight(), QFont.Weight.Bold)
                self.assertIn("|11>: amplitude +0.7071", FakeOllama.requests[-1][0]["content"])

                window.initial_state.setValue(0b10)
                dialog.question.setPlainText("And now?")
                QTest.keyClick(dialog.question, Qt.Key.Key_Return)
                self.wait(dialog)
                self.assertIn("The circuit changed", dialog.transcript.toPlainText())
                self.assertEqual(len(FakeOllama.requests[-1]), 2)
                self.assertIn("|11>: amplitude -0.7071", FakeOllama.requests[-1][0]["content"])
                dialog.server.selectAll()
                QTest.keyClicks(dialog.server, "http://other-server:11434")
                dialog.refresh_button.click()
                self.wait(dialog)
                FakeOllama.replies.append("On the new server.")
                dialog.question.setPlainText("What is the final state?")
                dialog.ask_button.click()
                self.wait(dialog)
                self.assertEqual(len(FakeOllama.requests[-1]), 2)
                self.assertIn("The server changed", dialog.transcript.toPlainText())
                dialog.clear_button.click()
                self.assertEqual(dialog.transcript.toPlainText(), "")
                self.assertFalse(dialog.open_button.isEnabled())
                FakeOllama.replies.append("A fresh answer.")
                dialog.question.setPlainText("What is the initial state?")
                dialog.ask_button.click()
                self.wait(dialog)
                self.assertEqual(len(FakeOllama.requests[-1]), 2)
            finally:
                dialog.reject()

        with patch.object(AssistantDialog, "exec", use_assistant):
            window.assistant_action.trigger()
