"""A dialog for state tomography: reconstruct one or two qubits, compare with the exact state, sweep the shots."""

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from ..quantum.purity import purity
from ..quantum.tomography import (
    SweepPoint,
    TomographyResult,
    exact_density_matrix,
    example_states,
    parse_shot_counts,
    shot_sweep,
    tomography,
    two_qubit_entropies,
    von_neumann_entropy,
)

_DEFAULT_SHOTS = 1000
_DEFAULT_SWEEP = "10, 30, 100, 300, 1000, 3000, 10000"
_DEFAULT_REPEATS = 20
_LAST_RUN = "last run"


def format_matrix(matrix) -> str:
    return np.array2string(np.asarray(matrix), precision=3, suppress_small=True)


def format_entropies(label: str, rho) -> list[str]:
    """Entropy and purity lines for one matrix, and for two qubits S(A), S(B), the mutual information and purities."""
    rho = np.asarray(rho)
    lines = [f"{label}: S = {von_neumann_entropy(rho):.4f} bits, purity Tr(rho^2) = {purity(rho):.4f}"]
    if rho.shape == (4, 4):
        parts = two_qubit_entropies(rho)
        lines.append(
            f"   S(A) = {parts['A']:.4f}, S(B) = {parts['B']:.4f}, S(AB) = {parts['AB']:.4f}, "
            f"mutual information = {parts['mutual']:.4f} bits"
        )
        lines.append(f"   purity of A = {parts['P_A']:.4f}, of B = {parts['P_B']:.4f}")
    return lines


def format_report(result: TomographyResult, exact) -> str:
    """The reconstructed and exact matrices, the error measures and the entropies of one tomography run."""
    measured = result.compare(exact)
    names = " ".join(f"q{wire}" for wire in result.qubits)
    lines = [
        f"Tomography of {names}, {result.shots} shots per setting ({len(result.counts)} settings).",
        "",
        "Reconstructed (physical) matrix:",
        format_matrix(result.rho),
        "",
        "Exact matrix:",
        format_matrix(exact),
        "",
        f"Fidelity = {measured.fidelity:.6f}",
        f"Trace distance = {measured.trace_distance:.6f}",
        f"Frobenius distance = {measured.frobenius_distance:.6f}",
        "",
        *format_entropies("Reconstructed", result.rho),
        *format_entropies("Exact", exact),
    ]
    return "\n".join(lines)


def format_sweep(points: list[SweepPoint], repeats: int) -> str:
    """A table of mean and standard deviation of each error measure at every shot count."""
    lines = [
        f"Shot sweep, mean +/- standard deviation over {repeats} repeats:",
        f"{'shots':>8}  {'fidelity':>18}  {'trace distance':>18}  {'entropy (bits)':>18}",
    ]
    for p in points:
        lines.append(
            f"{p.shots:>8}  {p.fidelity:>9.5f} +/- {p.fidelity_std:<7.5f}  "
            f"{p.trace_distance:>9.5f} +/- {p.trace_distance_std:<7.5f}  {p.entropy:>9.5f} +/- {p.entropy_std:<7.5f}"
        )
    return "\n".join(lines)


def plot_sweep(figure: Figure, points: list[SweepPoint], exact_entropy: float, accent: str) -> None:
    """Draw the error against the shots per setting, on log axes, beside the entropy estimate."""
    figure.clear()
    shots = [p.shots for p in points]
    errors, entropy = figure.subplots(1, 2)

    errors.errorbar(
        shots, [p.trace_distance for p in points], yerr=[p.trace_distance_std for p in points],
        marker="o", color=accent, capsize=3, label="Trace distance",
    )
    errors.errorbar(
        shots, [max(1 - p.fidelity, 1e-12) for p in points], yerr=[p.fidelity_std for p in points],
        marker="s", color="#888888", capsize=3, label="1 - fidelity",
    )
    first = points[0]
    errors.plot(shots, [first.trace_distance * (first.shots / s) ** 0.5 for s in shots], "k--", linewidth=1, label="1/sqrt(N)")
    errors.set_xscale("log")
    errors.set_yscale("log")
    errors.set_xlabel("Shots per setting")
    errors.set_ylabel("Error against exact state")
    errors.legend()
    errors.grid(True, which="both", alpha=0.3)

    entropy.errorbar(
        shots, [p.entropy for p in points], yerr=[p.entropy_std for p in points],
        marker="o", color=accent, capsize=3, label="Reconstructed",
    )
    entropy.axhline(exact_entropy, color="k", linestyle="--", linewidth=1, label="Exact")
    entropy.set_xscale("log")
    entropy.set_xlabel("Shots per setting")
    entropy.set_ylabel("Von Neumann entropy (bits)")
    entropy.legend()
    entropy.grid(True, which="both", alpha=0.3)


