"""Run shot batches from a circuit snapshot and plot their outcome distributions."""

from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import replace
from time import perf_counter

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter
from PySide6.QtCore import QTimer
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)

from ..circuits.circuit import Circuit
from ..config import LIMITS
from ..simulation.settings import RunSettings, with_drawn_seed
from ..simulation.shots import ShotResult, shot_steps
from ..simulation.simulators import QUIKQUAK, Simulator, shots_on
from .arrow_spin_box import ArrowSpinBox
from .seed_field import SeedField

_MAX_PLOTTED_OUTCOMES = LIMITS.max_plotted_outcomes
_WORKER_WAIT_SECONDS = 0.005


class ShotPlotsDialog(QDialog):
    """Compare exact and sampled probabilities for the circuit captured when the dialog opens."""

    def __init__(self, circuit: Circuit, settings: RunSettings, simulator: Simulator = QUIKQUAK, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Simulation plots")
        self.resize(900, 520)
        self._circuit = circuit
        self._settings = settings
        self._simulator = simulator
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="shots")
        self._steps = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._advance)
        self.finished.connect(self._stop_run)
        self.finished.connect(lambda: self._worker.shutdown(wait=False, cancel_futures=True))

        basis = "0/1" if settings.basis == "computational" else "+/-"
        mode = "Density matrix" if settings.density else "State vector"
        noise = f"Noise p = {settings.p:g}"
        if settings.channels:
            noise += f", {len(settings.channels)} noise {'channel' if len(settings.channels) == 1 else 'channels'}"
        idle = " (including idle wires)" if settings.noisy and settings.idle_noise else ""
        context = QLabel(f"{simulator.name}  |  {mode}  |  {basis} basis  |  {noise}{idle}")

        self.shots = ArrowSpinBox()
        self.shots.setRange(1, LIMITS.max_plot_shots)
        self.shots.setValue(LIMITS.default_plot_shots)
        shots_label = QLabel("&Shots")
        shots_label.setBuddy(self.shots)
        self.seed = SeedField(settings.seed)
        seed_label = QLabel("S&eed")
        seed_label.setBuddy(self.seed)
        self.run_button = QPushButton("&Run shots")
        self.run_button.clicked.connect(self._start_run)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        controls = QHBoxLayout()
        controls.addWidget(shots_label)
        controls.addWidget(self.shots)
        controls.addWidget(seed_label)
        controls.addWidget(self.seed)
        controls.addWidget(self.run_button)
        controls.addWidget(self.progress)
        controls.addStretch()

        self.summary = QLabel("Choose a shot count and run the circuit.")
        self.summary.setWordWrap(True)
        background = self.palette().color(QPalette.ColorRole.Base).name()
        self.canvas = FigureCanvasQTAgg(Figure(layout="constrained", facecolor=background))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(context)
        layout.addLayout(controls)
        layout.addWidget(self.summary)
        layout.addWidget(self.canvas, stretch=1)
        layout.addWidget(buttons)

    def _start_run(self) -> None:
        settings = with_drawn_seed(replace(self._settings, seed=self.seed.seed()))
        self._active_seed = settings.seed
        if self._simulator is QUIKQUAK:
            self._steps = shot_steps(self._circuit, settings, self.shots.value())
        else:
            self._steps = self._external_shot_steps(settings, self.shots.value())
        self.run_button.setEnabled(False)
        self.shots.setEnabled(False)
        self.seed.setEnabled(False)
        self.progress.show()
        self.canvas.figure.clear()
        self.canvas.draw_idle()
        self.summary.setText(f"Running {self.shots.value():,} shots | Seed {settings.seed}")
        self._timer.start(1)

    def _external_shot_steps(self, settings: RunSettings, shots: int) -> Generator[None, None, ShotResult]:
        """Run the shots on the worker thread and yield until they finish."""
        task = self._worker.submit(shots_on, self._simulator, self._circuit, settings, shots)
        while not task.done():
            wait((task,), timeout=_WORKER_WAIT_SECONDS)
            yield
        return task.result()

    def _advance(self) -> None:
        if self._steps is None:
            return
        deadline = perf_counter() + 0.008
        try:
            while perf_counter() < deadline:
                next(self._steps)
        except StopIteration as finished:
            self._stop_run()
            self._plot(finished.value)
        except Exception as error:
            self._stop_run()
            self.summary.setText(f"Simulation failed. {error}")

    def _stop_run(self) -> None:
        self._timer.stop()
        self._steps = None
        self.run_button.setEnabled(True)
        self.shots.setEnabled(True)
        self.seed.setEnabled(True)
        self.progress.hide()

    def _plot(self, result: ShotResult) -> None:
        total = int(result.counts.sum())
        observed = result.counts / total
        ranking = observed if result.exact is None else np.maximum(observed, result.exact)
        outcomes = np.flatnonzero(ranking > 0)
        has_other = outcomes.size > _MAX_PLOTTED_OUTCOMES
        if has_other:
            order = np.argsort(-ranking[outcomes], kind="stable")
            outcomes = np.sort(outcomes[order[:_MAX_PLOTTED_OUTCOMES]])

        counts = result.counts[outcomes].tolist()
        frequencies = observed[outcomes].tolist()
        exact = result.exact[outcomes].tolist() if result.exact is not None else None
        labels = [format(outcome, f"0{self._circuit.qubits}b") for outcome in outcomes]
        if self._settings.basis == "hadamard":
            symbols = str.maketrans("01", "+-")
            labels = [label.translate(symbols) for label in labels]
        if has_other:
            labels.append("Other")
            counts.append(total - sum(counts))
            frequencies.append(counts[-1] / total)
            if exact is not None:
                remaining = np.ones(result.exact.size, dtype=bool)
                remaining[outcomes] = False
                exact.append(float(result.exact[remaining].sum()))

        summary = f"{total:,} shots | Seed {self._active_seed}"
        if exact is None:
            summary += " | Exact reference unavailable at this register width"
        if has_other:
            summary += f" | Showing the {_MAX_PLOTTED_OUTCOMES} largest outcomes and Other"
        self.summary.setText(summary)

        axes = self.canvas.figure.add_subplot()
        palette = self.palette()
        role = QPalette.ColorRole
        text = palette.color(role.Text).name()
        accent = palette.color(role.Accent).name()
        axes.set_facecolor(self.canvas.figure.get_facecolor())
        positions = np.arange(len(labels))
        if exact is not None:
            axes.bar(positions - 0.19, exact, width=0.38, color="#aaa0da", label="Exact probability")
            positions_observed = positions + 0.19
        else:
            positions_observed = positions
        axes.bar(positions_observed, frequencies, width=0.38, color=accent, label="Observed frequency")
        tick_labels = [f"{label} ({count:,})" for label, count in zip(labels, counts)]
        angle = 45 if len(tick_labels) > 5 or self._circuit.qubits > 6 else 0
        axes.set_xticks(positions, tick_labels, rotation=angle, ha="right" if angle else "center")
        axes.set_xlabel("Outcome (shot count)", color=text)
        axes.set_ylim(0, 1.05)
        axes.yaxis.set_major_formatter(PercentFormatter(1))
        axes.set_axisbelow(True)
        axes.tick_params(colors=text)
        for spine in axes.spines.values():
            spine.set_color(text)
        axes.grid(axis="y", color=text, alpha=0.2)
        axes.legend(loc="upper center", ncols=2, bbox_to_anchor=(0.5, 1.13), frameon=False, labelcolor=text)
        self.canvas.draw_idle()
