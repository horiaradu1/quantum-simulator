"""Navigate a circuit one occupied column at a time using a fixed seed."""

from collections.abc import Iterator
from itertools import groupby
from operator import attrgetter

from ..circuits.circuit import Circuit
from ..quantum.state import Basis
from ..simulation.runner import apply_gates, prepare_state
from ..simulation.settings import RunSettings, with_drawn_seed
from .result_history import RecordedMeasurement


class DebugSession:
    """Keep the paused register and reproduce earlier steps from the seed."""

    def __init__(self, circuit: Circuit, settings: RunSettings):
        self.circuit = circuit
        self.settings = with_drawn_seed(settings)
        grouped = groupby(circuit.execution_order(), key=attrgetter("step"))
        self.columns = tuple(tuple(gates) for _, gates in grouped)
        self.measurements: dict[int, list[RecordedMeasurement]] = {}
        self._reset()

    def _reset(self):
        self.state = prepare_state(self.circuit, self.settings)
        self._gates = apply_gates(
            self.state, self.circuit, self.settings.p, self.settings.idle_noise,
            self.settings.channels,
        )
        self.step = 0
        self.noise_flips = []

    @property
    def current_column(self) -> int | None:
        """Canvas index of the last completed column, or None for the initial register."""
        if self.step == 0:
            return None
        return self.columns[self.step - 1][0].step

    def measure(self, wires: tuple[int, ...], basis: Basis) -> None:
        bits = self.state.measure(*wires, basis=basis)
        self.measurements = {step: records for step, records in self.measurements.items() if step <= self.step}
        self.measurements.setdefault(self.step, []).append(RecordedMeasurement(wires, bits, basis))

    def _replay_measurements(self):
        for record in self.measurements.get(self.step, ()):
            self.state.measure(*record.wires, basis=record.basis)

    def seek(self, step: int) -> Iterator[None]:
        """Pause after a full column, yielding between gates."""
        if not 0 <= step <= len(self.columns):
            raise ValueError("Step outside the circuit.")
        if step < self.step:
            self._reset()
            self._replay_measurements()
        while self.step < step:
            for _ in self.columns[self.step]:
                gate, flips = next(self._gates)
                if flips:
                    self.noise_flips.append((gate, flips))
                yield
            self.step += 1
            self._replay_measurements()
