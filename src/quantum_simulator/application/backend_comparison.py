"""Compare each local simulator's final state with QuikQuak's using fidelity."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from enum import Enum

import numpy as np

from ..circuits.circuit import Circuit
from ..quantum import SimulatedState
from ..quantum.density_state import DensityMatrixState
from ..quantum.fidelity import fidelity
from ..quantum.state import QuantumState
from ..simulation.runner import run
from ..simulation.settings import RunSettings
from ..simulation.simulators import (
    EXTERNAL_SIMULATORS,
    QUIKQUAK,
    Simulator,
    adapter,
    check_size,
    run_on,
)

TOLERANCE = 1e-9


class Status(Enum):
    """How a simulator's final state compares with QuikQuak's."""

    REFERENCE = "Reference"
    MATCHES = "Matches"
    DIFFERS = "Differs"
    SKIPPED = "Skipped"
    FAILED = "Failed"


@dataclass(frozen=True)
class BackendResult:
    """A simulator's final state, how it compares with QuikQuak's, and why it was skipped or failed.

    global_phase is the phase, in radians, that turns QuikQuak's amplitudes into this simulator's.
    It is None against a density matrix, which has no global phase.
    """

    simulator: Simulator
    status: Status
    state: SimulatedState | None = None
    fidelity: float | None = None
    global_phase: float | None = None
    reason: str = ""


def compare_backends(
    circuit: Circuit, settings: RunSettings, simulators: Sequence[Simulator] = EXTERNAL_SIMULATORS
) -> Iterator[BackendResult]:
    """Yield QuikQuak's result, then each simulator's as it finishes.

    If QuikQuak cannot run the circuit, its failed result is the only one.
    """
    try:
        reference = run(circuit, settings)
    except ValueError as error:
        yield BackendResult(QUIKQUAK, Status.FAILED, reason=str(error))
        return
    yield BackendResult(QUIKQUAK, Status.REFERENCE, reference)
    for simulator in simulators:
        yield _compare(simulator, circuit, settings, reference)


def _compare(simulator: Simulator, circuit: Circuit, settings: RunSettings, reference: SimulatedState) -> BackendResult:
    if not simulator.available:
        return BackendResult(simulator, Status.SKIPPED, reason=f"The {simulator.package} package is not installed.")
    if settings.p > 0 and not simulator.noise:
        return BackendResult(simulator, Status.SKIPPED, reason="No noise simulation. Set Noise p to 0 to compare.")
    if settings.p > 0 and not settings.density:
        reason = "A noisy state vector is one random run. Choose Density matrix to compare the exact average."
        return BackendResult(simulator, Status.SKIPPED, reason=reason)
    try:
        if settings.p > 0:
            state = run_on(simulator, circuit, settings)
        else:
            check_size(circuit)
            state = QuantumState.from_amplitudes(adapter(simulator).final_state(circuit))
    except ValueError as error:
        return BackendResult(simulator, Status.SKIPPED, reason=str(error))
    except Exception as error:
        return BackendResult(simulator, Status.FAILED, reason=f"{type(error).__name__}: {error}")

    global_phase = None
    if not isinstance(reference, DensityMatrixState):
        global_phase = float(np.angle(np.vdot(reference.amplitudes, state.amplitudes)))
    similarity = fidelity(reference, state)
    status = Status.MATCHES if similarity >= 1 - TOLERANCE else Status.DIFFERS
    return BackendResult(simulator, status, state, similarity, global_phase)
