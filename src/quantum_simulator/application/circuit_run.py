"""Run circuits independently of the editor for result inspection."""

from collections.abc import Callable, Iterator
from dataclasses import replace
from importlib.resources.abc import Traversable
from pathlib import Path

from ..circuits.circuit import Circuit
from ..quantum import SimulatedState
from ..serialization.circuit_file import load_circuit
from ..simulation.runner import apply_gates, prepare_state, run
from ..simulation.settings import RunSettings, with_drawn_seed
from ..simulation.simulators import QUIKQUAK, Simulator, run_on
from .result_history import ResultSnapshot


def run_basis_inputs(circuit: Circuit, settings: RunSettings, simulator: Simulator) -> Iterator[SimulatedState]:
    """Yield a fresh run for each computational-basis input in binary order.

    Raise ValueError if a wire starts in a superposition, because every input replaces all the bits.
    """
    if circuit.initial_superpositions:
        raise ValueError("Clear the superpositions to run every 0/1 input.")
    for index in range(2**circuit.qubits):
        bits = format(index, f"0{circuit.qubits}b")
        prepared = replace(circuit, initial_bits=bits)
        if simulator is QUIKQUAK:
            yield run(prepared, settings)
        else:
            yield run_on(simulator, prepared, settings)


def run_circuit_file(path: Traversable, cancelled: Callable[[], bool] = lambda: False) -> ResultSnapshot | None:
    """Run a saved circuit on its own, with the initial bits, custom gates and settings in its file.

    Return None if cancelled() becomes true between gates. Raise ValueError if the file cannot be
    read or is too large for its simulation.
    """
    circuit, settings = load_circuit(path)
    settings = with_drawn_seed(settings or RunSettings())
    state = prepare_state(circuit, settings)
    for _ in apply_gates(state, circuit, settings.p, settings.idle_noise, settings.channels):
        if cancelled():
            return None
    return ResultSnapshot(state, Path(path.name).stem, settings)