class TomographyDialog(QDialog):
    """Run tomography on the last run's state or on a built-in example, and see how the shot count matters.

    `state` is the final state of the last run, or None. The examples (product, Bell, classical mixture)
    work without a run.
    """

    def __init__(self, state=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("State tomography")
        self.resize(900, 760)
        self._state = state
        self._examples = example_states()

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Measures the chosen qubits repeatedly in the X, Y and Z bases (3 settings for one qubit, 9 for "
            "two), rebuilds the density matrix and compares it with the exact state. Entropies are in bits."
        ))

        form = QFormLayout()
        self.source = QComboBox()
        self.source.setAccessibleName("Tomography state")
        if state is not None:
            self.source.addItem("Last circuit run", _LAST_RUN)
        for name in self._examples:
            self.source.addItem(f"Example: {name}", name)
        self.source.currentIndexChanged.connect(self._source_changed)
        form.addRow("State", self.source)

        self.first = QComboBox()
        self.first.setAccessibleName("Tomography qubit")
        self.second = QComboBox()
        self.second.setAccessibleName("Tomography second qubit")
        self.second.addItem("None (one qubit)", None)
        for wire in range(0 if state is None else state.n_qubits):
            self.first.addItem(f"q{wire}", wire)
            self.second.addItem(f"q{wire}", wire)
        form.addRow("Qubit", self.first)
        form.addRow("and", self.second)

        self.shots = QSpinBox()
        self.shots.setAccessibleName("Shots per setting")
        self.shots.setRange(1, 1_000_000)
        self.shots.setValue(_DEFAULT_SHOTS)
        form.addRow("Shots per setting", self.shots)

        self.run_button = QPushButton("Run tomography")
        self.run_button.clicked.connect(self.run_tomography)
        form.addRow(self.run_button)

        self.sweep_counts = QLineEdit(_DEFAULT_SWEEP)
        self.sweep_counts.setAccessibleName("Sweep shot counts")
        self.sweep_counts.setToolTip("Shots per setting to try, separated by commas.")
        form.addRow("Sweep shot counts", self.sweep_counts)
        self.repeats = QSpinBox()
        self.repeats.setAccessibleName("Sweep repeats")
        self.repeats.setRange(1, 500)
        self.repeats.setValue(_DEFAULT_REPEATS)
        form.addRow("Repeats per count", self.repeats)
        self.sweep_button = QPushButton("Run shot sweep")
        self.sweep_button.setToolTip("Repeat tomography at each shot count and plot how the error shrinks.")
        self.sweep_button.clicked.connect(self.run_sweep)
        form.addRow(self.sweep_button)
        layout.addLayout(form)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setAccessibleName("Tomography report")
        self.output.setMaximumHeight(260)
        layout.addWidget(self.output)
        self.canvas = FigureCanvasQTAgg(Figure(layout="constrained"))
        layout.addWidget(self.canvas, stretch=1)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._source_changed()

    def _is_example(self) -> bool:
        return self.source.currentData() != _LAST_RUN

    def _source_changed(self) -> None:
        for widget in (self.first, self.second):
            widget.setEnabled(not self._is_example())
        if self._is_example():
            self.output.setPlainText("Example states are two-qubit states on q0 and q1. Run tomography or a sweep.")
        elif self._state is not None:
            self.output.setPlainText("Pick one or two qubits of the last run, then run tomography or a sweep.")

    def _target(self):
        """The state to measure and the qubits to measure, from the current choices."""
        if self._is_example():
            return self._examples[self.source.currentData()], (0, 1)
        wires = tuple(w for w in (self.first.currentData(), self.second.currentData()) if w is not None)
        return self._state, wires

    def run_tomography(self) -> TomographyResult | None:
        """Show the reconstruction, error measures and entropies, or the reason it cannot run."""
        state, wires = self._target()
        try:
            result = tomography(state, wires, self.shots.value())
            exact = exact_density_matrix(state, wires)
        except ValueError as error:
            self.output.setPlainText(str(error))
            return None
        self.output.setPlainText(format_report(result, exact))
        return result

    def run_sweep(self) -> list[SweepPoint] | None:
        """Plot the error and the entropy estimate against the shot count."""
        state, wires = self._target()
        try:
            counts = parse_shot_counts(self.sweep_counts.text())
            points = shot_sweep(state, wires, counts, self.repeats.value())
            exact = exact_density_matrix(state, wires)
        except ValueError as error:
            self.output.setPlainText(str(error))
            return None
        self.output.setPlainText(
            format_sweep(points, self.repeats.value()) + "\n\n" + "\n".join(format_entropies("Exact", exact))
        )
        accent = self.palette().color(QPalette.ColorRole.Accent).name()
        plot_sweep(self.canvas.figure, points, von_neumann_entropy(exact), accent)
        self.canvas.draw_idle()
        return points
