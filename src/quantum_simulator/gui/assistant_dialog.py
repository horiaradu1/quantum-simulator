"""Chat with a local Ollama model to build circuits and ask questions about the editor's circuit."""

from collections.abc import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QFontDatabase, QKeyEvent, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from ..application.circuit_assistant import (
    CircuitConversation,
    CircuitProposal,
    build_circuit,
    describe_circuit,
)
from ..circuits.circuit import Circuit
from ..integrations.ollama import DEFAULT_URL, OllamaClient
from .hardware_widgets import RequestRunner

_DISCLAIMER = "Model replies can be wrong. Questions use the circuit's ideal computational-basis results."
_NO_MODELS = "No models installed. Run 'ollama pull qwen2.5:7b' in a terminal, then click Refresh models."


class MessageInput(QPlainTextEdit):
    """Ask with Enter and use Shift+Enter for another line of a circuit description."""

    submitted = Signal()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.submitted.emit()
            return
        super().keyPressEvent(event)


class AssistantDialog(QDialog):
    """Build a circuit from a description and open it in the editor, or ask questions about the editor's circuit.

    current_circuit returns the editor's circuit, or None while its initial state is incomplete.
    open_circuit replaces the editor's circuit and returns whether it did.
    """

    def __init__(
        self,
        current_circuit: Callable[[], Circuit | None],
        open_circuit: Callable[[Circuit], bool],
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowTitle("Local AI assistant")
        self.resize(720, 620)
        self._current_circuit = current_circuit
        self._open_circuit = open_circuit
        self._client: OllamaClient | None = None
        self._proposal: CircuitProposal | None = None
        self._conversation: CircuitConversation | None = None
        fixed_font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)

        self.server = QLineEdit(DEFAULT_URL)
        self.server.textEdited.connect(self._clear_models)
        self.refresh_button = QPushButton("&Refresh models")
        self.refresh_button.clicked.connect(self._refresh_models)
        server_row = QHBoxLayout()
        server_row.addWidget(self.server, 1)
        server_row.addWidget(self.refresh_button)
        self.model = QComboBox()
        self.model.currentIndexChanged.connect(self._update_buttons)
        form = QFormLayout()
        form.addRow("Ollama server", server_row)
        form.addRow("Model", self.model)

        self.build_button = QPushButton("&Build circuit")
        self.build_button.clicked.connect(self._build)
        self.open_button = QPushButton("&Open last proposal in editor")
        self.open_button.clicked.connect(self._open_proposal)

        self.transcript = QPlainTextEdit()
        self.transcript.setReadOnly(True)
        self.transcript.setFont(fixed_font)
        self.transcript.zoomIn(2)
        self.question = MessageInput()
        self.question.zoomIn(2)
        self.question.setFixedHeight(self.question.fontMetrics().lineSpacing() * 2 + 14)
        self.question.setTabChangesFocus(True)
        self.question.setToolTip("Enter to ask. Shift+Enter for a new line.")
        prompt_label = QLabel("&Message")
        prompt_label.setBuddy(self.question)
        self.question.textChanged.connect(self._update_buttons)
        self.question.submitted.connect(self._ask)
        self.ask_button = QPushButton("As&k")
        self.ask_button.setDefault(True)
        self.ask_button.clicked.connect(self._ask)
        question_row = QHBoxLayout()
        question_row.addWidget(self.question, 1)
        question_row.addWidget(self.ask_button)
        question_row.addWidget(self.build_button)
        self.clear_button = QPushButton("Clear chat")
        self.clear_button.clicked.connect(self._clear_chat)
        self.status = QLabel(_DISCLAIMER)
        self.status.setWordWrap(True)
        self._requests = RequestRunner(self, "Ollama", self.status.setText, self._update_buttons)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.transcript, 1)
        chat_actions = QHBoxLayout()
        chat_actions.addWidget(self.open_button)
        chat_actions.addStretch()
        chat_actions.addWidget(self.clear_button)
        layout.addLayout(chat_actions)
        layout.addWidget(prompt_label)
        layout.addLayout(question_row)
        layout.addWidget(self.status)
        layout.addWidget(buttons)
        self._update_buttons()
        self._refresh_models()
        self.question.setFocus()

    @property
    def busy(self) -> bool:
        """Whether a request to Ollama is still running."""
        return self._requests.busy

    def done(self, result: int) -> None:
        """Close without waiting for a running request. Its result is dropped."""
        self._requests.stop()
        super().done(result)

    def _refresh_models(self) -> None:
        client = OllamaClient(self.server.text().strip() or DEFAULT_URL)

        def show(models: list[str]) -> None:
            self._client = client
            selected = self.model.currentText()
            self.model.clear()
            self.model.addItems(models)
            if selected in models:
                self.model.setCurrentText(selected)
            self.status.setText(f"Models installed: {len(models)}." if models else _NO_MODELS)

        self._requests.start("Loading models", client.models, show)

    def _clear_models(self) -> None:
        if self._conversation is not None:
            self._conversation = None
            self.transcript.appendPlainText("\n--- The server changed. New conversation. ---")
        self._client = None
        self.model.clear()
        self._update_buttons()

    def _append_message(self, label: str, message: str, *, multiline: bool = False) -> None:
        cursor = self.transcript.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        if not self.transcript.document().isEmpty():
            cursor.insertText("\n\n")
        bold = QTextCharFormat()
        bold.setFontWeight(QFont.Weight.Bold)
        cursor.insertText(f"{label}:", bold)
        separator = "\n" if multiline else " "
        cursor.insertText(separator + message, QTextCharFormat())
        self.transcript.setTextCursor(cursor)
        self.transcript.ensureCursorVisible()

    def _build(self) -> None:
        client, model = self._client, self.model.currentText()
        description = self.question.toPlainText().strip()

        def request() -> tuple[CircuitProposal, str]:
            proposal = build_circuit(client, model, description)
            return proposal, describe_circuit(proposal.circuit)

        def show(result: tuple[CircuitProposal, str]) -> None:
            self._proposal, circuit_text = result
            self._append_message("You", description)
            self._append_message("Proposed circuit", circuit_text, multiline=True)
            self.question.clear()
            self.status.setText("Check the circuit, then open it in the editor.")

        self._requests.start("Building the circuit", request, show)

    def _open_proposal(self) -> None:
        if self._open_circuit(self._proposal.circuit):
            self.status.setText("Opened the circuit in the editor.")

    def _ask(self) -> None:
        question = self.question.toPlainText().strip()
        if not self.ask_button.isEnabled():
            return
        circuit = self._current_circuit()
        if circuit is None:
            self.status.setText("Enter a complete initial state in the editor to ask about its circuit.")
            return
        if self._conversation is None or self._conversation.circuit != circuit:
            if self._conversation is not None:
                self.transcript.appendPlainText("\n--- The circuit changed. New conversation. ---")
            self._conversation = CircuitConversation(circuit)
        client, model, conversation = self._client, self.model.currentText(), self._conversation

        def show(answer: str) -> None:
            self._append_message("You", question)
            self._append_message(model, answer)
            self.question.clear()
            self.status.setText(_DISCLAIMER)

        self._requests.start("Thinking", lambda: conversation.ask(client, model, question), show)

    def _clear_chat(self) -> None:
        self._conversation = None
        self._proposal = None
        self.transcript.clear()
        self.question.clear()
        self.status.setText(_DISCLAIMER)
        self._update_buttons()
        self.question.setFocus()

    def _update_buttons(self) -> None:
        idle = not self._requests.busy
        ready = idle and self._client is not None and self.model.count() > 0
        self.server.setEnabled(idle)
        self.refresh_button.setEnabled(idle)
        self.model.setEnabled(idle)
        self.question.setReadOnly(not idle)
        message = self.question.toPlainText().strip()
        self.build_button.setEnabled(ready and bool(message))
        self.clear_button.setEnabled(idle and bool(self.transcript.toPlainText() or message))
        self.open_button.setEnabled(idle and self._proposal is not None)
        self.ask_button.setEnabled(ready and bool(message))
