"""Remember recent results and where each came from, so the desktop can compare two of them."""

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from importlib.resources.abc import Traversable
from pathlib import Path

from .circuit_file import load_circuit
from .runner import RunSettings, SimulatedState, apply_gates, prepare_state
from .state import Basis

# More selected wires than this are listed as ranges, so outcome descriptions stay short.
MAX_NAMED_WIRES = 4
# A drawn seed stays short, so it is easy to type back in.
_DRAWN_SEED_LIMIT = 1_000_000
_KET_SYMBOLS: dict[Basis, str] = {"computational": "01", "hadamard": "+-"}


def describe_outcome(wires: Sequence[int], bits: str, basis: Basis, n_qubits: int) -> str:
    """Describe a measurement outcome briefly. No wires means every wire, in order.

    Measuring every wire leaves a basis state, shown as a ket such as |10>, or |+-> in the +/- basis.
    A few wires are named, such as q0 = 1 | q2 = 0. More are listed as ranges, such as q0-q3, q5 = 10010.
    In the +/- basis each outcome reads + or -, so the description keeps the basis.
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


@dataclass(frozen=True)
class ResultSnapshot:
    """A simulated state and what produced it: a run in the editor, with any later measurements, or an imported circuit.

    Nothing changes a state once it is in a snapshot. Measuring works on a copy.
    """

    state: SimulatedState
    name: str
    settings: RunSettings
    run_number: int | None = None
    measurements: tuple[str, ...] = ()

    def description(self) -> str:
        """Describe the source, such as Bell | Run 3 | 2 qubits | after measuring q0 = 1."""
        origin = "imported" if self.run_number is None else f"Run {self.run_number}"
        qubits = self.state.n_qubits
        parts = [self.name, origin, f"{qubits} {'qubit' if qubits == 1 else 'qubits'}"]
        if self.settings.density:
            parts.append("density matrix")
        elif self.settings.p > 0:
            seed = "" if self.settings.seed is None else f", seed {self.settings.seed}"
            parts.append(f"single noisy run{seed}")
        if self.measurements:
            parts.append("after measuring " + ", then ".join(self.measurements))
        return " | ".join(parts)


def with_drawn_seed(settings: RunSettings) -> RunSettings:
    """Return settings with a seed, drawing one if none is set, so the run they start can be replayed."""
    if settings.seed is not None:
        return settings
    return replace(settings, seed=random.randrange(_DRAWN_SEED_LIMIT))


class ResultHistory:
    """Keep the result of the latest successful Run or Measure, and the result just before it."""

    def __init__(self):
        self.current: ResultSnapshot | None = None
        self.previous: ResultSnapshot | None = None
        self._run_count = 0

    def record_run(self, state: SimulatedState, name: str, settings: RunSettings) -> None:
        self._run_count += 1
        self.previous = self.current
        self.current = ResultSnapshot(state, name, settings, self._run_count)

    def record_measurement(self, measured: SimulatedState, outcome: str) -> None:
        """Make the measured copy current. The unchanged state it was copied from becomes previous."""
        self.previous = self.current
        measurements = (*self.current.measurements, outcome)
        self.current = replace(self.current, state=measured, measurements=measurements)


def run_circuit_file(path: Traversable, cancelled: Callable[[], bool] = lambda: False) -> ResultSnapshot | None:
    """Run a saved circuit on its own, with the initial bits, custom gates and settings in its file.

    Return None if cancelled() becomes true between gates. Raise ValueError if the file cannot be
    read or is too large for its simulation.
    """
    circuit, settings = load_circuit(path)
    settings = with_drawn_seed(settings or RunSettings())
    state = prepare_state(circuit, settings)
    for _ in apply_gates(state, circuit, settings.p, settings.idle_noise):
        if cancelled():
            return None
    return ResultSnapshot(state, Path(path.name).stem, settings)
