"""Render the selected qubit of a simulator result on a Bloch sphere."""

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import QEvent, QSignalBlocker
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..quantum import SimulatedState
from ..quantum.bloch import bloch_vector


class BlochSphere(QWidget):
    """Display one wire's Bloch vector and retain the view angle across updates."""

    def __init__(self):
        super().__init__()
        self._state: SimulatedState | None = None
        self._vector_artists = []
        self._axes = None
        self._dirty = True

        self.wire = QComboBox()
        wire_label = QLabel("&Qubit")
        wire_label.setBuddy(self.wire)
        self.wire.currentIndexChanged.connect(self._refresh)
        self.coordinates = QLabel()
        controls = QHBoxLayout()
        controls.addWidget(wire_label)
        controls.addWidget(self.wire)
        controls.addStretch()
        readout = QVBoxLayout()
        readout.addLayout(controls)
        readout.addWidget(self.coordinates)
        readout.addStretch()

        figure = Figure(figsize=(3, 2))
        figure.subplots_adjust(left=0, right=1, top=1, bottom=0)
        self.canvas = FigureCanvasQTAgg(figure)
        layout = QHBoxLayout(self)
        layout.addLayout(readout)
        layout.addWidget(self.canvas, stretch=1)
        self.set_state(None)

    def set_state(self, state: SimulatedState | None) -> None:
        """Show the supplied result and keep the selected wire when it still exists."""
        self._state = state
        self.wire.setEnabled(state is not None)
        if state is not None and state.n_qubits != self.wire.count():
            selected = max(0, self.wire.currentIndex())
            with QSignalBlocker(self.wire):
                self.wire.clear()
                self.wire.addItems([f"q{wire}" for wire in range(state.n_qubits)])
                self.wire.setCurrentIndex(min(selected, state.n_qubits - 1))
        self._refresh()

    def showEvent(self, event):
        super().showEvent(event)
        if self._dirty:
            self._refresh()

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and self._axes is not None:
            self._apply_plot_colors()
            self.canvas.draw_idle()

    def _refresh(self) -> None:
        self._dirty = not self.isVisible()
        if self._dirty:
            return
        self.canvas.setVisible(self._state is not None)
        if self._state is None:
            self.coordinates.setText("Run the circuit to inspect a qubit.")
            return
        if self._axes is None:
            self._draw_sphere()
        for artist in self._vector_artists:
            artist.remove()

        x, y, z = bloch_vector(self._state, self.wire.currentIndex())
        self.coordinates.setText(f"X {x:z.3f}   Y {y:z.3f}   Z {z:z.3f}")
        vector = self._axes.quiver(0, 0, 0, x, y, z, linewidth=2, zorder=4)
        endpoint = self._axes.scatter(x, y, z, s=32, depthshade=False, zorder=5)
        self._vector_artists = [vector, endpoint]
        self._apply_plot_colors()
        self.canvas.draw_idle()

    def _apply_plot_colors(self) -> None:
        palette = self.palette()
        role = QPalette.ColorRole
        background = palette.color(role.Base).name()
        text = palette.color(role.Text).name()
        accent = palette.color(role.Accent).name()
        self.canvas.figure.set_facecolor(background)
        self._axes.set_facecolor(background)
        for artist in (*self._axes.lines, *self._axes.texts):
            artist.set_color(text)
        for artist in self._axes.collections:
            artist.set_color(accent)

    def _draw_sphere(self) -> None:
        self._axes = axes = self.canvas.figure.add_subplot(projection="3d", computed_zorder=False)
        azimuth, elevation = np.meshgrid(np.linspace(0, 2 * np.pi, 25), np.linspace(0, np.pi, 13))
        radius = np.sin(elevation)
        axes.plot_wireframe(radius * np.cos(azimuth), radius * np.sin(azimuth), np.cos(elevation), alpha=0.22, linewidth=0.6)
        for axis, label in enumerate(("X", "Y", "Z")):
            line = np.zeros((3, 2))
            line[axis] = [-1, 1]
            axes.plot(*line, alpha=0.35, linewidth=0.8)
            end = np.zeros(3)
            end[axis] = 1.12
            axes.text(*end, label, ha="center", va="center")
        axes.set(xlim=(-1.12, 1.12), ylim=(-1.12, 1.12), zlim=(-1.12, 1.12))
        axes.set_box_aspect((1, 1, 1), zoom=1.35)
        axes.set_axis_off()
