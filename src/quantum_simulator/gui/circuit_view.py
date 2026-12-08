"""Draw the circuit grid, on screen or as an image, and translate clicks and gate drops into wire and step positions.

The wire labels on the left choose which wires Measure acts on.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from math import floor

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QCursor,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QFocusEvent,
    QFont,
    QFontMetricsF,
    QImage,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QResizeEvent,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
    QWidget,
)

from ..application.gate_expressions import format_complex
from ..application.result_history import RecordedMeasurement
from ..circuits.circuit import Circuit, PlacedGate, Superposition, execution_order
from ..circuits.gate_catalog import WireMark, box_text
from ..circuits.gate_library import GateLibrary
from .gate_button import GATE_MIME_TYPE
from .result_labels import WireResult, wire_measurement_labels
from .styles import is_dark, theme_palette

_MIN_STEPS = 8
_WIRE_LABEL_X = 32
_INITIAL_STATE_X = 76
_GRID_LEFT = 96
_GRID_TOP = 32
_GRID_PADDING = 16
_RESULT_WIDTH = 190
_STEP_WIDTH = 86
_WIRE_HEIGHT = 64
_BOX_SIZE = 34
# A box with a second line, such as a rotation's angle, is taller but still leaves a gap between wires.
_TWO_LINE_BOX_HEIGHT = 46
_SECOND_LINE_SIZE = 9
_NAMED_BOX_WIDTH = 62
_LABEL_PADDING = 12
_WIRE_NUMBER_MARGIN = 16
_MAX_BOX_WIDTH = _STEP_WIDTH - 8
_WIRE_LABEL_WIDTH = 46
_WIRE_LABEL_HEIGHT = 30

_NOISE_MARK_HEIGHT = 18
_SELECTION_KEYS = (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter)


@dataclass(frozen=True)
class _CircuitColors:
    """Colors of the circuit canvas and its scene items."""

    canvas: QColor
    grid: QColor
    wire: QColor
    text: QColor
    accent: QColor
    gate: QColor
    noise: QColor
    noise_fill: QColor
    column: QColor


def _circuit_colors(dark: bool) -> _CircuitColors:
    palette = theme_palette(dark)
    role = QPalette.ColorRole
    return _CircuitColors(
        canvas=QColor("#211c2c" if dark else "#fcfbff"),
        grid=QColor("#4b405e" if dark else "#dcd5ee"),
        wire=QColor("#b5aac8" if dark else "#6d647d"),
        text=palette.color(role.Text),
        accent=palette.color(role.Accent),
        gate=palette.color(role.Base),
        noise=QColor("#ffb187" if dark else "#b4441b"),
        noise_fill=QColor("#4a2d26" if dark else "#fff1e8"),
        column=QColor("#362b4c" if dark else "#f4f0ff"),
    )


class CircuitView(QGraphicsView):
    """Display a scrollable circuit, signal edits to the main window, and keep the wires chosen for measurement."""

    cell_clicked = Signal(int, int)
    cell_double_clicked = Signal(int, int)
    cell_removed = Signal(int, int)
    gate_dropped = Signal(str, int, int)
    wire_selection_changed = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        library: GateLibrary | None = None,
        editable: bool = True,
    ):
        super().__init__(parent)
        self._library = library if library is not None else GateLibrary()
        self._editable = editable
        self._n_qubits = 0
        self._wire_results: tuple[WireResult, ...] = ()
        self._wire_measurements: dict[int, str] = {}
        self._initial_bits = ""
        self._initial_superpositions: dict[int, Superposition] = {}
        self._noise_marks: dict[tuple[int, int], str] = {}
        self._steps = _MIN_STEPS
        self._column_count = 0
        self._gates: tuple[PlacedGate, ...] = ()
        self._enclosing_controls: dict[PlacedGate, int] = {}
        self._pending_gate: PlacedGate | None = None
        self._debug_column: int | None = None
        self._is_dragging_gate = False
        self._highlighted_cell: tuple[int, int] | None = None
        self._selected_wires: frozenset[int] = frozenset()
        self._hovered_label: int | None = None
        self._focused_label = 0
        self._shows_label_focus = False

        self._step_header = None
        self._input_header = None
        self._output_header = None
        self._input_column = None
        self._output_column = None
        self.setScene(QGraphicsScene(self))
        self.setObjectName("circuitGrid")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self._dark = is_dark(self.palette())
        self._colors = _circuit_colors(self._dark)
        self.setBackgroundBrush(QBrush(self._colors.canvas))
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setAccessibleName("Circuit grid")
        if editable:
            self.setAccessibleDescription("Up and Down choose a wire label. Space selects it for measurement.")
            self.viewport().setAcceptDrops(True)
            self.viewport().setMouseTracking(True)
        else:
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    @property
    def highlighted_cell(self) -> tuple[int, int] | None:
        """The (step, wire) cell drawn with an outline, or None."""
        return self._highlighted_cell

    @property
    def selected_wires(self) -> tuple[int, ...]:
        """The wires chosen for measurement, top to bottom whatever the click order. None chosen means every wire."""
        return tuple(sorted(self._selected_wires))

    def cell_center(self, step: int, wire: int) -> QPointF:
        """Convert a step and wire into a point in the scrollable scene."""
        return QPointF(
            _GRID_LEFT + (step + 0.5) * _STEP_WIDTH,
            _GRID_TOP + (wire + 0.5) * _WIRE_HEIGHT,
        )

    def label_center(self, wire: int) -> QPointF:
        """The scene point of a wire's q label, which selects the wire for measurement."""
        return QPointF(self.mapToScene(QPoint()).x() + _WIRE_LABEL_X, self.cell_center(0, wire).y())

    def toggle_wire(self, wire: int) -> None:
        """Add a wire to the measurement selection, or remove it if it is already selected."""
        self._select_wires(self._selected_wires ^ {wire})

    def clear_wire_selection(self) -> None:
        self._select_wires(())

    def _select_wires(self, wires: Iterable[int]) -> None:
        selection = frozenset(wires)
        if selection != self._selected_wires:
            self._selected_wires = selection
            self._draw_circuit(self._steps)
            self.wire_selection_changed.emit()

    def render_circuit(
        self,
        *,
        n_qubits: int,
        gates: Sequence[PlacedGate],
        column_count: int = 0,
        pending_gate: PlacedGate | None = None,
        enclosing_controls: dict[PlacedGate, int] | None = None,
    ) -> None:
        """Draw the gates. pending_gate is a gate still waiting for wires, drawn on the wires chosen so far.

        A smaller register drops the selected wires it no longer has.
        """
        if self._n_qubits != n_qubits:
            self._wire_results = ()
            self._wire_measurements = {}
            self._initial_bits = ""
            self._initial_superpositions = {}
            self._noise_marks = {}
        self._n_qubits = n_qubits
        self._focused_label = min(self._focused_label, max(n_qubits - 1, 0))
        self._column_count = column_count
        self._gates = tuple(gates)
        self._enclosing_controls = enclosing_controls or {}
        self._pending_gate = pending_gate
        self._draw_circuit(self._step_count())
        self._highlight_under_cursor()
        self._select_wires(wire for wire in self._selected_wires if wire < n_qubits)

    def set_noise_flips(self, flips: Iterable[tuple[PlacedGate, dict[int, str]]]) -> None:
        """Mark each flip a noisy run drew on the column line where it happened, or clear the marks."""
        order = {gate: position for position, gate in enumerate(execution_order(self._gates))}
        marks: dict[tuple[int, int], str] = {}
        for gate, gate_flips in flips:
            for wire, drawn in gate_flips.items():
                wire_gate_runs_later = any(
                    other.step == gate.step and wire in other.wires and order[other] > order[gate]
                    for other in self._gates
                )
                line = gate.step if wire_gate_runs_later else gate.step + 1
                marks[line, wire] = marks.get((line, wire), "") + drawn
        if marks != self._noise_marks:
            self._noise_marks = marks
            self._draw_circuit(self._step_count())
            self._highlight_under_cursor()

    def set_initial_state(self, bits: str, superpositions: Iterable[Superposition] = ()) -> None:
        """Show the state each wire started in: its bit, or |psi> for a wire in a superposition."""
        chosen = {superposition.wire: superposition for superposition in superpositions}
        if bits != self._initial_bits or chosen != self._initial_superpositions:
            self._initial_bits = bits
            self._initial_superpositions = chosen
            self._draw_circuit(self._step_count())
            self._highlight_under_cursor()

    def set_wire_results(self, labels: Sequence[WireResult], measurement: RecordedMeasurement | None = None) -> None:
        """Show the reduced states, Z-basis marginals and latest shot on their wires."""
        values = tuple(labels)
        shots = wire_measurement_labels(measurement)
        if values != self._wire_results or shots != self._wire_measurements:
            self._wire_results = values
            self._wire_measurements = shots
            self._draw_circuit(self._step_count())
            self._highlight_under_cursor()

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and hasattr(self, "_colors"):
            dark = is_dark(self.palette())
            if dark != self._dark:
                self._dark = dark
                self._colors = _circuit_colors(dark)
                self.setBackgroundBrush(QBrush(self._colors.canvas))
                self._draw_circuit(self._steps)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        steps = self._step_count()
        if self._n_qubits and steps != self._steps:
            self._draw_circuit(steps)
        self._position_columns()
        self._highlight_under_cursor()

    def scrollContentsBy(self, dx: int, dy: int) -> None:
        super().scrollContentsBy(dx, dy)
        self._position_columns()
        self._highlight_under_cursor()

    def wheelEvent(self, event: QWheelEvent) -> None:
        if not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            super().wheelEvent(event)
            return

        pixels = event.pixelDelta()
        distance = pixels.x() or pixels.y()
        if not distance:
            angle = event.angleDelta()
            distance = round((angle.x() or angle.y()) * _STEP_WIDTH / 120)

        scrollbar = self.horizontalScrollBar()
        scrollbar.setValue(scrollbar.value() - distance)
        event.accept()

    def _step_count(self) -> int:
        available_width = self.viewport().width() - _GRID_LEFT - _GRID_PADDING
        if self._wire_results:
            available_width -= _RESULT_WIDTH
        visible_steps = available_width // _STEP_WIDTH
        last_step = max((gate.step for gate in self._gates), default=-1)
        steps_after_edit = last_step + 2
        pending_steps = 0 if self._pending_gate is None else self._pending_gate.step + 1
        return max(_MIN_STEPS, visible_steps, self._column_count, steps_after_edit, pending_steps)

    def _draw_circuit(self, steps: int) -> None:
        self._steps = steps
        right = _GRID_LEFT + self._steps * _STEP_WIDTH
        bottom = _GRID_TOP + self._n_qubits * _WIRE_HEIGHT

        scene = self.scene()
        self._input_column = self._output_column = None
        self._step_header = self._input_header = self._output_header = None
        scene.clear()
        if self._debug_column is not None:
            x = _GRID_LEFT + self._debug_column * _STEP_WIDTH
            scene.addRect(x + 1, _GRID_TOP, _STEP_WIDTH - 2, bottom - _GRID_TOP,
                          QPen(self._colors.accent, 2), QBrush(self._colors.column))
        if self._pending_gate is not None:
            x = _GRID_LEFT + self._pending_gate.step * _STEP_WIDTH
            scene.addRect(
                x, _GRID_TOP, _STEP_WIDTH, bottom - _GRID_TOP,
                QPen(Qt.PenStyle.NoPen), QBrush(self._colors.column),
            )

        self._draw_grid(right, bottom)

        if self._pending_gate is not None:
            self._draw_pending_gate(self._pending_gate)

        for gate in self._gates:
            self._draw_gate(gate)
        for (line, wire), label in self._noise_marks.items():
            line_x = _GRID_LEFT + line * _STEP_WIDTH
            self._draw_noise_mark(label, QPointF(line_x, self.cell_center(0, wire).y()))
        self._step_header = self._pinned_background(right, _GRID_TOP)
        for step in range(self._steps):
            x = self.cell_center(step, 0).x()
            self._add_label(str(step + 1), QPointF(x, _GRID_TOP / 2), 9, self._colors.wire, parent=self._step_header)
        self._input_column = self._pinned_background(_GRID_LEFT, bottom + _GRID_PADDING)
        self._input_header = self._pinned_background(_GRID_LEFT, _GRID_TOP, parent=self._input_column)
        for wire in range(self._n_qubits):
            self._draw_wire_label(wire)
            if self._initial_bits:
                y = self.cell_center(0, wire).y()
                superposition = self._initial_superpositions.get(wire)
                symbol = "psi" if superposition else self._initial_bits[wire]
                label = self._add_label(f"|{symbol}>", QPointF(_INITIAL_STATE_X, y), 11, self._colors.wire, parent=self._input_column)
                if superposition:
                    alpha, beta = format_complex(superposition.alpha), format_complex(superposition.beta)
                    label.setToolTip(f"q{wire} starts in ({alpha})|0> + ({beta})|1>")
        if self._wire_results:
            self._output_column = self._pinned_background(_RESULT_WIDTH, bottom + _GRID_PADDING)
            self._output_header = self._pinned_background(_RESULT_WIDTH, _GRID_TOP, parent=self._output_column)
            center_x = _RESULT_WIDTH / 2
            self._add_label("0/1 probabilities", QPointF(center_x, _GRID_TOP / 2), 9, self._colors.wire, parent=self._output_header)
            for wire, label in enumerate(self._wire_results):
                y = self.cell_center(0, wire).y()
                state = self._add_label(label.state, QPointF(center_x, y - 20), 9, self._colors.text, parent=self._output_column)
                state.setToolTip(label.state_tooltip)
                self._add_label(label.probabilities, QPointF(center_x, y), 11, self._colors.accent, parent=self._output_column)
                if wire in self._wire_measurements:
                    self._add_label(self._wire_measurements[wire], QPointF(center_x, y + 20),
                                    11, self._colors.text, bold=True, parent=self._output_column)
            right += _RESULT_WIDTH
        scene.setSceneRect(0, 0, right + _GRID_PADDING, bottom + _GRID_PADDING)
        self._position_columns()

    def _pinned_background(self, width: int, height: int, parent=None):
        path = QPainterPath()
        path.addRect(0, 0, width, height)
        column = self.scene().addPath(path, QPen(self._colors.grid, 1), QBrush(self._colors.canvas))
        if parent is not None:
            column.setParentItem(parent)
        column.setZValue(2 if parent is not None else 1)
        return column

    def _position_columns(self) -> None:
        origin = self.mapToScene(QPoint())
        left = origin.x()
        for header in (self._step_header, self._input_header, self._output_header):
            if header is not None:
                header.setY(origin.y())
        if self._input_column is not None:
            self._input_column.setX(left)
        if self._output_column is not None:
            self._output_column.setX(left + self.viewport().width() - _RESULT_WIDTH)

    def _draw_grid(self, right: int, bottom: int) -> None:
        scene = self.scene()
        grid_pen = QPen(self._colors.grid, 1, Qt.PenStyle.DashLine)
        for step in range(self._steps + 1):
            x = _GRID_LEFT + step * _STEP_WIDTH
            scene.addLine(x, _GRID_TOP, x, bottom, grid_pen)

        wire_pen = QPen(self._colors.wire, 1.25)
        for wire in range(self._n_qubits):
            y = self.cell_center(0, wire).y()
            scene.addLine(_GRID_LEFT, y, right, y, wire_pen)

    def _draw_wire_label(self, wire: int) -> None:
        """Draw a wire's q label, filled when the wire is selected for measurement."""
        label = f"q{wire}"
        background = QPainterPath()
        center = QPointF(_WIRE_LABEL_X, self.cell_center(0, wire).y())
        rect = self._label_rect(wire)
        rect.moveCenter(center)
        background.addRoundedRect(rect, 6, 6)
        if wire in self._selected_wires:
            item = self.scene().addPath(background, QPen(self._colors.accent, 1.5), QBrush(self._colors.accent))
            item.setToolTip(f"Measure without {label}")
            self._add_label(label, center, 11, self._colors.gate, parent=self._input_column)
        else:
            item = self.scene().addPath(background, QPen(Qt.PenStyle.NoPen), QBrush(Qt.BrushStyle.NoBrush))
            item.setToolTip(f"Measure {label}")
            self._add_label(label, center, 11, self._colors.wire, parent=self._input_column)

        item.setParentItem(self._input_column)

    def _label_rect(self, wire: int) -> QRectF:
        center = self.label_center(wire)
        return QRectF(
            center.x() - _WIRE_LABEL_WIDTH / 2, center.y() - _WIRE_LABEL_HEIGHT / 2,
            _WIRE_LABEL_WIDTH, _WIRE_LABEL_HEIGHT,
        )

    def _cell_at(self, position: QPoint) -> tuple[int, int] | None:
        if not self._editable:
            return None
        point = self.mapToScene(position)
        right = self.viewport().width() - (_RESULT_WIDTH if self._wire_results else 0)
        if position.y() < _GRID_TOP or not _GRID_LEFT <= position.x() < right:
            return None
        step = floor((point.x() - _GRID_LEFT) / _STEP_WIDTH)
        wire = floor((point.y() - _GRID_TOP) / _WIRE_HEIGHT)
        if 0 <= step < self._steps and 0 <= wire < self._n_qubits:
            return step, wire
        return None

    def _label_at(self, position: QPoint) -> int | None:
        """The wire whose label area, the whole row left of the grid, is at a viewport position."""
        if not self._editable:
            return None
        point = self.mapToScene(position)
        wire = floor((point.y() - _GRID_TOP) / _WIRE_HEIGHT)
        if position.y() >= _GRID_TOP and 0 <= position.x() < _GRID_LEFT and 0 <= wire < self._n_qubits:
            return wire
        return None

    def mousePressEvent(self, event: QMouseEvent) -> None:
        position = event.position().toPoint()
        label = self._label_at(position)
        if label is not None and event.button() == Qt.MouseButton.LeftButton:
            self._focused_label = label
            self._shows_label_focus = False
            self.toggle_wire(label)
            event.accept()
            return
        cell = self._cell_at(position)
        if cell is not None:
            if event.button() == Qt.MouseButton.LeftButton:
                self.cell_clicked.emit(*cell)
                event.accept()
                return
            if event.button() == Qt.MouseButton.RightButton:
                self.cell_removed.emit(*cell)
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        # The press before a double-click has already sent cell_clicked.
        cell = self._cell_at(event.position().toPoint())
        if cell is not None and event.button() == Qt.MouseButton.LeftButton:
            self.cell_double_clicked.emit(*cell)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        position = event.position().toPoint()
        self._highlight(self._cell_to_highlight(position))
        self._hover_label(self._label_at(position))
        super().mouseMoveEvent(event)

    def viewportEvent(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Leave:
            self._highlight(None)
            self._hover_label(None)
        return super().viewportEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Up and Down move the label focus between wires, and Space or Enter selects the focused wire."""
        key = event.key()
        if not self._editable or not self._n_qubits or key not in (Qt.Key.Key_Up, Qt.Key.Key_Down, *_SELECTION_KEYS):
            super().keyPressEvent(event)
            return
        if key == Qt.Key.Key_Up:
            self._focused_label = max(self._focused_label - 1, 0)
        elif key == Qt.Key.Key_Down:
            self._focused_label = min(self._focused_label + 1, self._n_qubits - 1)
        else:
            self.toggle_wire(self._focused_label)
        self._shows_label_focus = True
        self.ensureVisible(self._label_rect(self._focused_label), 0, _GRID_TOP)
        self.viewport().update()
        event.accept()

    def focusInEvent(self, event: QFocusEvent) -> None:
        super().focusInEvent(event)
        if event.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason):
            self._shows_label_focus = True
            self.viewport().update()

    def focusOutEvent(self, event: QFocusEvent) -> None:
        super().focusOutEvent(event)
        self._shows_label_focus = False
        self.viewport().update()

    def _hover_label(self, wire: int | None) -> None:
        if wire == self._hovered_label:
            return
        self._hovered_label = wire
        if wire is None:
            self.viewport().unsetCursor()
        else:
            self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
        self.viewport().update()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        self._is_dragging_gate = self._gate_name(event) is not None
        if not self._is_dragging_gate:
            self._highlight(None)
            event.ignore()
            return

        self._highlight(self._cell_to_highlight(event.position().toPoint()))
        self._accept_copy(event)

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        cell = None
        if self._is_dragging_gate:
            cell = self._cell_to_highlight(event.position().toPoint())
        self._highlight(cell)
        if cell is None:
            event.ignore()
        else:
            self._accept_copy(event)

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self._is_dragging_gate = False
        self._highlight(None)
        event.accept()

    def dropEvent(self, event: QDropEvent) -> None:
        self._is_dragging_gate = False
        self._highlight(None)
        name = self._gate_name(event)
        cell = self._available_cell_at(event.position().toPoint())
        if name is None or cell is None:
            event.ignore()
            return
        self.gate_dropped.emit(name, *cell)
        self._accept_copy(event)

    @staticmethod
    def _gate_name(event: QDropEvent) -> str | None:
        mime = event.mimeData()
        if not mime.hasFormat(GATE_MIME_TYPE) or not event.possibleActions() & Qt.DropAction.CopyAction:
            return None
        try:
            return bytes(mime.data(GATE_MIME_TYPE)).decode("utf-8") or None
        except UnicodeDecodeError:
            return None

    @staticmethod
    def _accept_copy(event: QDropEvent) -> None:
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()

    def _available_cell_at(self, position: QPoint) -> tuple[int, int] | None:
        """The cell a dragged gate can be dropped on, or None if a gate already crosses it."""
        cell = self._cell_at(position)
        if cell is None:
            return None
        step, wire = cell
        if any(gate.step == step and wire in gate.wire_span for gate in self._gates):
            return None
        return cell

    def _highlight(self, cell: tuple[int, int] | None) -> None:
        if self._highlighted_cell != cell:
            self._highlighted_cell = cell
            self.viewport().update()

    def _cell_to_highlight(self, position: QPoint) -> tuple[int, int] | None:
        """The cell to outline at a viewport position, shared by pointer, drag and redraw updates."""
        if not self._editable:
            return None
        if self._is_dragging_gate:
            return self._available_cell_at(position)
        return self._cell_at(position)

    def _highlight_under_cursor(self) -> None:
        """Outline the cell or wire label under the pointer after a redraw or scroll moves the circuit."""
        viewport = self.viewport()
        position = viewport.mapFromGlobal(QCursor.pos())
        is_over_canvas = viewport.rect().contains(position)
        self._highlight(self._cell_to_highlight(position) if is_over_canvas else None)
        self._hover_label(self._label_at(position) if is_over_canvas else None)

    def drawForeground(self, painter: QPainter, rect: QRectF) -> None:
        super().drawForeground(painter, rect)
        painter.save()
        visible = self.mapToScene(self.viewport().rect()).boundingRect()
        painter.setClipRect(visible.adjusted(0, _GRID_TOP, 0, 0))
        fill = QColor(self._colors.accent)
        fill.setAlpha(24)
        if self._hovered_label is not None and self._hovered_label not in self._selected_wires:
            painter.setPen(QPen(self._colors.accent, 1.5))
            painter.setBrush(QBrush(fill))
            painter.drawRoundedRect(self._label_rect(self._hovered_label), 6, 6)
        if self._shows_label_focus and self._n_qubits:
            painter.setPen(QPen(self._colors.accent, 2, Qt.PenStyle.DashLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(self._label_rect(self._focused_label).adjusted(-4, -4, 4, 4), 8, 8)
        if self._highlighted_cell is not None:
            left = self.mapToScene(QPoint()).x() + _GRID_LEFT
            width = self.viewport().width() - _GRID_LEFT - (_RESULT_WIDTH if self._wire_results else 0)
            painter.setClipRect(QRectF(left, rect.top(), width, rect.height()), Qt.ClipOperation.IntersectClip)
            center = self.cell_center(*self._highlighted_cell)
            width, height = _STEP_WIDTH - 10, _WIRE_HEIGHT - 10
            outline = QRectF(center.x() - width / 2, center.y() - height / 2, width, height)
            painter.setPen(QPen(self._colors.accent, 2))
            painter.setBrush(QBrush(fill))
            painter.drawRoundedRect(outline, 6, 6)
        painter.restore()

    def highlight_column(self, column: int | None) -> None:
        self._debug_column = column
        self._draw_circuit(self._step_count())
        if column is not None:
            center = self.mapToScene(self.viewport().rect().center())
            center.setX(self.cell_center(column, 0).x())
            self.ensureVisible(QRectF(center.x() - _STEP_WIDTH / 2, center.y(), _STEP_WIDTH, 1), _RESULT_WIDTH, 0)

    def _draw_gate(self, gate: PlacedGate) -> None:
        spec = self._library.spec(gate.name)
        controls = self._enclosing_controls.get(gate, 0)
        if spec.symbols is not None:
            self._draw_symbols(gate, (WireMark.CONTROL,) * controls + spec.symbols)
        elif controls and spec.wire_count == 1:
            symbols = (WireMark.CONTROL,) * controls + (box_text(spec.label, gate.angle),)
            self._draw_symbols(gate, symbols)
        elif len(gate.wires) == 1:
            self._add_box(box_text(spec.label, gate.angle), self.cell_center(gate.step, gate.wires[0]))
        else:
            self._draw_named_box(gate, spec.box_label or spec.label, controls + spec.control_count)

    def _draw_pending_gate(self, gate: PlacedGate) -> None:
        """Show each chosen wire with the symbol it gets once the gate is placed."""
        spec = self._library.spec(gate.name)
        chosen_count = len(gate.wires)
        if spec.symbols is not None:
            symbols = spec.symbols[:chosen_count]
        else:
            # A boxed gate numbers its wires inside the box, so each chosen wire shows its number.
            symbols = [
                WireMark.CONTROL if position < spec.control_count else str(position)
                for position in range(chosen_count)
            ]
        self._draw_symbols(gate, symbols)

    def _draw_symbols(self, gate: PlacedGate, symbols: Sequence[WireMark | str]) -> None:
        points = [self.cell_center(gate.step, wire) for wire in gate.wires]
        pen = QPen(self._colors.accent, 1.75)
        if len(points) > 1:
            rows = [point.y() for point in points]
            x = points[0].x()
            self.scene().addLine(x, min(rows), x, max(rows), pen)

        for point, symbol in zip(points, symbols, strict=True):
            match symbol:
                case WireMark.CONTROL:
                    self._add_control(point, pen)
                case WireMark.NOT:
                    self._add_not(point, pen)
                case WireMark.SWAP:
                    self._add_swap(point, pen)
                case str(text):
                    self._add_box(text, point)

    def _draw_named_box(self, gate: PlacedGate, label: str, control_count: int) -> None:
        """Draw control dots on the first control_count wires and one box over the others."""
        rows = [self.cell_center(gate.step, wire).y() for wire in gate.wires]
        box_rows = rows[control_count:]
        x = self.cell_center(gate.step, 0).x()
        pen = QPen(self._colors.accent, 1.75)
        if control_count:
            self.scene().addLine(x, min(rows), x, max(rows), pen)

        width = self._box_width(label, minimum=_NAMED_BOX_WIDTH, extra=_WIRE_NUMBER_MARGIN)
        left = x - width / 2
        top = min(box_rows) - _BOX_SIZE / 2
        bottom = max(box_rows) + _BOX_SIZE / 2
        box = self.scene().addRect(
            left, top, width, bottom - top, QPen(self._colors.accent, 1.5), QBrush(self._colors.gate),
        )
        box.setToolTip(label)
        label_area = width - _WIRE_NUMBER_MARGIN
        label_center = QPointF(left + _WIRE_NUMBER_MARGIN + label_area / 2, (top + bottom) / 2)
        self._add_wrapped_name(label, label_center, label_area - _LABEL_PADDING)

        margin_x = left + _WIRE_NUMBER_MARGIN / 2
        for position, y in enumerate(rows):
            if position >= control_count:
                self._add_label(str(position), QPointF(margin_x, y), 8, self._colors.accent)
            elif top < y < bottom:
                self._add_control(QPointF(margin_x, y), pen)
            else:
                self._add_control(QPointF(x, y), pen)

    def _draw_noise_mark(self, label: str, center: QPointF) -> None:
        width = QFontMetricsF(self._label_font(9)).horizontalAdvance(label) + _LABEL_PADDING
        mark = QPainterPath()
        mark.addRoundedRect(
            QRectF(center.x() - width / 2, center.y() - _NOISE_MARK_HEIGHT / 2, width, _NOISE_MARK_HEIGHT), 4, 4,
        )
        self.scene().addPath(mark, QPen(self._colors.noise, 1.25), QBrush(self._colors.noise_fill))
        self._add_label(label, center, 9, self._colors.noise)

    def _add_control(self, center: QPointF, pen: QPen) -> None:
        self.scene().addEllipse(center.x() - 4, center.y() - 4, 8, 8, pen, QBrush(self._colors.accent))

    def _add_not(self, center: QPointF, pen: QPen) -> None:
        x, y = center.toTuple()
        scene = self.scene()
        scene.addEllipse(x - 11, y - 11, 22, 22, pen, QBrush(self._colors.gate))
        scene.addLine(x - 7, y, x + 7, y, pen)
        scene.addLine(x, y - 7, x, y + 7, pen)

    def _add_swap(self, center: QPointF, pen: QPen) -> None:
        x, y = center.toTuple()
        scene = self.scene()
        scene.addLine(x - 8, y - 8, x + 8, y + 8, pen)
        scene.addLine(x - 8, y + 8, x + 8, y - 8, pen)

    def _add_box(self, text: str, center: QPointF) -> None:
        """Draw a box with the text's first line as its label and any second line, such as an angle, smaller below it."""
        label, _, second_line = text.partition("\n")
        width = self._box_width(label, minimum=_BOX_SIZE)
        if not second_line:
            box = self.scene().addRect(
                center.x() - width / 2, center.y() - _BOX_SIZE / 2, width, _BOX_SIZE,
                QPen(self._colors.accent, 1.5), QBrush(self._colors.gate),
            )
            box.setToolTip(label)
            self._add_label(label, center, 12, self._colors.text, max_width=width - _LABEL_PADDING)
            return

        width = max(width, self._box_width(second_line, minimum=_BOX_SIZE, size=_SECOND_LINE_SIZE))
        box = self.scene().addRect(
            center.x() - width / 2, center.y() - _TWO_LINE_BOX_HEIGHT / 2, width, _TWO_LINE_BOX_HEIGHT,
            QPen(self._colors.accent, 1.5), QBrush(self._colors.gate),
        )
        box.setToolTip(f"{label}({second_line})")
        max_width = width - _LABEL_PADDING
        self._add_label(label, QPointF(center.x(), center.y() - 8), 12, self._colors.text, max_width=max_width)
        self._add_label(second_line, QPointF(center.x(), center.y() + 11), _SECOND_LINE_SIZE, self._colors.accent, max_width=max_width)

    def _box_width(self, label: str, minimum: float, extra: float = 0, size: int = 12) -> float:
        label_width = QFontMetricsF(self._label_font(size)).horizontalAdvance(label)
        return min(_MAX_BOX_WIDTH, max(minimum, label_width + _LABEL_PADDING + extra))

    def _add_wrapped_name(self, label: str, center: QPointF, width: float) -> None:
        size = 12
        metrics = QFontMetricsF(self._label_font(size))
        lines = [label]
        if metrics.horizontalAdvance(label) > width:
            lines = [label[start:start + 4] for start in range(0, len(label), 4)]
            while size > 1 and any(metrics.horizontalAdvance(line) > width for line in lines):
                size -= 1
                metrics = QFontMetricsF(self._label_font(size))

        spacing = metrics.lineSpacing()
        first_y = center.y() - (len(lines) - 1) * spacing / 2
        for index, line in enumerate(lines):
            self._add_label(line, QPointF(center.x(), first_y + index * spacing), size, self._colors.text)

    def _label_font(self, size: int) -> QFont:
        font = self.font()
        font.setPointSize(size)
        font.setWeight(QFont.Weight.DemiBold)
        return font

    def _add_label(
        self, label: str, center: QPointF, size: int, color: QColor, max_width: float | None = None,
        *, bold: bool = False, parent=None,
    ) -> QGraphicsSimpleTextItem:
        font = self._label_font(size)
        if bold:
            font.setBold(True)
        if max_width is not None:
            label = QFontMetricsF(font).elidedText(label, Qt.TextElideMode.ElideRight, max_width)
        text = self.scene().addSimpleText(label, font)
        if parent is not None:
            text.setParentItem(parent)
            text.setZValue(1)
        text.setBrush(QBrush(color))
        bounds = text.boundingRect()
        text.setPos(center.x() - bounds.width() / 2, center.y() - bounds.height() / 2)
        return text


def circuit_image(circuit: Circuit, scale: int = 2) -> QImage:
    """Draw a circuit's starting bits and gates as the editor shows them, scale times larger. Needs a QApplication."""
    view = CircuitView(library=circuit.gate_library(), editable=False)
    view.setPalette(theme_palette(False))
    view.render_circuit(n_qubits=circuit.qubits, gates=circuit.gates, column_count=circuit.column_count)
    view.set_initial_state(circuit.initial_bits, circuit.initial_superpositions)

    # The view always adds empty columns. The image ends just after the circuit's last column.
    width = _GRID_LEFT + circuit.column_count * _STEP_WIDTH + _GRID_PADDING
    height = _GRID_TOP + circuit.qubits * _WIRE_HEIGHT + _GRID_PADDING
    image = QImage(width * scale, height * scale, QImage.Format.Format_ARGB32)
    image.fill(view.backgroundBrush().color())
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    view.scene().render(painter, QRectF(0, 0, width * scale, height * scale), QRectF(0, 0, width, height))
    painter.end()
    return image
