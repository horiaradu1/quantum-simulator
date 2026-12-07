"""Track the current and previous results and what produced them."""

from dataclasses import dataclass, replace

from ..quantum import SimulatedState
from ..quantum.state import Basis
from ..simulation.settings import RunSettings
from ..simulation.simulators import QUIKQUAK, Simulator


@dataclass(frozen=True)
class RecordedMeasurement:
    """The selected wires, outcome bits and basis of one measurement."""

    wires: tuple[int, ...]
    bits: str
    basis: Basis


@dataclass(frozen=True)
class ResultSnapshot:
    """A run or measurement with its source and settings. Later measurements collapse a copy of the state."""

    state: SimulatedState
    name: str
    settings: RunSettings
    run_number: int | None = None
    measurements: tuple[RecordedMeasurement, ...] = ()
    simulator: Simulator = QUIKQUAK


class ResultHistory:
    """Keep the result of the latest successful Run or Measure, and the result just before it."""

    def __init__(self):
        self.current: ResultSnapshot | None = None
        self.previous: ResultSnapshot | None = None
        self._run_count = 0

    def record_run(self, state: SimulatedState, name: str, settings: RunSettings, simulator: Simulator) -> None:
        self._run_count += 1
        self.previous = self.current
        self.current = ResultSnapshot(state, name, settings, self._run_count, simulator=simulator)

    def record_measurement(self, measured: SimulatedState, outcome: RecordedMeasurement) -> None:
        """Make the measured copy current. The unchanged state it was copied from becomes previous."""
        self.previous = self.current
        measurements = (*self.current.measurements, outcome)
        self.current = replace(self.current, state=measured, measurements=measurements)
