"""Connect the desktop circuit editor to simulation, file handling and result inspection."""

import logging
import sys
from collections.abc import Callable, Iterator
from dataclasses import replace
from functools import partial
from importlib.resources import files
from importlib.resources.abc import Traversable
from math import pi
from pathlib import Path
from time import perf_counter

from PySide6.QtCore import QSettings, QSignalBlocker, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import (
    QCloseEvent,
    QDesktopServices,
    QIcon,
    QKeySequence,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..algorithms import (
    GeneratedAlgorithm,
    bernstein_vazirani,
    deutsch_jozsa,
    grover,
    quantum_teleportation,
)
from ..application.debugger import DebugSession
from ..application.editor import EditorSession, Placement
from ..application.event_log import start_event_log
from ..application.gate_expressions import parse_angle
from ..application.result_history import RecordedMeasurement
from ..circuits.circuit import MAX_QUBITS, Circuit
from ..circuits.gate_catalog import format_angle
from ..circuits.gate_library import (
    MAX_CIRCUIT_GATE_WIRES,
    ClashChoice,
    GateDefinition,
    GateLibrary,
    NameClash,
    outermost_gates,
)
from ..integrations.braket_algorithms import ALGORITHMS as BRAKET_ALGORITHMS
from ..integrations.braket_algorithms import BraketAlgorithm, algorithm_text
from ..integrations.qasm_import import import_qasm
from ..quantum import SimulatedState
from ..quantum.density_state import MAX_DENSITY_QUBITS, DensityMatrixState
from ..quantum.state import MAX_STATE_QUBITS
from ..serialization.circuit_file import load_circuit, save_circuit, shared_circuits
from ..serialization.gate_file import export_gates, load_gates, save_gates
from ..serialization.json_file import DATA_DIRECTORY
from ..simulation.simulators import (
    PYTHON_EXPORT_SIMULATORS,
    QUIKQUAK,
    SIMULATORS,
    Action,
    Simulator,
    check_run,
)
from .arrow_spin_box import ArrowSpinBox, use_arrow_style
from .assistant_dialog import AssistantDialog
from .backend_comparison_dialog import BackendComparisonDialog
from .basis_inputs_dialog import MAX_BASIS_TABLE_QUBITS, BasisInputsDialog
from .basis_state_spin_box import BasisStateSpinBox
from .bloch_sphere import BlochSphere
from .braket_algorithm_dialog import BraketAlgorithmDialog
from .channel_dialog import ChannelDialog
from .circuit_view import CircuitView
from .debug_dialog import DebugDialog
from .decoherence_dialog import DecoherenceDialog
from .export_dialogs import save_ibm_script, save_png, save_qasm, save_results, save_sdk_script
from .fitting_button import FittingButton
from .flow_layout import FlowLayout
from .gate_button import GateButton
from .gate_dialogs import CircuitGateDialog, ControlledGateDialog, MatrixGateDialog
from .gate_manager import GateManagerDialog
from .log_dialog import LogDialog
from .outcomes_table import OutcomesTable
from .qubit_dialogs import QubitStateDialog
from .result_labels import MAX_NAMED_WIRES, describe_outcome, wire_result_labels
from .result_tools import CompareStatesDialog, MatrixViewer
from .seed_field import SeedField
from .shot_plots import ShotPlotsDialog
from .styles import theme_palette, window_style
from .tomography_dialog import TomographyDialog

logger = logging.getLogger(__name__)

_BASIS_DESCRIPTIONS = {
    "computational": "0/1 basis",
    "hadamard": "+/- basis",
}
_APP_NAME = "QuikQuak"
_IMAGES = files("quantum_simulator") / "resources" / "images"
_DUCK_PATH = _IMAGES / "QuikQuakLogoV2.svg"
_LOGO_PATH = _IMAGES / "MScQCLogo.png"
_LOGO_HEIGHT = 52
_MINIMUM_SIZE = QSize(720, 560)
_DESIGN_SIZE = QSize(1000, 720)
_SCREEN_FRACTION = 0.8
_LOADING_MESSAGE = "Please wait while the qubits compare notes."
_DECLINED_RUN = "We will respectfully decline your request of {qubits} qubits, it is too much for us right now ¯\\_(ツ)_/¯"


def _panel() -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("panel")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(14, 11, 14, 11)
    layout.setSpacing(8)
    return frame, layout


def _section_title(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("sectionTitle")
    return label


def _angle_text(angle: float) -> str:
    """Prefill the angle editor with an expression that parses back to the stored radians."""
    text = format_angle(angle, explicit_product=True)
    try:
        if parse_angle(text) == angle:
            return text
    except ValueError:
        pass
    return repr(angle)


def _existing_folder(folder: Path) -> str:
    return str(folder) if folder.is_dir() else ""


class SimulatorWindow(QMainWindow):
    """Forward edits to the editor session, run the circuit, and display or measure its final state."""

    def __init__(self, data_directory: Path = DATA_DIRECTORY, *, dark_mode: bool = False):
        super().__init__()
        self.setWindowTitle(_APP_NAME)
        self.setWindowIcon(QIcon(str(_DUCK_PATH)))
        self.setMinimumSize(_MINIMUM_SIZE)
        self._apply_theme(dark_mode)

        self.session = EditorSession(qubits=min(2, MAX_QUBITS))
        self.debug_session: DebugSession | None = None
        self._debug_matrix: MatrixViewer | None = None
        self._log_dialog: LogDialog | None = None
        self.saved_circuits = data_directory / "circuits"
        self.saved_gates = data_directory / "gates"
        self.saved_exports = data_directory / "integration"
        self.saved_hardware_exports = data_directory / "hardware"
        self._circuit_path = None
        self._circuit_name = "Untitled"
        self._open_gate_path: Path | None = None
        self._open_gate_file_gates: tuple[GateDefinition, ...] = ()
        self._run_steps: Iterator[None] | None = None
        self._run_timer = QTimer(self)
        self._run_timer.timeout.connect(self._advance_run)

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        self.pages = QStackedWidget()
        self.setCentralWidget(self.pages)
        self.pages.addWidget(root)
        self.loading_screen = self._build_loading_screen()
        self.pages.addWidget(self.loading_screen)
        self._build_menu(dark_mode)
        layout.addWidget(self._build_controls())

        # Side by side gives both panels the full height, which laptop screens lack.
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(8)
        splitter.addWidget(self._build_circuit())
        splitter.addWidget(self._build_results())
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([600, 400])
        layout.addWidget(splitter, 1)
        footer = QHBoxLayout()
        self.duck_logo = QLabel()
        duck_size = QSize(_LOGO_HEIGHT, _LOGO_HEIGHT)
        self.duck_logo.setPixmap(self.windowIcon().pixmap(duck_size, self.devicePixelRatioF()))
        footer.addWidget(self.duck_logo)
        brand = QLabel(f"<b>{_APP_NAME}</b> and the Quantum Duck")
        brand_font = brand.font()
        brand_font.setPointSize(brand_font.pointSize() + 2)
        brand.setFont(brand_font)
        footer.addWidget(brand)
        footer.addStretch()
        self.logo = self._build_logo()
        footer.addWidget(self.logo)
        layout.addLayout(footer)

        self.qubit_count.valueChanged.connect(self._change_qubits)
        self.initial_state.valueChanged.connect(self._edit_initial_state)
        self.initial_state.lineEdit().textChanged.connect(self._edit_initial_state)
        self.initial_state.editingFinished.connect(self._update_run_availability)
        self.simulation_mode.currentIndexChanged.connect(self._change_simulation)
        self.noise_probability.valueChanged.connect(self._change_noise)
        self.idle_noise.toggled.connect(self._change_idle_noise)
        self.superposition_button.clicked.connect(self._edit_superpositions)
        self.decoherence_button.clicked.connect(self._show_decoherence)
        self.tomography_button.clicked.connect(self._show_tomography)
        self.channels_button.clicked.connect(self._edit_channels)
        self.seed.textChanged.connect(self._change_seed)
        self.simulator_choice.currentIndexChanged.connect(self._change_simulator)
        self.debug_mode.toggled.connect(self._change_debug_mode)
        self.measure_basis.currentIndexChanged.connect(self._change_measure_basis)
        self._change_qubits(self.qubit_count.value())
        self.setMinimumWidth(max(self.minimumWidth(), root.minimumSizeHint().width()))
        self._fit_to_screen()

    def _build_loading_screen(self) -> QFrame:
        frame, layout = _panel()
        layout.addStretch()
        title = _section_title("Spooky action at a distance in progress...")
        layout.addWidget(title, 0, Qt.AlignmentFlag.AlignCenter)
        self.loading_message = QLabel(_LOADING_MESSAGE)
        layout.addWidget(self.loading_message, 0, Qt.AlignmentFlag.AlignCenter)
        progress = QProgressBar()
        progress.setAccessibleName("Simulation in progress")
        progress.setRange(0, 0)
        progress.setTextVisible(False)
        progress.setFixedSize(240, 10)
        layout.addWidget(progress, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addStretch()
        return frame

    def _fit_to_screen(self) -> None:
        """Open centred and scaled to the screen, but never below the minimum size."""
        available = self.screen().availableGeometry()
        width_scale = available.width() / _DESIGN_SIZE.width()
        height_scale = available.height() / _DESIGN_SIZE.height()
        scale = _SCREEN_FRACTION * min(width_scale, height_scale)
        width = max(self.minimumWidth(), round(_DESIGN_SIZE.width() * scale))
        height = max(_MINIMUM_SIZE.height(), round(_DESIGN_SIZE.height() * scale))
        self.resize(width, height)

        frame = self.frameGeometry()
        frame.moveCenter(available.center())
        self.move(frame.topLeft())

    def _apply_theme(self, dark: bool) -> None:
        QApplication.setPalette(theme_palette(dark))
        self.setStyleSheet(window_style(dark))

    def _build_menu(self, dark_mode: bool) -> None:
        file_menu = self.menuBar().addMenu("&File")
        self.new_circuit_action = file_menu.addAction("&New circuit")
        self.new_circuit_action.setShortcut(QKeySequence.StandardKey.New)
        self.new_circuit_action.triggered.connect(self._new_circuit)
        self.open_action = file_menu.addAction("&Open circuit...")
        self.open_action.setShortcut(QKeySequence.StandardKey.Open)
        self.open_action.triggered.connect(self._choose_circuit_file)
        self.open_gate_action = file_menu.addAction("Open &gate...")
        self.open_gate_action.triggered.connect(self._choose_gate_file)
        self.save_action = file_menu.addAction("&Save")
        self.save_action.setShortcut(QKeySequence.StandardKey.Save)
        self.save_action.triggered.connect(self._save)
        self.save_as_action = file_menu.addAction("Save &As...")
        self.save_as_action.setShortcut(QKeySequence.StandardKey.SaveAs)
        self.save_as_action.triggered.connect(self._save_as)
        self.export_png_action = file_menu.addAction("Export circuit as &PNG...")
        self.export_png_action.triggered.connect(self._export_png)

        gates_menu = self.menuBar().addMenu("&Gates")
        self.new_matrix_gate_action = gates_menu.addAction("New &matrix gate...")
        self.new_matrix_gate_action.triggered.connect(self._define_matrix_gate)
        self.new_controlled_gate_action = gates_menu.addAction("New &controlled gate...")
        self.new_controlled_gate_action.triggered.connect(self._define_controlled_gate)
        self.define_circuit_gate_action = gates_menu.addAction("&Define gate from circuit...")
        self.define_circuit_gate_action.triggered.connect(self._define_circuit_gate)
        gates_menu.addSeparator()
        self.manage_gates_action = gates_menu.addAction("Manage &gates...")
        self.manage_gates_action.triggered.connect(self._manage_gates)

        algorithms_menu = self.menuBar().addMenu("Alg&orithms")
        self.deutsch_jozsa_action = algorithms_menu.addAction("Deutsch-Jozsa...")
        self.deutsch_jozsa_action.triggered.connect(self._create_deutsch_jozsa_circuit)
        self.bernstein_vazirani_action = algorithms_menu.addAction("Bernstein-Vazirani...")
        self.bernstein_vazirani_action.triggered.connect(self._create_bernstein_vazirani_circuit)
        self.grover_action = algorithms_menu.addAction("Grover search...")
        self.grover_action.triggered.connect(self._create_grover_circuit)
        self.quantum_teleportation_action = algorithms_menu.addAction("Quantum teleportation...")
        self.quantum_teleportation_action.triggered.connect(self._create_quantum_teleportation_circuit)

        debug_menu = self.menuBar().addMenu("&Debug")
        debug_menu.setToolTipsVisible(True)
        self.start_debug_action = debug_menu.addAction("Start debugger... (WIP)")
        self.start_debug_action.triggered.connect(self._open_debugger)

        integration_menu = self.menuBar().addMenu("&Integration")
        self.import_qasm_action = integration_menu.addAction("&Import OpenQASM 3...")
        self.import_qasm_action.triggered.connect(self._import_qasm)
        self.export_qasm_action = integration_menu.addAction("Export &OpenQASM 3...")
        self.export_qasm_action.triggered.connect(self._export_qasm)
        python_menu = integration_menu.addMenu("Export &Python")
        self.export_python_actions = {}
        for simulator in PYTHON_EXPORT_SIMULATORS:
            action = python_menu.addAction(f"{simulator.name}...")
            action.triggered.connect(partial(self._export_python, simulator))
            self.export_python_actions[simulator.name] = action
        integration_menu.addSeparator()
        self.compare_backends_action = integration_menu.addAction("&Compare backends...")
        self.compare_backends_action.triggered.connect(self._compare_backends)

        hardware_menu = self.menuBar().addMenu("Run on Real Quan&tum Devices")
        self.ibm_action = hardware_menu.addAction("&IBM Quantum...")
        self.ibm_action.triggered.connect(self._open_ibm_quantum)
        self.braket_action = hardware_menu.addAction("Amazon &Braket...")
        self.braket_action.triggered.connect(self._open_amazon_braket)
        self.export_ibm_python_action = hardware_menu.addAction("Export &Python (Qiskit Aer / IBM)...")
        self.export_ibm_python_action.triggered.connect(self._export_ibm_python)

        ai_menu = self.menuBar().addMenu("&AI Assistant")
        self.assistant_action = ai_menu.addAction("Local &assistant (Ollama)...")
        self.assistant_action.triggered.connect(self._open_assistant)

        logging_menu = self.menuBar().addMenu("&Logging")
        self.show_log_action = logging_menu.addAction("Show &log...")
        self.show_log_action.triggered.connect(self._show_log)

        settings_menu = self.menuBar().addMenu("&Settings")
        self.dark_mode_action = settings_menu.addAction("&Dark mode")
        self.dark_mode_action.setCheckable(True)
        self.dark_mode_action.setChecked(dark_mode)
        self.dark_mode_action.toggled.connect(self._apply_theme)

        self.examples_menu = file_menu.addMenu("&Examples")
        for name, path in shared_circuits().items():
            action = self.examples_menu.addAction(name)
            action.triggered.connect(partial(self._open_circuit, path, example=True))
        self.braket_examples_menu = self.examples_menu.addMenu("Amazon &Braket")
        named_algorithms = [(algorithm_text(algorithm).name, algorithm) for algorithm in BRAKET_ALGORITHMS]
        for name, algorithm in sorted(named_algorithms, key=lambda pair: pair[0]):
            action = self.braket_examples_menu.addAction(name)
            action.triggered.connect(partial(self._open_braket_algorithm, algorithm))

    def _build_controls(self) -> QFrame:
        frame, layout = _panel()
        layout.addLayout(self._build_settings_row())
        layout.addLayout(self._build_run_settings_row())
        layout.addLayout(self._build_gate_palette())
        return frame

    def _build_settings_row(self) -> QHBoxLayout:
        controls = QHBoxLayout()
        controls.setSpacing(10)

        self.qubit_count = ArrowSpinBox()
        self.qubit_count.setObjectName("qubitCount")

        self.qubit_count.setRange(1, 2**31 - 1)
        self.qubit_count.setValue(self.session.qubits)
        self.qubit_count.setMinimumSize(64, 30)

        self.qubit_count.setKeyboardTracking(False)
        qubits_label = QLabel("&Qubits")
        qubits_label.setBuddy(self.qubit_count)
        controls.addWidget(qubits_label)
        controls.addWidget(self.qubit_count)
        controls.addSpacing(8)

        self.initial_state = BasisStateSpinBox()
        self.initial_state.setObjectName("initialState")
        self.initial_state.setMinimumWidth(115)
        self.initial_state.setMinimumHeight(30)
        initial_label = QLabel("&Initial state")
        initial_label.setBuddy(self.initial_state)
        controls.addWidget(initial_label)
        controls.addWidget(self.initial_state)
        self.superposition_button = QPushButton("Superposition...")
        self.superposition_button.setObjectName("superpositionButton")
        self.superposition_button.setMinimumHeight(30)
        self.superposition_button.setToolTip(
            "Start chosen qubits in alpha|0> + beta|1> instead of the bit in Initial state."
        )
        controls.addWidget(self.superposition_button)
        controls.addStretch()

        self.debug_mode = QCheckBox("Debug Mode")
        controls.addWidget(self.debug_mode)
        self.seed = SeedField()
        self.seed.setMinimumHeight(30)
        seed_label = QLabel("S&eed")
        seed_label.setBuddy(self.seed)
        controls.addWidget(seed_label)
        controls.addWidget(self.seed)
        self.last_seed_label = QLabel()
        self.last_seed_label.setObjectName("hint")
        self.last_seed_label.setAccessibleName("Last seed")
        self.last_seed_label.setFixedWidth(self.last_seed_label.fontMetrics().horizontalAdvance("888888"))
        self.last_seed_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        controls.addWidget(self.last_seed_label)

        self.simulator_choice = QComboBox()
        for simulator in SIMULATORS:
            self.simulator_choice.addItem(simulator.name)
        self.simulator_choice.setToolTip(
            "The simulator Run uses. Each result keeps the name of the simulator that produced it."
        )
        simulator_label = QLabel("Sim&ulator")
        simulator_label.setBuddy(self.simulator_choice)
        controls.addWidget(simulator_label)
        controls.addWidget(self.simulator_choice)
        self.run_button = QPushButton("&Run")
        self.run_button.setObjectName("runButton")
        self.run_button.setMinimumWidth(90)
        self.run_button.clicked.connect(self._run)
        controls.addWidget(self.run_button)
        controls.addSpacing(8)

        self.measure_basis = QComboBox()
        self.measure_basis.addItem("0/1 (computational)", "computational")
        self.measure_basis.addItem("+/- (Hadamard)", "hadamard")
        self.basis_label = QLabel("&Basis")
        self.basis_label.setBuddy(self.measure_basis)
        controls.addWidget(self.basis_label)
        controls.addWidget(self.measure_basis)
        self.measure_button = FittingButton()
        self.measure_button.setMinimumWidth(90)
        self.measure_button.clicked.connect(self._measure)
        controls.addWidget(self.measure_button)
        return controls

    def _build_run_settings_row(self) -> QHBoxLayout:
        controls = QHBoxLayout()
        controls.setSpacing(10)

        self.simulation_mode = QComboBox()
        self.simulation_mode.addItem("State vector", False)
        self.simulation_mode.addItem("Density matrix", True)
        self.simulation_mode.setToolTip(
            f"A state vector shows amplitudes for up to {MAX_STATE_QUBITS} qubits.\n"
            f"A density matrix shows exact noisy probabilities for up to {MAX_DENSITY_QUBITS} qubits."
        )
        simulation_label = QLabel("&Simulation")
        simulation_label.setBuddy(self.simulation_mode)
        controls.addWidget(simulation_label)
        controls.addWidget(self.simulation_mode)
        controls.addSpacing(8)

        self.noise_probability = QDoubleSpinBox()
        use_arrow_style(self.noise_probability)
        self.noise_probability.setRange(0, 1)
        self.noise_probability.setDecimals(6)
        self.noise_probability.setSingleStep(0.01)
        self.noise_probability.setKeyboardTracking(False)
        self.noise_probability.setMinimumSize(80, 30)
        self.noise_probability.setToolTip(
            "After each gate, a bit flip (X) and then a phase flip (Z), each with this probability."
        )
        noise_label = QLabel("&Noise p")
        noise_label.setBuddy(self.noise_probability)
        controls.addWidget(noise_label)
        controls.addWidget(self.noise_probability)
        controls.addSpacing(8)

        self.idle_noise = QCheckBox("Apply noise to i&dle qubits")
        self.idle_noise.setChecked(self.session.run_settings.idle_noise)
        self.idle_noise.setEnabled(False)
        self.idle_noise.setToolTip(
            "On: every qubit gets the noise after each gate.\nOff: only the wires the gate acts on get it."
        )
        controls.addWidget(self.idle_noise)

        self.channels_button = QPushButton("Noise channels...")
        self.channels_button.setObjectName("channelsButton")
        self.channels_button.setMinimumHeight(30)
        self.channels_button.setToolTip(
            "Add density-matrix channels: Pauli errors, depolarizing, amplitude damping, phase damping."
        )
        controls.addWidget(self.channels_button)

        self.decoherence_button = QPushButton("Decoherence time...")
        self.decoherence_button.setObjectName("decoherenceButton")
        self.decoherence_button.setMinimumHeight(30)
        self.decoherence_button.setToolTip("Compute T1 and T2 under general amplitude damping.")
        controls.addWidget(self.decoherence_button)
        self.tomography_button = QPushButton("Tomography...")
        self.tomography_button.setObjectName("tomographyButton")
        self.tomography_button.setMinimumHeight(30)
        self.tomography_button.setToolTip(
            "Rebuild the state of one or two qubits from X, Y, Z measurements, compare it with the exact "
            "state and compute von Neumann entropy."
        )
        controls.addWidget(self.tomography_button)

        self.simulator_message = QLabel()
        self.simulator_message.setObjectName("hint")
        self.simulator_message.setAccessibleName("Simulator support")
        self.simulator_message.setWordWrap(True)
        self.simulator_message.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.result_summary = QLabel()
        self.result_summary.setObjectName("resultSummary")
        self.result_summary.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.result_summary.setWordWrap(True)
        messages = QVBoxLayout()
        messages.setSpacing(2)
        messages.addWidget(self.result_summary)
        messages.addWidget(self.simulator_message)
        controls.addLayout(messages, 1)
        return controls

    def _build_gate_palette(self) -> QHBoxLayout:
        palette = QHBoxLayout()
        self._gate_layouts = {}
        for group in ("Single-qubit", "Multi-qubit", "Custom"):
            column = QVBoxLayout()
            column.addWidget(_section_title(group))
            buttons = FlowLayout()
            buttons.setSpacing(6)
            column.addLayout(buttons)
            column.addStretch()
            palette.addLayout(column, 1)
            self._gate_layouts[group] = buttons
        self._gate_button_group = QButtonGroup(self)
        self.gate_buttons: dict[str, GateButton] = {}
        self._update_gate_buttons()
        return palette

    def _build_circuit(self) -> QFrame:
        frame, layout = _panel()
        heading = QHBoxLayout()
        self.circuit_title = _section_title("")
        self.circuit_title.setTextFormat(Qt.TextFormat.PlainText)
        self._show_title()
        heading.addWidget(self.circuit_title)
        heading.addStretch()
        self.back_button = QPushButton("Back")
        self.next_button = QPushButton("Next")
        for button, direction in ((self.back_button, -1), (self.next_button, 1)):
            button.clicked.connect(partial(self._step_debug, direction))
            button.hide()
            heading.addWidget(button)
        self.save_button = QPushButton("Save")
        self.save_button.clicked.connect(self.save_action.trigger)
        heading.addWidget(self.save_button)
        self.clear_button = QPushButton("Clear")
        self.clear_button.clicked.connect(self._clear_circuit)
        heading.addWidget(self.clear_button)
        layout.addLayout(heading)

        self.circuit_view = CircuitView(library=self.session.library)
        self.circuit_view.gate_dropped.connect(self._drop_gate)
        self.circuit_view.cell_clicked.connect(self._place_gate)
        self.circuit_view.cell_double_clicked.connect(self._edit_angle)
        self.circuit_view.cell_removed.connect(self._remove_gate)
        self.circuit_view.wire_selection_changed.connect(self._show_measure_target)
        layout.addWidget(self.circuit_view, 1)
        self.circuit_hint = QLabel()
        self.circuit_hint.setObjectName("hint")
        self.circuit_hint.setWordWrap(True)
        layout.addWidget(self.circuit_hint)
        self._show_measure_target()
        return frame

    def _build_results(self) -> QFrame:
        frame, layout = _panel()
        heading = QHBoxLayout()
        heading.addWidget(_section_title("Results"))
        self.result_source = QLabel()
        self.result_source.setObjectName("hint")
        self.result_source.setAccessibleName("Result source")
        heading.addWidget(self.result_source)
        heading.addStretch()

        tools = FlowLayout()
        tools.setSpacing(6)
        self.matrix_button = QPushButton("Density matrix")
        self.matrix_button.clicked.connect(self._view_matrix)
        self.compare_button = QPushButton("Compare states...")
        self.compare_button.setToolTip("Compare two results, such as before and after a measurement, by fidelity.")
        self.compare_button.clicked.connect(self._compare_states)
        self.shot_plots_button = QPushButton("Simulation plots...")
        self.shot_plots_button.clicked.connect(self._show_shot_plots)
        self.basis_inputs_button = QPushButton("Run all basis inputs...")
        self.basis_inputs_button.clicked.connect(self._show_basis_inputs)
        self.export_results_button = QPushButton("Export CSV...")
        self.export_results_button.setToolTip("Save the outcomes shown below as a CSV file.")
        self.export_results_button.clicked.connect(self._export_results)
        result_buttons = (
            self.matrix_button,
            self.compare_button,
            self.shot_plots_button,
            self.basis_inputs_button,
            self.export_results_button,
        )
        for button in result_buttons:
            tools.addWidget(button)

        layout.addLayout(heading)
        layout.addLayout(tools)
        self.results_table = OutcomesTable()
        self.bloch_sphere = BlochSphere()
        self.result_tabs = QTabWidget()
        self.result_tabs.addTab(self.results_table, "Outcomes")
        self.result_tabs.addTab(self.bloch_sphere, "Bloch sphere")
        self.result_tabs.currentChanged.connect(self._size_result_tabs)
        layout.addWidget(self.result_tabs, 1)
        return frame

    def _size_result_tabs(self) -> None:
        if self.result_tabs.currentWidget() is self.bloch_sphere:
            self.result_tabs.setMinimumHeight(190)
            QTimer.singleShot(0, self, self._fit_bloch_tab)
        else:
            self.result_tabs.setMinimumHeight(0)
            self.setMinimumHeight(_MINIMUM_SIZE.height())

    def _fit_bloch_tab(self) -> None:
        if self.result_tabs.currentWidget() is self.bloch_sphere:
            self.setMinimumHeight(max(_MINIMUM_SIZE.height(), self.minimumSizeHint().height()))

    def _build_logo(self) -> QToolButton:
        logo = QToolButton()
        logo.setAutoRaise(True)
        logo.setAccessibleName("Open the MSc Quantum Computing website")
        logo.setCursor(Qt.CursorShape.PointingHandCursor)
        website = QUrl("https://quantum.upb.ro/")
        logo.setToolTip(website.toDisplayString())
        logo.clicked.connect(lambda: QDesktopServices.openUrl(website))
        # Scale to device pixels so the logo stays sharp on high-DPI screens.
        ratio = self.devicePixelRatioF()
        pixmap = QPixmap(str(_LOGO_PATH)).scaledToHeight(
            round(_LOGO_HEIGHT * ratio), Qt.TransformationMode.SmoothTransformation
        )
        pixmap.setDevicePixelRatio(ratio)
        logo.setIcon(QIcon(pixmap))
        logo.setIconSize(pixmap.deviceIndependentSize().toSize())
        return logo

    def _warn(self, title: str, message: str, error: Exception | None = None) -> None:
        """Show a warning and record it in the log, with the traceback of the error that caused it."""
        logger.warning("%s: %s", title, message, exc_info=error)
        QMessageBox.warning(self, title, message)

    def _show_log(self) -> None:
        """Open the log window, which stays open beside the editor and updates as records arrive."""
        if self._log_dialog is None:
            self._log_dialog = LogDialog(parent=self)
        self._log_dialog.show()
        self._log_dialog.raise_()
        self._log_dialog.activateWindow()

    def _change_qubits(self, count: int) -> None:
        if count > MAX_QUBITS:
            self._warn("Too many qubits", f"Please don't ruin my memory :'( We can display up to {MAX_QUBITS} qubits.")
            self._restore_qubit_count()
            return
        removes_gates = bool(self.session.gates_removed_by(count))
        if removes_gates and not self._confirm_gate_removal(count):
            self._restore_qubit_count()
            return

        with QSignalBlocker(self.initial_state), QSignalBlocker(self.initial_state.lineEdit()):
            self.initial_state.set_qubit_count(count)

        self.session.set_qubit_count(count)
        self._show_per_qubit_counts()
        self._update_gate_buttons()
        self._refresh_circuit()
        self._invalidate_results()

    def _restore_qubit_count(self) -> None:
        with QSignalBlocker(self.qubit_count):
            self.qubit_count.setValue(self.session.qubits)

    def _confirm_gate_removal(self, count: int) -> bool:
        answer = QMessageBox.question(
            self, "Remove gates",
            f"Lowering to {count} qubits removes the gates on the removed wires. Continue?",
            QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        return answer == QMessageBox.StandardButton.Ok

    def _edit_initial_state(self) -> None:
        self.statusBar().clearMessage()
        self.session.modified = True
        self._invalidate_results(keep_display=True)

    def _edit_superpositions(self) -> None:
        dialog = QubitStateDialog(self.session.qubits, self.session.superpositions, self)
        accepted = bool(dialog.exec())
        chosen = dialog.superpositions() if accepted else ()
        dialog.deleteLater()
        if not accepted:
            return
        self.session.set_superpositions(chosen)
        self._show_per_qubit_counts()
        self._edit_initial_state()

    def _edit_channels(self) -> None:
        settings = self.session.run_settings
        dialog = ChannelDialog(self.session.qubits, settings.channels, self.session.library.gate_ids(), self)
        accepted = bool(dialog.exec())
        chosen = dialog.chosen_channels() if accepted else ()
        dialog.deleteLater()
        if not accepted:
            return
        self._update_run_settings(channels=chosen)
        self.idle_noise.setEnabled(self.session.run_settings.noisy)
        self._show_per_qubit_counts()
        self._invalidate_results(keep_display=True)

    def _show_decoherence(self) -> None:
        result = self.session.result
        last_run = [result.density_matrix(wire) for wire in range(result.n_qubits)] if result is not None else []
        dialog = DecoherenceDialog(last_run, self, result)
        dialog.exec()
        dialog.deleteLater()

    def _show_tomography(self) -> None:
        dialog = TomographyDialog(self.session.result, self)
        dialog.exec()
        dialog.deleteLater()

    def _show_per_qubit_counts(self) -> None:
        """Show how many superpositions and noise channels are set on the buttons that open them."""
        superpositions = len(self.session.superpositions)
        self.superposition_button.setText(
            f"Su&perposition ({superpositions})..." if superpositions else "Su&perposition..."
        )
        channels = len(self.session.run_settings.channels)
        self.channels_button.setText(f"Noise channels ({channels})..." if channels else "Noise channels...")

    def _change_simulation(self) -> None:
        self._update_run_settings(density=self.simulation_mode.currentData())
        self._invalidate_results(keep_display=True)

    def _change_noise(self, probability: float) -> None:
        self._update_run_settings(p=probability)
        self.idle_noise.setEnabled(self.session.run_settings.noisy)
        self._invalidate_results(keep_display=True)

    def _change_idle_noise(self, applies: bool) -> None:
        self._update_run_settings(idle_noise=applies)
        self._invalidate_results(keep_display=True)

    def _change_seed(self) -> None:
        self._update_run_settings(seed=self.seed.seed())
        self._invalidate_results(keep_display=True)

    def _change_simulator(self, index: int) -> None:
        """Run settings stay as they are, so a conflict is explained instead of changed."""
        self.session.simulator = SIMULATORS[index]
        self._invalidate_results(keep_display=True)

    def _change_measure_basis(self) -> None:
        self._update_run_settings(basis=self.measure_basis.currentData())

    def _update_run_settings(self, **changes) -> None:
        """Keep the chosen settings with the circuit, so later runs use them and saving writes them."""
        self.session.settings = replace(self.session.run_settings, **changes)
        self.session.modified = True

    def _show_run_settings(self) -> None:
        settings = self.session.run_settings
        with (
            QSignalBlocker(self.simulation_mode),
            QSignalBlocker(self.noise_probability),
            QSignalBlocker(self.idle_noise),
            QSignalBlocker(self.seed),
            QSignalBlocker(self.measure_basis),
        ):
            self.simulation_mode.setCurrentIndex(self.simulation_mode.findData(settings.density))
            self.noise_probability.setValue(settings.p)
            self.idle_noise.setChecked(settings.idle_noise)
            self.idle_noise.setEnabled(settings.noisy)
            self.seed.setText("" if settings.seed is None else str(settings.seed))
            self.measure_basis.setCurrentIndex(self.measure_basis.findData(settings.basis))
        self._show_per_qubit_counts()

    def _update_gate_buttons(self) -> None:
        for gate_id in self.session.library.gate_ids():
            button = self.gate_buttons.get(gate_id)
            if button is None:
                spec = self.session.library.spec(gate_id)
                button = GateButton(gate_id, spec.label)
                button.setCheckable(True)
                button.clicked.connect(partial(self._select_gate, gate_id))
                self._gate_button_group.addButton(button)
                group = "Custom"
                if self.session.library.is_builtin(gate_id):
                    group = "Single-qubit" if spec.wire_count == 1 else "Multi-qubit"
                self._gate_layouts[group].addWidget(button)
                self.gate_buttons[gate_id] = button
            button.setEnabled(self.session.can_place(gate_id))
        self.gate_buttons[self.session.selected_gate].setChecked(True)

    def _save(self) -> bool:
        """Save the open gate or circuit. Return whether it was saved."""
        if self.session.open_gate is not None:
            return self._save_open_gate(self._open_gate_path)
        if self._circuit_path is None:
            return self._save_as()
        return self._save_circuit(self._circuit_path)

    def _save_as(self) -> bool:
        gate = self.session.open_gate
        if gate is not None:
            suggested = self._open_gate_path
            kind = "Gate"
        else:
            suggested = self._circuit_path or self.saved_circuits / f"{self._circuit_name}.json"
            kind = "Circuit"
        try:
            suggested.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            suggested = Path(suggested.name)
        filename, _ = QFileDialog.getSaveFileName(
            self, f"Save {kind.lower()} as", str(suggested), f"{kind} files (*.json)"
        )
        if not filename:
            return False
        if gate is not None:
            return self._save_open_gate(Path(filename))
        return self._save_circuit(Path(filename))

    def _save_circuit(self, path: Path) -> bool:
        if not self.initial_state.hasAcceptableInput():
            self._warn("Save circuit", "Enter a complete initial state before saving.")
            return False
        circuit = self.session.circuit(self.initial_state.text())
        try:
            save_circuit(path, circuit, self.session.settings)
        except OSError as error:
            self._warn("Save circuit", f"Could not save {path.name}: {error.strerror or error}.", error)
            return False
        self.session.modified = False
        self.session.record_file(path, circuit.definitions)
        self._circuit_path = path
        self._show_circuit_name(path.stem)
        return True

    def _editor_circuit(self, title: str, purpose: str) -> Circuit | None:
        """The circuit in the editor, or None after asking for a complete initial state."""
        if not self.initial_state.hasAcceptableInput():
            self._warn(title, f"Enter a complete initial state before {purpose}.")
            return None
        return self.session.circuit(self.initial_state.text())

    def _export_png(self) -> None:
        circuit = self._editor_circuit("Export circuit as PNG", "exporting")
        if circuit is not None:
            save_png(self, circuit, self.saved_exports / f"{self._circuit_name}.png")

    def _export_qasm(self) -> None:
        title = "Export OpenQASM 3"
        circuit = self._editor_circuit(title, "exporting")
        if circuit is not None:
            save_qasm(self, circuit, self.saved_exports / f"{self._circuit_name}.qasm")

    def _export_python(self, simulator: Simulator) -> None:
        title = f"Export Python for {simulator.name}"
        circuit = self._editor_circuit(title, "exporting")
        if circuit is not None:
            save_sdk_script(self, circuit, self._circuit_name, simulator, self.saved_exports)

    def _export_ibm_python(self) -> None:
        title = "Export Python for Qiskit Aer / IBM"
        circuit = self._editor_circuit(title, "exporting")
        if circuit is not None:
            save_ibm_script(self, circuit, self.saved_hardware_exports / f"{self._circuit_name}_ibm.py")

    def _import_qasm(self) -> None:
        """Replace the open circuit with an OpenQASM 3 program, once the whole program has been read."""
        title = "Import OpenQASM 3"
        path, _ = QFileDialog.getOpenFileName(
            self, title, _existing_folder(self.saved_exports), "OpenQASM files (*.qasm)"
        )
        if not path:
            return
        try:
            circuit = import_qasm(Path(path))
        except ValueError as error:
            self._warn(title, str(error), error)
            return
        self._open_unsaved_circuit(circuit, Path(path).stem, "importing a circuit", title)

    def _create_deutsch_jozsa_circuit(self) -> None:
        truth_table, accepted = QInputDialog.getText(
            self,
            "Deutsch-Jozsa",
            "Boolean function truth table (ordered from 00...0 to 11...1):",
            QLineEdit.EchoMode.Normal,
            "0000",
        )
        if accepted:
            self._generate_algorithm(lambda: deutsch_jozsa(truth_table))

    def _create_bernstein_vazirani_circuit(self) -> None:
        hidden_string, accepted = QInputDialog.getText(
            self, "Bernstein-Vazirani", "Hidden bitstring:", QLineEdit.EchoMode.Normal, "101"
        )
        if accepted:
            self._generate_algorithm(lambda: bernstein_vazirani(hidden_string))

    def _create_grover_circuit(self) -> None:
        marked_text, accepted = QInputDialog.getText(
            self,
            "Grover search",
            "Comma-separated marked bitstrings:",
            QLineEdit.EchoMode.Normal,
            "11",
        )
        if not accepted:
            return
        iteration_mode, accepted = QInputDialog.getItem(
            self,
            "Grover search",
            "Iteration count:",
            ("Automatic (recommended)", "Custom"),
            0,
            False,
        )
        if not accepted:
            return
        selected_iterations = None
        if iteration_mode == "Custom":
            selected_iterations, accepted = QInputDialog.getInt(
                self, "Grover search", "Number of iterations:", 1, 0, 1000
            )
            if not accepted:
                return
        marked_states = tuple(state.strip() for state in marked_text.split(","))
        self._generate_algorithm(lambda: grover(marked_states, selected_iterations))

    def _create_quantum_teleportation_circuit(self) -> None:
        theta, accepted = QInputDialog.getDouble(
            self, "Quantum teleportation", "Input-state polar angle theta (radians):", pi / 2, 0, pi, 6
        )
        if not accepted:
            return
        phi, accepted = QInputDialog.getDouble(
            self, "Quantum teleportation", "Input-state phase phi (radians):", pi / 3, -pi, pi, 6
        )
        if accepted:
            self._generate_algorithm(lambda: quantum_teleportation(theta, phi))

    def _generate_algorithm(self, build: Callable[[], GeneratedAlgorithm]) -> None:
        try:
            generated = build()
        except ValueError as error:
            self._warn("Generate algorithm circuit", str(error), error)
            return
        opened = self._open_unsaved_circuit(
            generated.circuit, generated.name, "opening an algorithm circuit", "Generate algorithm circuit"
        )
        if opened:
            summary = generated.prediction
            if generated.oracle_calls is not None:
                unit = "oracle call" if generated.oracle_calls == 1 else "oracle calls"
                summary = f"{generated.oracle_calls} {unit}. {summary}"
            self.statusBar().showMessage(f"{generated.name}: {summary}")

    def _open_unsaved_circuit(self, circuit: Circuit, name: str, action: str, title: str) -> bool:
        """Replace the open circuit with one that has no file yet. Return whether it opened."""
        if not self._confirm_discard(action):
            return False
        try:
            opened = self.session.load(circuit, choose_name=self._resolve_name_clash)
        except ValueError as error:
            self._warn(title, str(error), error)
            return False
        if not opened:
            return False
        # The editor saves circuits as JSON, so a circuit from elsewhere starts unsaved.
        self.session.modified = True
        self._circuit_path = None
        self._circuit_name = name
        self._show_editor_contents(int(circuit.initial_bits, 2))
        return True

    def _compare_backends(self) -> None:
        circuit = self._editor_circuit("Compare backends", "comparing backends")
        if circuit is None:
            return
        dialog = BackendComparisonDialog(circuit, self.session.run_settings, self)
        dialog.exec()
        dialog.deleteLater()

    def _open_ibm_quantum(self) -> None:
        """Open the IBM Quantum dialog. Without a complete initial state it can still open jobs by ID."""
        circuit = None
        if self.initial_state.hasAcceptableInput():
            circuit = self.session.circuit(self.initial_state.text())
        # The dialog imports the IBM SDK, which takes a few seconds the first time, so the window starts without it.
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            from .ibm_dialog import IbmDialog
        finally:
            QApplication.restoreOverrideCursor()
        dialog = IbmDialog(circuit, self.saved_hardware_exports, self)
        dialog.exec()
        dialog.deleteLater()

    def _open_amazon_braket(self) -> None:
        """Open the Amazon Braket dialog. Without a complete initial state it can still open tasks by ARN."""
        circuit = None
        if self.initial_state.hasAcceptableInput():
            circuit = self.session.circuit(self.initial_state.text())
        # The dialog imports the AWS SDK, so the window starts without it.
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            from .braket_dialog import BraketDialog
        finally:
            QApplication.restoreOverrideCursor()
        dialog = BraketDialog(circuit, self)
        dialog.exec()
        dialog.deleteLater()

    def _open_braket_algorithm(self, algorithm: BraketAlgorithm) -> None:
        """Choose a Braket library algorithm's parameters. Its circuit replaces the editor's only when opened."""

        def open_circuit(circuit: Circuit, name: str) -> bool:
            return self._open_unsaved_circuit(circuit, name, "opening the example", "Amazon Braket example")

        dialog = BraketAlgorithmDialog(algorithm, open_circuit, self)
        dialog.exec()
        dialog.deleteLater()

    def _open_assistant(self) -> None:
        """Open the local AI assistant. It can open the circuits it builds and answers questions about the editor's."""

        def current_circuit() -> Circuit | None:
            if not self.initial_state.hasAcceptableInput():
                return None
            return self.session.circuit(self.initial_state.text())

        def open_circuit(circuit: Circuit) -> bool:
            return self._open_unsaved_circuit(circuit, "Assistant circuit", "opening the circuit", "Local AI assistant")

        dialog = AssistantDialog(current_circuit, open_circuit, self)
        dialog.exec()
        dialog.deleteLater()

    def _confirm_discard(self, action: str) -> bool:
        """Offer to save unsaved changes before an action replaces them. Return whether to go ahead."""
        if not self.session.modified:
            return True
        document = "circuit" if self.session.open_gate is None else "gate"
        answer = QMessageBox.question(
            self, "Unsaved changes", f"The {document} has unsaved changes. Save them before {action}?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        if answer == QMessageBox.StandardButton.Save:
            return self._save()
        return answer == QMessageBox.StandardButton.Discard

    def _choose_circuit_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Open circuit", _existing_folder(self.saved_circuits), "Circuit files (*.json)"
        )
        if path:
            self._open_circuit(Path(path))

    def _open_circuit(self, path: Traversable, *, example: bool = False) -> None:
        if not self._confirm_discard("opening a circuit"):
            return
        # Loading the session first means a rejected file or a cancelled rename changes nothing.
        try:
            circuit, settings = load_circuit(path)
            opened = self.session.load(circuit, settings, self._resolve_name_clash)
        except ValueError as error:
            self._warn("Open circuit", str(error), error)
            return
        if not opened:
            return
        if isinstance(path, Path):
            self.session.record_file(path, circuit.definitions)
        self._circuit_path = path if isinstance(path, Path) and not example else None
        self._circuit_name = Path(path.name).stem
        self._show_editor_contents(int(circuit.initial_bits, 2))

    def _show_editor_contents(self, initial_value: int) -> None:
        """Show what the session now edits, a circuit or a gate: its register, heading, gates and buttons."""
        with QSignalBlocker(self.qubit_count):
            self.qubit_count.setValue(self.session.qubits)
        with QSignalBlocker(self.initial_state), QSignalBlocker(self.initial_state.lineEdit()):
            self.initial_state.set_qubit_count(self.session.qubits)
            self.initial_state.setValue(initial_value)
        self.qubit_count.setEnabled(self.session.open_gate is None)
        self.circuit_view.clear_wire_selection()
        self._show_run_settings()
        self.last_seed_label.clear()
        self._show_title()
        self._update_gate_buttons()
        self._refresh_circuit()
        self._invalidate_results()

    def _show_title(self) -> None:
        if self.session.open_gate is None:
            self.circuit_title.setText(f"Circuit: {self._circuit_name}")
        else:
            self.circuit_title.setText(f"Gate: {self.session.open_gate}")

    def _resolve_name_clash(self, clash: NameClash) -> str | ClashChoice | None:
        """Ask whether to use the local gate, rename the incoming one, or cancel the whole open."""
        incoming = clash.incoming.gate_id
        question = f"Use your {incoming}, or rename the incoming one?" if clash.can_use_local else "Rename it?"
        box = QMessageBox(
            QMessageBox.Icon.Question, "Gate name in use", f"{clash.problem} {question}",
            QMessageBox.StandardButton.Cancel, self,
        )
        use_local = box.addButton("Use mine", QMessageBox.ButtonRole.AcceptRole) if clash.can_use_local else None
        rename = box.addButton("Rename...", QMessageBox.ButtonRole.ActionRole)
        box.exec()
        if use_local is not None and box.clickedButton() == use_local:
            return ClashChoice.USE_LOCAL
        if box.clickedButton() != rename:
            return None
        name, accepted = QInputDialog.getText(
            self, "Rename incoming gate", f"New name for the incoming {incoming}:",
            QLineEdit.EchoMode.Normal, clash.suggestion,
        )
        return name.strip() if accepted else None

    def _new_circuit(self) -> None:
        if not self._confirm_discard("starting a new circuit"):
            return
        self.session.new_circuit()
        self._circuit_path = None
        self._circuit_name = "Untitled"
        self._show_editor_contents(0)

    def _choose_gate_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Open gate", _existing_folder(self.saved_gates), "Gate files (*.json)"
        )
        if path:
            self._open_gate_file(Path(path))

    def _open_gate_file(self, path: Path) -> None:
        """Import the file's definitions and offer an outermost circuit gate for editing.
        Resolve name clashes and any unsaved edits before replacing the document.
        """
        try:
            definitions = load_gates(path)
            gate_import = self.session.library.plan_import(definitions, self._resolve_name_clash)
        except ValueError as error:
            self._warn("Open gate", str(error), error)
            return
        if gate_import is None:
            return

        # The gate the user ended up with decides: Use mine can swap in a matrix or controlled gate.
        editable = self.session.gates_to_edit(definitions, gate_import)
        gate_id = editable[0] if editable else None
        if len(editable) > 1:
            gate_id, accepted = QInputDialog.getItem(self, "Open gate", "Gate to edit:", editable, 0, False)
            if not accepted:
                return
        if gate_id is not None and not self._confirm_discard("opening a gate"):
            return

        self.session.apply_import(gate_import)
        self.session.record_file(path, definitions)
        self._update_gate_buttons()
        if gate_id is None:
            QMessageBox.information(
                self, "Open gate", "The file has no gate from a circuit to edit. Its gates are now in the palette."
            )
            return
        self.session.edit_gate(gate_id)
        # Saving writes back to this file, keeping every other gate in it.
        self._open_gate_path = path
        self._open_gate_file_gates = definitions
        self._original_gate_name = next(
            gate.gate_id for gate in outermost_gates(definitions) if gate_import.new_name(gate.gate_id) == gate_id
        )
        self._show_editor_contents(0)

    def _save_open_gate(self, path: Path) -> bool:
        """Write the edited gate back to the file it came from, then apply the edits everywhere it is used.

        If the write fails, the edits stay pending so the user can save again.
        """
        gate_id = self.session.open_gate

        def write(library: GateLibrary) -> tuple[GateDefinition, ...]:
            previous = {gate.gate_id: gate for gate in self._open_gate_file_gates}
            others = [gate.gate_id for gate in outermost_gates(self._open_gate_file_gates)
                      if gate.gate_id != self._original_gate_name]
            protected = GateLibrary(previous.values()).definitions_for(others)
            protected_names = {gate.gate_id for gate in protected}
            previous.pop(self._original_gate_name)
            for gate in library.definitions_for([gate_id]):
                if gate.gate_id in protected_names and gate != previous[gate.gate_id]:
                    raise ValueError(f"Saving would change {gate.gate_id} used by another gate in this file.")
                previous[gate.gate_id] = gate
            definitions = GateLibrary(previous.values()).user_definitions
            save_gates(path, definitions)
            self._open_gate_path = path
            self.session.record_file(self._open_gate_path, definitions)
            self._open_gate_file_gates = definitions
            self._original_gate_name = gate_id
            return definitions

        try:
            self.session.save_gate(write)
        except ValueError as error:
            self._warn("Save gate", str(error), error)
            return False
        except OSError as error:
            self._warn_gate_not_saved(gate_id, error)
            return False
        return True

    def _save_gate_file(self, library: GateLibrary, gate_id: str) -> tuple[GateDefinition, ...] | None:
        """Save the gate and its dependencies. Return the written definitions, or None on cancellation or failure."""
        try:
            self.saved_gates.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            self._warn_gate_not_saved(gate_id, error)
            return None
        path, _ = QFileDialog.getSaveFileName(
            self, "Save gate", str(self.saved_gates / f"{gate_id}.json"), "Gate files (*.json)"
        )
        if not path:
            return None
        try:
            destination = Path(path)
            written = export_gates(destination, library, [gate_id])
            self.session.record_file(destination, written)
            return written
        except OSError as error:
            self._warn_gate_not_saved(gate_id, error)
            return None

    def _save_new_gate(self, definition: GateDefinition) -> tuple[GateDefinition, ...] | None:
        """Save a gate that a creation dialog is about to add, from a copy of the library that holds it."""
        library = self.session.library.copy()
        library.add(definition)
        return self._save_gate_file(library, definition.gate_id)

    def _save_gate_as(self, gate_id: str) -> None:
        """Save any custom gate to a file the user picks. It counts as saved only once the file is written."""
        self._save_gate_file(self.session.library, gate_id)

    def _warn_gate_not_saved(self, gate_id: str, error: OSError) -> None:
        self._warn("Save gate", f"Could not save {gate_id}: {error.strerror or error}.", error)

    def _define_matrix_gate(self) -> None:
        self._create_gate(MatrixGateDialog(self.session.library, self, self._save_new_gate))

    def _define_controlled_gate(self) -> None:
        self._create_gate(ControlledGateDialog(self.session.library, self, self._save_new_gate))

    def _define_circuit_gate(self) -> None:
        if not self.session.gates:
            self._warn("Define gate from circuit", "Place the gates for the new gate in the circuit first.")
            return
        if self.session.qubits > MAX_CIRCUIT_GATE_WIRES:
            self._warn(
                "Define gate from circuit",
                f"A gate from a circuit acts on at most {MAX_CIRCUIT_GATE_WIRES} wires. Use fewer qubits.",
            )
            return
        dialog = CircuitGateDialog(
            self.session.library, self.session.gate_from_circuit, self.session.qubits, self, self._save_new_gate
        )
        self._create_gate(dialog)

    def _create_gate(self, dialog: MatrixGateDialog | ControlledGateDialog | CircuitGateDialog) -> None:
        """Add the gate a creation dialog defines. Create and save... has already written its file."""
        if not dialog.exec():
            return
        self._add_definition(dialog.definition())

    def _manage_gates(self) -> None:
        dialog = GateManagerDialog(self.session, self, self._save_gate_as)
        dialog.gate_deleted.connect(self._remove_gate_button)
        dialog.exec()

    def _remove_gate_button(self, gate_id: str) -> None:
        button = self.gate_buttons.pop(gate_id)
        self._gate_button_group.removeButton(button)
        self._gate_layouts["Custom"].removeWidget(button)
        button.hide()
        button.deleteLater()
        self._update_gate_buttons()
        self._refresh_circuit()

    def _add_definition(self, definition: GateDefinition) -> None:
        self.session.add_gate(definition)
        self._update_gate_buttons()
        if self.session.can_place(definition.gate_id):
            self._select_gate(definition.gate_id)

    def _select_gate(self, gate_id: str) -> None:
        self.session.select_gate(gate_id)
        self.gate_buttons[gate_id].setChecked(True)
        self._refresh_circuit()

    def _drop_gate(self, gate_id: str, step: int, wire: int) -> None:
        button = self.gate_buttons.get(gate_id)
        if button is None or not button.isEnabled():
            return
        if gate_id != self.session.selected_gate:
            self._select_gate(gate_id)
        self._place_gate(step, wire)

    def _refresh_circuit(self) -> None:
        self.statusBar().clearMessage()
        session = self.session
        self.circuit_view.render_circuit(
            n_qubits=session.qubits,
            gates=session.gates,
            column_count=session.column_count,
            pending_gate=session.pending_gate,
        )
        self.clear_button.setEnabled(bool(session.gates or session.pending_wires))
        self.circuit_hint.setText(
            "Drag a gate onto a wire and click its other wires in that column. Right-click a gate to remove it. "
            "Double-click a rotation to change its angle. Click wire names to choose the wires to measure."
        )

    def _place_gate(self, step: int, wire: int) -> None:
        placement = self.session.place(step, wire)
        if placement is Placement.NEEDS_ANGLE:
            angle = self._ask_angle(self.session.selected_gate)
            if angle is not None:
                placement = self.session.place(step, wire, angle)
        self._refresh_circuit()
        if placement is Placement.REPEATED_WIRE:
            self.circuit_hint.setText("Choose a different wire.")
        elif placement is Placement.BLOCKED:
            self.circuit_hint.setText("A gate already crosses these wires.")
        elif placement is Placement.PLACED:
            self._invalidate_results()

    def _edit_angle(self, step: int, wire: int) -> None:
        """Ask for a new angle for the rotation placed on this cell. Other gates have no angle to edit."""
        gate = self.session.gate_at(step, wire)
        if gate is None or gate.angle is None:
            return
        angle = self._ask_angle(gate.name, gate.angle)
        if angle is None or angle == gate.angle:
            return
        self.session.set_angle(step, wire, angle)
        self._refresh_circuit()
        self._invalidate_results()

    def _ask_angle(self, gate_id: str, angle: float | None = None) -> float | None:
        """Ask for a rotation angle, starting from angle, until the answer can be read. Return None if the user cancels."""
        title = f"{self.session.library.spec(gate_id).label} angle"
        text = "pi/2" if angle is None else _angle_text(angle)
        while True:
            text, accepted = QInputDialog.getText(
                self, title, "Angle in radians, such as pi/2, -pi/4 or 0.5:", QLineEdit.EchoMode.Normal, text,
            )
            if not accepted:
                return None
            try:
                return parse_angle(text)
            except ValueError as error:
                self._warn(title, str(error), error)

    def _remove_gate(self, step: int, wire: int) -> None:
        removed = self.session.remove_at(step, wire)
        self._refresh_circuit()
        if removed:
            self._invalidate_results()

    def _clear_circuit(self) -> None:
        self.session.clear()
        self._refresh_circuit()
        self._invalidate_results()

    def _show_circuit_name(self, name: str) -> None:
        self._circuit_name = name
        self._show_title()

    def _invalidate_results(self, *, keep_display: bool = False) -> None:
        if self.debug_session is not None:
            self.debug_session = None
            self.circuit_view.highlight_column(None)
            keep_display = False
        if self._debug_matrix is not None:
            self._debug_matrix.close()
            self._debug_matrix.deleteLater()
            self._debug_matrix = None
        self.back_button.setEnabled(False)
        self.next_button.setEnabled(False)
        self.session.invalidate_result()
        self.measure_button.setEnabled(False)
        self._show_measure_target()
        if keep_display and self.results_table.rowCount():
            summary = self.result_summary.text()
            if not summary.startswith("Last run"):
                self.result_summary.setText(f"Last run - {summary}")
            self._update_run_availability()
            return
        self.matrix_button.setEnabled(False)
        self.export_results_button.setEnabled(False)
        self.circuit_view.set_wire_results(())
        self.circuit_view.set_initial_state("")
        self.circuit_view.set_noise_flips(())
        self.results_table.setRowCount(0)
        self.bloch_sphere.set_state(None)
        self.last_seed_label.clear()
        self.result_source.clear()
        self._update_run_availability()

    def _update_run_availability(self) -> None:
        """Enable Run when the selected simulator can run the settings, and only the actions it supports."""
        valid_basis = self.initial_state.hasAcceptableInput()
        simulator = self.session.simulator
        check = check_run(simulator, self.session.run_settings, self.debug_mode.isChecked())
        self.simulator_message.setText(check.message)
        self.run_button.setEnabled(valid_basis and check.can_run)
        self.run_button.setToolTip("" if check.can_run else check.message)
        debug_note = simulator.unsupported_note(Action.DEBUG)
        self.start_debug_action.setEnabled(valid_basis and debug_note is None)
        self.start_debug_action.setToolTip(debug_note or "")
        shots_note = simulator.unsupported_note(Action.SHOTS)
        self.shot_plots_button.setEnabled(valid_basis and shots_note is None)
        self.shot_plots_button.setToolTip(shots_note or "")
        basis_check = check_run(simulator, self.session.run_settings)
        state_limit = MAX_DENSITY_QUBITS if self.session.run_settings.density else MAX_STATE_QUBITS
        basis_limit = min(MAX_BASIS_TABLE_QUBITS, state_limit)
        has_superpositions = bool(self.session.superpositions)
        self.basis_inputs_button.setEnabled(
            basis_check.can_run and self.session.qubits <= basis_limit and not has_superpositions
        )
        if has_superpositions:
            basis_hint = "Clear the superpositions to run every 0/1 input."
        elif self.session.qubits > basis_limit:
            basis_hint = f"The basis-input table supports up to {basis_limit} qubits in this mode."
        elif not basis_check.can_run:
            basis_hint = basis_check.message
        else:
            basis_hint = "Run the circuit once for every 0/1 input and compare the outputs."
        self.basis_inputs_button.setToolTip(basis_hint)
        if self.session.result is not None or self.results_table.rowCount():
            return
        if valid_basis:
            self.result_summary.setText("Run the circuit to see results.")
        else:
            count = self.qubit_count.value()
            self.result_summary.setText(f"Enter {count} {'bit' if count == 1 else 'bits'} (0 or 1).")

    def _run(self) -> None:
        if self._run_steps is not None or not self.initial_state.hasAcceptableInput():
            return
        if not check_run(self.session.simulator, self.session.run_settings, self.debug_mode.isChecked()).can_run:
            return
        # A gate still waiting for wires is not part of the circuit, so drop it.
        if self.session.pending_wires:
            self.session.reset_placement()
            self._refresh_circuit()
        # The display stays as Last run, so a run that fails still shows the previous result.
        self._invalidate_results(keep_display=True)
        limit = MAX_DENSITY_QUBITS if self.session.run_settings.density else MAX_STATE_QUBITS
        if self.session.qubits > limit:
            logger.info("Declined a run of %d qubits, above the limit of %d", self.session.qubits, limit)
            self.result_summary.setText(_DECLINED_RUN.format(qubits=self.session.qubits))
            return
        initial_bits = self.initial_state.text()
        if self.debug_mode.isChecked():
            self._run_steps = self._start_debug(initial_bits)
            self._show_loading()
            return
        simulator = self.session.simulator
        name = self.session.open_gate or self._circuit_name
        try:
            # The session fixes the circuit, simulator, settings and run ID now, as Run is pressed.
            run = self.session.run_steps(initial_bits, name)
        except ValueError as error:
            self._show_run_failure(error)
            return
        self._run_steps = self._simulate(run, initial_bits)
        self._show_loading(_LOADING_MESSAGE if simulator is QUIKQUAK else f"Running {simulator.name}...")

    def _show_loading(self, message: str = _LOADING_MESSAGE) -> None:
        self.loading_message.setText(message)
        self.pages.setCurrentWidget(self.loading_screen)
        self.menuBar().setEnabled(False)
        self._run_timer.start(1)

    def _change_debug_mode(self, enabled: bool):
        self.back_button.setVisible(enabled)
        self.next_button.setVisible(enabled)
        self._invalidate_results()

    def _open_debugger(self):
        try:
            circuit = self.session.circuit(self.initial_state.text())
            session = DebugSession(circuit, self.session.run_settings)
        except ValueError as error:
            self._warn("Start debugger", str(error), error)
            return
        dialog = DebugDialog(session, self)
        dialog.exec()
        dialog.deleteLater()

    def _start_debug(self, initial_bits: str) -> Iterator[None]:
        circuit = self.session.circuit(initial_bits)
        self.debug_session = DebugSession(circuit, self.session.run_settings)
        self.circuit_view.set_initial_state(initial_bits, circuit.initial_superpositions)
        drawn_seed = self.session.run_settings.seed is None
        self.last_seed_label.setText(str(self.debug_session.settings.seed) if drawn_seed else "")
        self.result_source.setText(f"from {QUIKQUAK.name}")
        yield from self._show_debug_step(0)

    def _step_debug(self, direction: int):
        if self._run_steps is not None or self.debug_session is None:
            return
        self._run_steps = self._show_debug_step(self.debug_session.step + direction)
        self._advance_run()
        if self._run_steps is not None:
            self._show_loading()

    def _show_debug_step(self, step: int) -> Iterator[None]:
        debug = self.debug_session
        yield from debug.seek(step)
        self.circuit_view.highlight_column(debug.current_column)
        self.circuit_view.set_noise_flips(debug.noise_flips)
        records = debug.measurements.get(step)
        last = records[-1] if records else None
        yield from self._display_results(debug.state, last)
        total = len(debug.columns)
        operation = f"Column {debug.current_column + 1}" if step else "Initial state"
        detail = self.result_summary.text()
        if last is not None:
            outcome = describe_outcome(last.wires, last.bits, last.basis, debug.state.n_qubits)
            detail = f"Measured {outcome} in {_BASIS_DESCRIPTIONS[last.basis]}"
        self.result_summary.setText(f"Step {step} of {total} - {operation} - {detail}")
        self.back_button.setEnabled(step > 0)
        self.next_button.setEnabled(step < total)
        self.matrix_button.setEnabled(True)
        self.export_results_button.setEnabled(True)
        self.measure_button.setEnabled(True)
        if self._debug_matrix is not None and self._debug_matrix.isVisible():
            self._debug_matrix.set_state(debug.state)

    def _advance_run(self) -> None:
        if self._run_steps is None:
            return
        # Return to Qt between batches so loading, resizing and closing stay responsive.
        deadline = perf_counter() + 0.008
        try:
            while perf_counter() < deadline:
                next(self._run_steps)
        except StopIteration:
            self._finish_run()
        except Exception as error:
            self._finish_run()
            self._show_run_failure(error)

    def _show_run_failure(self, error: Exception) -> None:
        """Say what failed and what to try. The previous result, its source and the history stay."""
        self._invalidate_results(keep_display=True)
        simulator = self.session.simulator
        logger.warning("%s run failed", simulator.name, exc_info=error)
        message = f"{simulator.name} run failed: {str(error).rstrip('.')}."
        if simulator is not QUIKQUAK and not isinstance(error, ValueError):
            message += f" Run again, or select {QUIKQUAK.name}."
        if self.results_table.rowCount():
            message = f"Last run shown. {message}"
        self.result_summary.setText(message)

    def _finish_run(self) -> None:
        self._run_timer.stop()
        self._run_steps = None
        self.pages.setCurrentIndex(0)
        self.menuBar().setEnabled(True)

    def closeEvent(self, event: QCloseEvent) -> None:
        if not self._confirm_discard("closing") or not self._confirm_losing_gates():
            event.ignore()
            return
        if self._run_steps is not None:
            self._finish_run()
            self._invalidate_results()
        super().closeEvent(event)

    def _confirm_losing_gates(self) -> bool:
        """Custom gates are not saved automatically, so ask before closing loses one. Return whether to close."""
        if not self.session.unsaved_gates:
            return True
        answer = QMessageBox.question(
            self, "Unsaved gates",
            "Some custom gates aren't saved. Close without them?",
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        return answer == QMessageBox.StandardButton.Discard

    def _simulate(self, run: Iterator[None], initial_bits: str) -> Iterator[None]:
        yield from run
        snapshot = self.session.results.current
        self.circuit_view.set_initial_state(initial_bits, self.session.superpositions)
        self.circuit_view.set_noise_flips(self.session.noise_flips)
        yield from self._display_results(self.session.result)
        self.result_source.setText(f"from {snapshot.simulator.name}")
        seed = snapshot.settings.seed
        drawn_seed = self.session.run_settings.seed is None and seed is not None
        self.last_seed_label.setText(str(seed) if drawn_seed else "")
        self.measure_button.setEnabled(self._measure_note() is None)
        self._show_measure_target()
        self.matrix_button.setEnabled(True)
        self.export_results_button.setEnabled(True)

    def _view_matrix(self) -> None:
        try:
            if self.debug_session is not None:
                if self._debug_matrix is None:
                    self._debug_matrix = MatrixViewer(self.debug_session.state, self)
                else:
                    self._debug_matrix.set_state(self.debug_session.state)
                self._debug_matrix.show()
                self._debug_matrix.raise_()
                return
            dialog = MatrixViewer(self.session.results.current.state, self)
        except ValueError as error:
            prefix = "Last run - " if self.session.result is None else ""
            self.result_summary.setText(f"{prefix}{error}")
            return
        dialog.exec()
        dialog.deleteLater()

    def _export_results(self) -> None:
        if self.debug_session is not None:
            state = self.debug_session.state
        else:
            state = self.session.results.current.state
        save_results(self, state, self.saved_exports / f"{self._circuit_name}_results.csv")

    def _compare_states(self) -> None:
        """Compare two results. While the editor has unrun changes, the current result is labelled Last run."""
        dialog = CompareStatesDialog(
            self.session.results, self.session.result is None, _existing_folder(self.saved_circuits), self
        )
        dialog.exec()
        dialog.deleteLater()

    def _display_results(self, state: SimulatedState, measurement: RecordedMeasurement | None = None) -> Iterator[None]:
        self.bloch_sphere.set_state(state)
        is_density = isinstance(state, DensityMatrixState)
        self.circuit_view.set_wire_results(wire_result_labels(state), measurement)
        yield from self.results_table.show_state(state)
        outcome_count = self.results_table.rowCount()
        label = "outcome" if outcome_count == 1 else "outcomes"
        summary = f"{outcome_count} nonzero {label}"
        noisy = self.session.run_settings.noisy
        if noisy and is_density:
            summary += ", exact average over noise"
        elif noisy:
            source = self.debug_session or self.session
            flip_count = sum(len(drawn) for _, flips in source.noise_flips for drawn in flips.values())
            summary += f", {flip_count} {'flip' if flip_count == 1 else 'flips'}"
        self.result_summary.setText(summary)

    def _show_shot_plots(self) -> None:
        circuit = self.session.circuit(self.initial_state.text())
        dialog = ShotPlotsDialog(circuit, self.session.run_settings, self.session.simulator, self)
        dialog.exec()
        dialog.deleteLater()

    def _show_basis_inputs(self) -> None:
        circuit = self.session.circuit("0" * self.session.qubits)
        dialog = BasisInputsDialog(circuit, self.session.run_settings, self.session.simulator, self)
        dialog.exec()
        dialog.deleteLater()

    def _show_measure_target(self) -> None:
        """Name the selected wires on Measure, top to bottom, or count them when the names do not fit."""
        wires = self.circuit_view.selected_wires
        names = ", ".join(f"q{wire}" for wire in wires)
        if len(wires) > 1:
            short = f"{len(wires)} wires"
            full = names if len(wires) <= MAX_NAMED_WIRES else short
        else:
            full = short = names or "all"
        self.measure_button.set_captions(f"&Measure {full}", f"&Measure {short}")
        selection = f"Measures {names}. " if wires else ""
        target = f"{selection}Click wire names on the circuit to choose the wires to measure."
        self.measure_button.setToolTip(self._measure_note() or target)

    def _measure_note(self) -> str | None:
        """Why the current result cannot be measured, or None if it can or there is none."""
        if self.debug_session is not None or self.session.result is None:
            return None
        return self.session.results.current.simulator.unsupported_note(Action.MEASURE)

    def _measure(self) -> None:
        if self._run_steps is not None:
            return
        basis = self.session.run_settings.basis
        wires = self.circuit_view.selected_wires
        if self.debug_session is not None:
            self.debug_session.measure(wires, basis)
            self._run_steps = self._show_debug_step(self.debug_session.step)
        elif self.session.result is not None:
            bits = self.session.measure(wires, basis)
            outcome = describe_outcome(wires, bits, basis, self.session.result.n_qubits)
            message = f"Measured {outcome} in {_BASIS_DESCRIPTIONS[basis]}"
            self._run_steps = self._show_measurement(message)
        else:
            return
        self._advance_run()
        if self._run_steps is not None:
            self._show_loading()

    def _show_measurement(self, message):
        yield from self._display_results(self.session.result, self.session.results.current.measurements[-1])
        self.result_summary.setText(message)


def main() -> int:
    start_event_log()
    if sys.platform == "win32":
        from ctypes import windll
        windll.shell32.SetCurrentProcessExplicitAppUserModelID("QuikQuak.Simulator")
    app = QApplication(sys.argv)
    app.setApplicationName(_APP_NAME)
    app.setWindowIcon(QIcon(str(_DUCK_PATH)))
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    font = app.font()
    font.setPointSize(10)
    if sys.platform == "win32":
        font.setFamily("Segoe UI")
    app.setFont(font)
    preferences = QSettings(_APP_NAME, "Simulator")
    window = SimulatorWindow(dark_mode=preferences.value("appearance/darkMode", False, type=bool))
    window.dark_mode_action.toggled.connect(lambda dark: preferences.setValue("appearance/darkMode", dark))
    window.show()
    return app.exec()
