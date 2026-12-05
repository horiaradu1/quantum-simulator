"""Run a saved circuit independently of the editor for result comparison."""

from collections.abc import Callable
from importlib.resources.abc import Traversable
from pathlib import Path

from ..serialization.circuit_file import load_circuit
from ..simulation.runner import apply_gates, prepare_state
from ..simulation.settings import RunSettings, with_drawn_seed
from .result_history import ResultSnapshot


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
