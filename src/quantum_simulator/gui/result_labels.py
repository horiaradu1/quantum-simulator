"""Format run sources and measurement outcomes for display."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import hypot

from ..application.result_history import RecordedMeasurement, ResultSnapshot
from ..quantum import SimulatedState
from ..quantum.bloch import coordinates
from ..quantum.purity import purity
from ..quantum.state import Basis

# More selected wires than this are listed as ranges, so outcome descriptions stay short.
MAX_NAMED_WIRES = 4
_KET_SYMBOLS: dict[Basis, str] = {"computational": "01", "hadamard": "+-"}
PURE_STATE_TOOLTIP = "A single state vector describes this qubit. Measurement probabilities depend on the basis."
MIXED_STATE_TOOLTIP = (
    "This qubit has a mixed reduced state. Entanglement or averaging over noise can produce a mixed state."
)


def with_purity(tooltip: str, value: float) -> str:
    """Add the purity Tr(rho^2) of a wire's reduced state to its explanation."""
    return f"{tooltip}\nPurity Tr(rho^2) = {value:.3f}"


@dataclass(frozen=True)
class WireResult:
    """The reduced state description, what it means, and the computational-basis probabilities for one wire."""

    state: str
    state_tooltip: str
    probabilities: str


def _percent(probability: float) -> str:
    if probability < 0.0001:
        return "<0.01%"
    if probability > 0.9999:
        return ">99.99%"
    return f"{100 * probability:.2f}".rstrip("0").rstrip(".") + "%"


def wire_result_labels(state: SimulatedState) -> list[WireResult]:
    labels = []
    tolerance = 1e-12
    for wire in range(state.n_qubits):
        matrix = state.density_matrix(wire)
        zero, one = matrix[0, 0].real, matrix[1, 1].real
        x, y, z = coordinates(matrix)
        if hypot(x, y, z) < 1 - tolerance:
            name = "Mixed"
        elif hypot(x, y) <= tolerance:
            name = "State |0>" if z > 0 else "State |1>"
        elif hypot(y, z) <= tolerance:
            name = "State |+>" if x > 0 else "State |->"
        else:
            name = "Pure"
        # The four named states are pure too, so they share the Pure explanation.
        tooltip = with_purity(MIXED_STATE_TOOLTIP if name == "Mixed" else PURE_STATE_TOOLTIP, purity(matrix))

        if one < tolerance:
            probabilities = "0"
        elif zero < tolerance:
            probabilities = "1"
        else:
            probabilities = f"{_percent(zero)} 0 | {_percent(one)} 1"
        labels.append(WireResult(name, tooltip, probabilities))
    return labels


def wire_measurement_labels(measurement: RecordedMeasurement | None) -> dict[int, str]:
    """Label only the wires observed in this shot, using the basis at measurement time."""
    if measurement is None:
        return {}
    symbols = "01" if measurement.basis == "computational" else "+-"
    wires = measurement.wires or range(len(measurement.bits))
    return {
        wire: f"Measured {symbols[int(bit)]} ({symbols[0]}/{symbols[1]})"
        for wire, bit in zip(wires, measurement.bits, strict=True)
    }


def describe_outcome(wires: Sequence[int], bits: str, basis: Basis, n_qubits: int) -> str:
    """Display a full-register outcome as a ket and a partial outcome with its wire labels.
    Empty wires select the whole register. Hadamard outcomes use + and -.
    """
    every_wire = tuple(range(n_qubits))
    wires = tuple(wires) or every_wire
    outcomes = "".join(_KET_SYMBOLS[basis][int(bit)] for bit in bits)
    if wires == every_wire:
        return f"|{outcomes}>"
    if len(wires) <= MAX_NAMED_WIRES:
        return " | ".join(f"q{wire} = {outcome}" for wire, outcome in zip(wires, outcomes, strict=True))
    return f"{_wire_ranges(wires)} = {outcomes}"


def _wire_ranges(wires: Sequence[int]) -> str:
    """List wires in order, shortening each run of three or more consecutive wires, such as q0-q3, q5."""
    runs: list[list[int]] = []
    for wire in wires:
        if runs and wire == runs[-1][-1] + 1:
            runs[-1].append(wire)
        else:
            runs.append([wire])
    parts = []
    for run in runs:
        if len(run) >= 3:
            parts.append(f"q{run[0]}-q{run[-1]}")
        else:
            parts.extend(f"q{wire}" for wire in run)
    return ", ".join(parts)


def describe_result(snapshot: ResultSnapshot) -> str:
    """Describe the source, such as Bell | Run 3 | QuikQuak | 2 qubits | after measuring q0 = 1."""
    origin = "imported" if snapshot.run_number is None else f"Run {snapshot.run_number}"
    qubits = snapshot.state.n_qubits
    parts = [snapshot.name, origin, snapshot.simulator.name, f"{qubits} {'qubit' if qubits == 1 else 'qubits'}"]
    if snapshot.settings.density:
        parts.append("density matrix")
    elif snapshot.settings.noisy:
        seed = "" if snapshot.settings.seed is None else f", seed {snapshot.settings.seed}"
        parts.append(f"noisy state vector{seed}")
    if snapshot.measurements:
        outcomes = [
            describe_outcome(measurement.wires, measurement.bits, measurement.basis, qubits)
            for measurement in snapshot.measurements
        ]
        parts.append("after measuring " + ", then ".join(outcomes))
    return " | ".join(parts)
