"""Compute outcome counts and exact reference probabilities for batches of circuit shots."""

from collections.abc import Generator
from dataclasses import dataclass, replace

import numpy as np
from numpy.typing import NDArray

from ..circuits.circuit import Circuit
from ..quantum import SimulatedState
from ..quantum.density_state import MAX_DENSITY_QUBITS
from .runner import apply_gates, prepare_state
from .settings import RunSettings


@dataclass(frozen=True)
class ShotResult:
    """Counts and optional exact probabilities in measurement-basis order."""

    counts: NDArray[np.int64]
    exact: NDArray[np.float64] | None


def _evolve(circuit: Circuit, settings: RunSettings) -> Generator[None, None, SimulatedState]:
    state = prepare_state(circuit, settings)
    for _ in apply_gates(state, circuit, settings.p, settings.idle_noise, settings.channels):
        yield
    return state


def shot_steps(circuit: Circuit, settings: RunSettings, shots: int) -> Generator[None, None, ShotResult]:
    """Yield between gates and trajectories so callers can keep the UI responsive.

    Sample one output distribution in ideal and density-matrix runs. In noisy
    state-vector mode, run a new trajectory per shot and use density evolution
    for the exact reference when the register fits.
    """
    if type(shots) is not int or shots < 1:
        raise ValueError("The shot count must be a positive integer.")

    rng = np.random.default_rng(settings.seed)
    if not settings.noisy or settings.density:
        state = yield from _evolve(circuit, settings)
        exact = state.probabilities_of(basis=settings.basis)
        return ShotResult(rng.multinomial(shots, exact), exact)

    exact = None
    if circuit.qubits <= MAX_DENSITY_QUBITS:
        reference = yield from _evolve(circuit, replace(settings, density=True))
        exact = reference.probabilities_of(basis=settings.basis)

    counts = None
    for _ in range(shots):
        seed = int(rng.integers(2**63))
        state = yield from _evolve(circuit, replace(settings, seed=seed))
        if counts is None:
            counts = np.zeros(2**state.n_qubits, dtype=np.int64)
        counts[int(state.sample(), 2)] += 1
        yield
    return ShotResult(counts, exact)
